import sys


def _spread_ranks(node_names, free, n_ranks, node_idx, out_file,
                  cores_per_rank=1, label='rank'):
    '''
    Round-robin placement: visit the nodes listed in `node_idx` one at a
    time, placing a single rank on each, and cycle until `n_ranks` ranks
    have been written to `out_file`.

    Each rank consumes `cores_per_rank` cores from `free`; a node is
    skipped once it no longer has that many cores available, so the load
    is spread as evenly as possible without ever exceeding a node's
    physical core count.
    '''
    placed = 0
    i = 0
    stalled = 0
    while placed < n_ranks:
        if stalled >= len(node_idx):
            raise RuntimeError(
                f'cannot place {n_ranks} {label} ranks on {len(node_idx)} '
                f'node(s): only {placed} fitted. Ask for more nodes or '
                f'fewer ranks.'
            )
        inode = node_idx[i]
        if free[inode] >= cores_per_rank:
            out_file.write(node_names[inode] + '\n')
            free[inode] -= cores_per_rank
            placed += 1
            stalled = 0
        else:
            stalled += 1
        i = (i + 1) % len(node_idx)


def _pack_ranks(node_names, free, n_ranks, node_idx, cores_per_rank,
                out_file, label='rank'):
    '''
    Fill each visited node with as many ranks as actually fit
    (free_cores // cores_per_rank) before moving on to the next node in
    `node_idx`, until `n_ranks` ranks have been written to `out_file`.

    Used to pack arpege ranks, each of which reserves `cores_per_rank`
    cores for its OpenMP threads.
    '''
    placed = 0
    for inode in node_idx:
        if placed >= n_ranks:
            break
        n_fit = min(free[inode] // cores_per_rank, n_ranks - placed)
        for _ in range(n_fit):
            out_file.write(node_names[inode] + '\n')
        free[inode] -= n_fit * cores_per_rank
        placed += n_fit

    if placed < n_ranks:
        raise RuntimeError(
            f'cannot place {n_ranks} {label} ranks ({cores_per_rank} core(s) '
            f'each) on {len(node_idx)} node(s): only {placed} fitted. '
            f'Ask for more nodes or fewer ranks/threads.'
        )


def compute_hostfile(nodelist_file, nodes_ios_shar, nproc_xios, nproc_arp,
                     nodes_ios_excl, nproc_ios_excl, nthrd_arpe=1,
                     procs_by_node=128):
    '''
    Build the MPI hostfiles used to place arpege and ionemo (XIOS) ranks
    on the nodes allocated by SLURM.

    Two output files are produced:
      - hostfile_1 : one line per arpege rank, each rank reserving
                     `nthrd_arpe` cores for its OpenMP threads
      - hostfile_2 : one line per ionemo/XIOS rank (exclusive, then shared)

    Placement strategy:
      1. "Exclusive" XIOS servers (nproc_ios_excl of them) are spread over
         the first `nodes_ios_excl` nodes, on their own.
      2. "Shared" XIOS servers (nproc_xios - nproc_ios_excl) are spread as
         evenly as possible over the following `nodes_ios_shar` nodes,
         alongside arpege.
      3. arpege ranks fill the remaining cores of the non-exclusive nodes.

    A single core is never handed out twice: the number of free cores is
    tracked per node, and an explicit error is raised if the request does
    not fit rather than silently oversubscribing a node.
    '''

    # --- Read the list of allocated nodes (one name per line) ---
    with open(nodelist_file, 'r') as f:
        node_names = [line.strip() for line in f if line.strip()]

    n_nodes = len(node_names)

    if nodes_ios_excl + nodes_ios_shar > n_nodes:
        raise ValueError(
            f'nodes_ios_excl ({nodes_ios_excl}) + nodes_ios_shar '
            f'({nodes_ios_shar}) exceeds the {n_nodes} allocated nodes'
        )
    if nproc_ios_excl > nproc_xios:
        raise ValueError('nproc_ios_excl cannot exceed nproc_xios')

    # Number of "shared" XIOS ranks, i.e. those co-located with arpege
    nproc_xios_shar = nproc_xios - nproc_ios_excl

    # Free cores available on each node
    free = [procs_by_node] * n_nodes

    # Node index ranges
    idx_excl = list(range(nodes_ios_excl))
    idx_shar = list(range(nodes_ios_excl, nodes_ios_excl + nodes_ios_shar))
    idx_arp = list(range(nodes_ios_excl, n_nodes))

    with open('./hostfile_1', 'w') as g1, open('./hostfile_2', 'w') as g2:

        # Step 1: place the "exclusive" XIOS servers
        if nproc_ios_excl:
            _spread_ranks(node_names, free, nproc_ios_excl, idx_excl, g2,
                          cores_per_rank=1, label='exclusive XIOS')

        # Step 2: place the "shared" XIOS servers
        if nproc_xios_shar:
            _spread_ranks(node_names, free, nproc_xios_shar, idx_shar, g2,
                          cores_per_rank=nthrd_arpe, label='shared XIOS')

        # Step 3: place the arpege ranks on what is left
        _pack_ranks(node_names, free, nproc_arp, idx_arp, nthrd_arpe, g1,
                    label='arpege')


if __name__ == '__main__':

    # Expect exactly 8 positional args after the script name:
    # nodes_xios nproc_xios nproc_arpe nodes_ios_excl nproc_ios_excl
    # nodes_ios_shar nthrd_arpe nnodes
    if len(sys.argv) != 9:
        sys.exit(
            'Usage: compute_hostfile.py nodes_xios nproc_xios nproc_arpe '
            'nodes_ios_excl nproc_ios_excl nodes_ios_shar nthrd_arpe nnodes'
        )

    nodes_xios = int(sys.argv[1])       # NOTE: currently unused
    nproc_xios = int(sys.argv[2])
    nproc_arpe = int(sys.argv[3])
    nodes_ios_excl = int(sys.argv[4])
    nproc_ios_excl = int(sys.argv[5])
    nodes_ios_shar = int(sys.argv[6])
    nthrd_arpe = int(sys.argv[7])
    nnodes = int(sys.argv[8])           # NOTE: currently unused

    # Write arguments to a log file
    with open('compute_hostfile.log', 'w') as f:
        f.write(f'nodes_xios: {nodes_xios}\n')
        f.write(f'nproc_xios: {nproc_xios}\n')
        f.write(f'nproc_arpe: {nproc_arpe}\n')
        f.write(f'nodes_ios_excl: {nodes_ios_excl}\n')
        f.write(f'nproc_ios_excl: {nproc_ios_excl}\n')
        f.write(f'nodes_ios_shar: {nodes_ios_shar}\n')
        f.write(f'nthrd_arpe: {nthrd_arpe}\n')
        f.write(f'nnodes: {nnodes}\n')

    compute_hostfile('./nodelst', nodes_ios_shar, nproc_xios, nproc_arpe,
                     nodes_ios_excl, nproc_ios_excl, nthrd_arpe=nthrd_arpe)