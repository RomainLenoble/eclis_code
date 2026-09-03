import sys
import numpy as np


def compute_hostfile(nodelist_file, nodes_ios_shar, nproc_xios, nproc_arp,
                      nodes_ios_excl, nproc_ios_excl, nsrv1_xios=-1, nthrd_arpe=1,
                      procs_by_node=128):
    '''
    Build the MPI hostfiles used to place arpege and ionemo (XIOS) ranks
    on the nodes allocated by SLURM.

    Two output files are produced:
      - hostfile_1 : one line per arpege rank, with `nthrd_arpe` ranks
                      packed per node (to leave room for their OpenMP threads)
      - hostfile_2 : one line per ionemo/XIOS rank

    Placement strategy:
      1. "Exclusive" XIOS servers (nproc_ios_excl of them) are placed first,
         spread over the first `nodes_ios_excl` nodes on their own.
      2. "Shared" XIOS servers (the remaining nproc_xios - nproc_ios_excl)
         are placed on the following `nodes_ios_shar` nodes, alongside arpege.
      3. arpege ranks fill the rest of the nodes, `nthrd_arpe` ranks per
         node-slot so each rank gets its own block of threads.
      4. If nsrv1_xios > 0, the shared XIOS servers are re-ordered so that
         the first nsrv1_xios stay in place and the rest are reversed
         (this balances XIOS I/O load across nodes).

    Parameters
    ----------
    nodelist_file : path to a file with one SLURM node name per line
    nodes_ios_shar    : number of nodes hosting "shared" XIOS servers
    nproc_xios    : total number of XIOS (ionemo) ranks
    nproc_arp     : total number of arpege ranks
    nodes_ios_excl    : number of nodes hosting "exclusive" XIOS servers
    nproc_ios_excl    : number of "exclusive" XIOS ranks
    nsrv1_xios    : number of shared XIOS ranks to keep in original order
                    before reversing the rest (<=0 disables the reordering)
    nthrd_arpe    : number of OpenMP threads per arpege rank
    procs_by_node : number of cores available per node (default 128)
    '''

    # --- Read the list of allocated nodes (one name per line) ---
    with open(nodelist_file, 'r') as f:
        lst_nodes = [line.strip() for line in f.readlines()]

    # Number of "shared" XIOS ranks, i.e. those co-located with arpege
    nproc_x = nproc_xios - nproc_ios_excl

    # Nodes reserved for arpege + shared XIOS (exclusive XIOS nodes excluded)
    nodes_arpx = len(lst_nodes) - nodes_ios_excl

    # Give every node a pool of `procs_by_node` free "slots" to place ranks into
    nodes = [procs_by_node * [k] for k in lst_nodes]

    # hostfile_2 is written directly unless we need to reorder it afterwards
    # (nsrv1_xios > 0), in which case we first write to a temp file (hostfile_2a)
    hostfile_2_path = './hostfile_2a' if nsrv1_xios > 0 else './hostfile_2'

    g1 = open('./hostfile_1', 'w')
    g2 = open(hostfile_2_path, 'w')

    # --- Step 1: place the "exclusive" XIOS servers ---
    # nproc_ios_excl ranks, spread round-robin over the first nodes_ios_excl nodes
    n = 0
    inode = 0
    while n < nproc_ios_excl:
        if nodes[inode]:
            g2.write(nodes[inode].pop() + '\n')
            n += 1
            inode += 1
            if inode >= nodes_ios_excl:
                inode = 0
        else:
            inode += 1

    # Those nodes_ios_excl nodes are now dedicated to exclusive XIOS; drop them
    nodes = nodes[nodes_ios_excl:]

    # --- Step 2: place the "shared" XIOS servers ---
    # nproc_x ranks, spread round-robin over the next nodes_ios_shar nodes
    n = 0
    inode = 0
    while n < nproc_x:
        if nodes[inode]:
            g2.write(nodes[inode].pop() + '\n')
            n += 1
            inode += 1
            if inode >= nodes_ios_shar:
                inode = 0
        else:
            inode += 1

    # --- Step 3: place the arpege ranks ---
    # Each rank uses nthrd_arpe cores/threads, so only pack
    # (free slots / nthrd_arpe) ranks per node before moving on
    n = 0
    inode = 0
    while n < nproc_arp:
        if nodes[inode]:
            free_slots_in_node = len(nodes[inode])
            for _ in range(int(free_slots_in_node / nthrd_arpe)):
                if n >= nproc_arp:
                    break
                g1.write(nodes[inode].pop() + '\n')
                n += 1
            inode += 1
            if inode >= nodes_arpx:
                inode = 0
        else:
            inode += 1

    g1.close()
    g2.close()

    # --- Step 4: optionally re-balance the shared XIOS placement ---
    # Keep the first nsrv1_xios entries as-is, reverse the rest, so XIOS
    # I/O load doesn't pile up on the same nodes as arpege ranks
    if nsrv1_xios > 0:
        with open('./hostfile_2a', 'r') as f2:
            nodes_0 = [line.strip() for line in f2.readlines()]
        nodes_1 = nodes_0[:nsrv1_xios] + nodes_0[nsrv1_xios:][::-1]
        with open('./hostfile_2', 'w') as g2:
            g2.write('\n'.join(nodes_1) + '\n')


if __name__ == '__main__':

    # Expect exactly 7 positional args after the script name:
    # nodes_ios_shar nproc_xios nproc_arpe nodes_ios_excl nproc_ios_excl nsrv1_xios nthrd_arpe
    # if len(sys.argv) != 8:
    #     sys.exit(
    #         'Usage: compute_hostfile.py nodes_ios_shar nproc_xios nproc_arpe '
    #         'nodes_ios_excl nproc_ios_excl nsrv1_xios nthrd_arpe'
    #     )

    # NEW
    nodes_xios = int(sys.argv[1])
    nproc_xios = int(sys.argv[2])
    nproc_arpe = int(sys.argv[3])
    nodes_ios_excl = int(sys.argv[4])
    nproc_ios_excl = int(sys.argv[5])
    nodes_ios_shar = int(sys.argv[6])
    nthrd_arpe = int(sys.argv[7])
    nnodes = int(sys.argv[8])


    compute_hostfile('./nodelst', nodes_ios_shar, nproc_xios, nproc_arpe,
                      nodes_ios_excl, nproc_ios_excl, nthrd_arpe=nthrd_arpe)