"""
Build an Intel MPI (mpiexec.hydra) MPMD command line that runs `arpege`
and `ionemo` together on a set of nodes, with correct, non-overlapping
CPU-core pinning for each executable.

Layout produced
----------------
Given `nodes` (a flat list of hostnames) the function partitions them into
three groups, in this order:

  1. `n_pure_arp` nodes  -> run ONLY arpege, fully packed
                            (ncores_per_node // nthread_arp ranks/node)
  2. `n_shared`   nodes  -> run BOTH arpege and ionemo. On each shared
                            node, arpege ranks are pinned starting at
                            core 0, and ionemo ranks are pinned starting
                            right after arpege's cores on that same node.
  3. `n_ionemo_excl` nodes -> run ONLY ionemo.

n_pure_arp is derived automatically as:
    n_pure_arp = len(nodes) - n_shared - n_ionemo_excl

`I_MPI_PIN_DOMAIN` is intentionally never set (and is explicitly cleared
per segment) because it is mutually exclusive with `I_MPI_PIN_PROCESSOR_LIST`
-- if I_MPI_PIN_DOMAIN is defined anywhere in the environment it silently
overrides / ignores I_MPI_PIN_PROCESSOR_LIST.
"""

from __future__ import annotations
import sys
import numpy as np


def build_mpmd_command(
    nodes: list[str],
    nthread_arp: int,
    nproc_arp: int,
    nproc_ios: int,
    n_shared: int,
    n_ionemo_excl: int,
    ncores_per_node: int = 128,
    nthread_ios: int = 1,
    exe_arp: str = "./arpege",
    exe_ios: str = "./ionemo",
    mpiexec: str = "mpiexec.hydra",
    extra_opts: str = "-print-rank-map",
) -> str:
    """
    Parameters
    ----------
    nodes : list[str]
        Full list of node hostnames available for the job. Internally
        split into [pure-arpege nodes | shared nodes | pure-ionemo nodes]
        in that order (see module docstring).
    nthread_arp : int
        OMP_NUM_THREADS / cores used per arpege rank.
    nproc_arp : int
        Total number of arpege MPI ranks to place.
    nproc_ios : int
        Total number of ionemo MPI ranks to place.
    n_shared : int
        Number of nodes shared between arpege and ionemo.
    n_ionemo_excl : int
        Number of nodes reserved exclusively for ionemo.
    ncores_per_node : int, default 128
        Physical cores per node.
    nthread_ios : int, default 1
        OMP_NUM_THREADS / cores used per ionemo rank.
    exe_arp, exe_ios : str
        Paths to the two executables.
    mpiexec : str
        mpiexec launcher binary.
    extra_opts : str
        Extra global mpiexec.hydra options (e.g. "-print-rank-map").

    Returns
    -------
    str
        The full mpiexec.hydra command line, ready to run or submit.
    """

    total_nodes = len(nodes)
    n_pure_arp = total_nodes - n_shared - n_ionemo_excl

    if n_pure_arp < 0:
        raise ValueError(
            f"n_shared ({n_shared}) + n_ionemo_excl ({n_ionemo_excl}) "
            f"exceeds the number of nodes provided ({total_nodes})"
        )
    if n_shared < 0 or n_ionemo_excl < 0:
        raise ValueError("n_shared and n_ionemo_excl must be >= 0")

    pure_arp_nodes = nodes[:n_pure_arp]
    shared_nodes = nodes[n_pure_arp:n_pure_arp + n_shared]
    ionemo_excl_nodes = nodes[n_pure_arp + n_shared:n_pure_arp + n_shared + n_ionemo_excl]
    ionemo_nodes = shared_nodes + ionemo_excl_nodes

    if nproc_ios > 0 and not ionemo_nodes:
        raise ValueError(
            "nproc_ios > 0 but n_shared + n_ionemo_excl == 0 "
            "(no nodes available to host ionemo)"
        )

    # ---------------------------------------------------------------
    # 1) Distribute ionemo ranks as evenly as possible across its nodes
    # ---------------------------------------------------------------
    n_ion_nodes = len(ionemo_nodes)
    base, rem = divmod(nproc_ios, n_ion_nodes) if n_ion_nodes else (0, 0)
    ionemo_counts = {
        node: base + (1 if i < rem else 0) for i, node in enumerate(ionemo_nodes)
    }

    max_ios_per_node = ncores_per_node // nthread_ios
    for node, c in ionemo_counts.items():
        if c > max_ios_per_node:
            raise ValueError(
                f"node {node} would need {c} ionemo ranks but only "
                f"{max_ios_per_node} fit ({ncores_per_node} cores / "
                f"{nthread_ios} thread(s) per rank)"
            )

    # ---------------------------------------------------------------
    # 2) Compute arpege capacity per eligible node (pure + shared),
    #    reduced on shared nodes by the cores already used by ionemo
    # ---------------------------------------------------------------
    def arp_capacity(node: str) -> int:
        used_by_ios = ionemo_counts.get(node, 0) * nthread_ios
        return (ncores_per_node - used_by_ios) // nthread_arp

    arp_eligible_nodes = pure_arp_nodes + shared_nodes
    capacities = {node: arp_capacity(node) for node in arp_eligible_nodes}
    total_capacity = sum(capacities.values())

    if nproc_arp > total_capacity:
        raise ValueError(
            f"nproc_arp ({nproc_arp}) exceeds total available arpege "
            f"capacity ({total_capacity}) across the given nodes"
        )

    # ---------------------------------------------------------------
    # 3) Distribute arpege ranks: fill each node up to its capacity in
    #    order; the last node(s) absorb whatever remainder is left.
    # ---------------------------------------------------------------
    arp_counts: dict[str, int] = {}
    remaining = nproc_arp
    for node in arp_eligible_nodes:
        take = min(capacities[node], remaining)
        arp_counts[node] = take
        remaining -= take
    if remaining != 0:
        raise RuntimeError("internal error distributing arpege ranks")  # pragma: no cover

    # ---------------------------------------------------------------
    # 4) Build MPMD segments, merging consecutive nodes that share the
    #    same (rank count, pinning offset) into one -hosts/-ppn segment
    # ---------------------------------------------------------------
    segments: list[str] = []

    # utility to comput the mask for each node
    def compute_task_masks(nb_task, thread_per_task, offset):
        masks = []

        for task in range(nb_task):
            start = offset + task * thread_per_task
            mask = 0

            for thread in range(start, start + thread_per_task):
                mask |= 1 << thread

            masks.append(format(mask, "x"))

            # print(bin(mask))
        return "[" + ",".join(masks) + "]"
    
    def add_grouped_segments(node_list, counts, exe, nthread, preoffset_fn):
        i = 0
        while i < len(node_list):
            node = node_list[i]
            count = counts.get(node, 0)
            if count == 0:
                i += 1
                continue
            preoff = preoffset_fn(node)
            group = [node]
            j = i + 1
            # while (
            #     j < len(node_list)
            #     and counts.get(node_list[j], 0) == count
            #     and preoffset_fn(node_list[j]) == preoff
            # ):
            #     group.append(node_list[j])
            #     j += 1

            mask = compute_task_masks(nb_task=count, thread_per_task=nthread, offset=preoff)

            with open('compute_task_masks.log', 'a') as f:
                print("compute_task_masks : ", node, count, nthread, preoff, mask, file=f)

            # ... rest of the code ...
            # pin = f"grain={nthread},shift=1,preoffset={preoff}"
            host_opt = f"-host {group[0]}" if len(group) == 1 else f"-hosts {','.join(group)}"
            np_total = count * len(group)
            segments.append(
                f"{host_opt}  " #  -ppn {count}
                f"-np {np_total} " #  -ppn {count}
                f"-env I_MPI_PIN_DOMAIN={mask} "
                # f"-env I_MPI_PIN_DOMAIN={nthread} "
                # f"-env I_MPI_PIN_PROCESSOR_LIST={preoff}-{count*nthread+preoff} "
                # f"-env I_MPI_PIN_DOMAIN=[3,c,30,c0,300,c00,3000,c000,30000,c0000,300000,c00000,3000000,c000000,30000000,c0000000,300000000,c00000000,3000000000,c000000000,30000000000,c0000000000,300000000000,c00000000000,3000000000000,c000000000000,30000000000000,c0000000000000,300000000000000,c00000000000000,3000000000000000,c000000000000000,30000000000000000,c0000000000000000,300000000000000000,c00000000000000000,3000000000000000000,c000000000000000000,30000000000000000000,c0000000000000000000,300000000000000000000,c00000000000000000000,3000000000000000000000,c000000000000000000000,30000000000000000000000,c0000000000000000000000,300000000000000000000000,c00000000000000000000000,3000000000000000000000000,c000000000000000000000000,30000000000000000000000000,c0000000000000000000000000,300000000000000000000000000,c00000000000000000000000000,3000000000000000000000000000,c000000000000000000000000000,30000000000000000000000000000,c0000000000000000000000000000,300000000000000000000000000000,c00000000000000000000000000000,3000000000000000000000000000000,c000000000000000000000000000000,30000000000000000000000000000000,c0000000000000000000000000000000] "
                f"{exe}"
            )
            i = j

    # arpege always starts pinning at core 0 on every node it runs on
    add_grouped_segments(
        arp_eligible_nodes, arp_counts, exe_arp, nthread_arp,
        preoffset_fn=lambda node: 0,
    )

    # ionemo starts right after arpege's cores on shared nodes, and at
    # core 0 on exclusive-ionemo nodes (arp_counts.get(node, 0) == 0 there)
    def ios_preoffset(node: str) -> int:
        return arp_counts.get(node, 0) * nthread_arp

    add_grouped_segments(
        ionemo_nodes, ionemo_counts, exe_ios, nthread_ios,
        preoffset_fn=ios_preoffset,
    )

    return f"{mpiexec} {extra_opts} \\\n  " + " \\\n  : ".join(segments)


if __name__ == "__main__":
    # Example matching the 10-node scenario discussed earlier:
    #   8 pure-arpege nodes, 2 shared nodes, 0 ionemo-exclusive nodes,
    #   637 arpege ranks (2 threads each), 5 ionemo ranks (1 thread each)


    # --- Read the list of allocated nodes (one name per line) ---
    with open('./nodelst', 'r') as f:
        lst_nodes = [line.strip() for line in f.readlines()]

    nodes_xios = int(sys.argv[1])
    nproc_xios = int(sys.argv[2])
    nproc_arpe = int(sys.argv[3])
    nodes_ios_excl = int(sys.argv[4])
    nproc_ios_excl = int(sys.argv[5])
    nodes_ios_shar = int(sys.argv[6])
    nthrd_arpe = int(sys.argv[7])
    nnodes = int(sys.argv[8])


    cmd = build_mpmd_command(
        nodes=lst_nodes,
        nthread_arp=nthrd_arpe,
        nproc_arp=nproc_arpe,
        nproc_ios=nproc_xios,
        n_shared=nodes_ios_shar,
        n_ionemo_excl=nodes_ios_excl,
        ncores_per_node=128,
        nthread_ios=1,
    )
    print(cmd)