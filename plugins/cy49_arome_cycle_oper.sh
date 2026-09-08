[ PLUGIN_PREINSTALL ]

IOSRESIN=registry.bin
IOSRESOUT=registry.bin
IOSRESGEN=registry.bin

###################################################

[ PLUGIN_COMPUTE_EARLY_INIT ]

### for UPDCLI and UPDCLISFX
set +e
module purge
set -e
ulimit -c 0

# ------------------------------------------
INTELONEAPI="intel/oneapi/2023.2"
MPIPACKAGE="mpi/2021.10.0"
MKL="mkl/2023.2.0"
module purge                   2>/dev/null
module load $INTELONEAPI       2>/dev/null
module load $MKL               2>/dev/null
module load $MPIPACKAGE        2>/dev/null
module load gcc/14.1.0         2>/dev/null

export ECCODES_SAMPLES_PATH=/home/gmap/mrpe/mary/public/ecCodes/2.38.1/share/eccodes/ifs_samples/grib1_mlgrib2
export ECCODES_DEFINITION_PATH=/home/gmap/mrpe/mary/public/ecCodes/2.38.1/share/eccodes/definitions


mpi_launch () {
# Usage: mpi_launch <list_exec_file> [nodes_ios_shar] [nodes_ios_excl] [nproc_ios_excl]
#
# Single-executable launch of AROME through /opt/softs/mpiauto/mpiauto.
# This reproduces the environment and launch command of the standalone job
# /home/lenobler/code/script/25_no_LAEROLIMA/run_arome.sh ("2. Run the model").
# Only the single-executable case is supported (no separate XIOS / IO server):
# the IOS arguments are accepted for call compatibility but ignored.

    set -vx

    LIST_FILE=${1:?mpi_launch: missing list_exec file}

    # Only one MPI executable is supported here.
    NEXEC=$(grep -c -v '^[[:space:]]*$' "$LIST_FILE")
    if [ "$NEXEC" -ne 1 ] ; then
        echo "mpi_launch: expected exactly 1 executable in $LIST_FILE, found $NEXEC" >&2
        cat "$LIST_FILE" >&2
        exit 1
    fi
    read -r EXEC rest < "$LIST_FILE"
    EXEC=${EXEC#./}

    ulimit -S -s unlimited  # stack
    ulimit -S -d unlimited  # data area
    ulimit -S -m unlimited  # memory
    ulimit -S -n unlimited  # open files
    ulimit -S -q unlimited  # message queues

    # Specific environment variables :
    # ------------------------------
    export OMP_STACKSIZE=4G
    export KMP_STACKSIZE=4G
    export KMP_MONITOR_STACKSIZE=4G

    ulimit -s unlimited

    # Software default environment variables :
    # --------------------------------------
    export DR_HOOK=1
    export DR_HOOK_IGNORE_SIGNALS=-1
    export DR_HOOK_SILENT=1
    export DR_HOOK_SHOW_PROCESS_OPTIONS=0
    export DR_HOOK_NOT_MPI=0
    export MPL_MBX_SIZE=${MBX_SIZE:-2048000000}
    export EC_PROFILE_HEAP=0
    export EC_PROFILE_MEM=0
    export EC_MPI_ATEXIT=0
    export EC_MEMINFO=0
    export OPENBLAS_NUM_THREADS=1
    export MKL_CBWR="AUTO,STRICT"
    export MKL_NUM_THREADS=1
    export MKL_DEBUG_CPU_TYPE=5
    export ECCODES_SAMPLES_PATH=/opt/softs/libraries/ICC_2018.5.274/eccodes-2.17.0/share/eccodes/ifs_samples/grib1
    export ECCODES_DEFINITION_PATH=/opt/softs/libraries/ICC_2018.5.274/eccodes-2.17.0/share/eccodes/definitions

    NNODES=$SLURM_JOB_NUM_NODES
    # Number of MPI tasks per node:
    MPITASKS_PER_NODE=$((SLURM_NTASKS/SLURM_JOB_NUM_NODES))
    # Number of OPEN-MP threads per MPI task :
    export OMP_NUM_THREADS=$((SLURM_CPUS_ON_NODE/MPITASKS_PER_NODE))
    # Total number of MPI tasks:
    MPI_TASKS=$SLURM_NTASKS

    echo NNODES=$NNODES
    echo MPITASKS_PER_NODE=$MPITASKS_PER_NODE
    echo MPI_TASKS=$MPI_TASKS
    echo OMP_NUM_THREADS=$OMP_NUM_THREADS

    #---------------------------------------
    # model binary and environment
    #---------------------------------------
    module load gcc/14.1.0

    env > env.txt

    /opt/softs/mpiauto/mpiauto -np $MPI_TASKS -nnp $MPITASKS_PER_NODE -- ./${EXEC} </dev/null \
        > run_stdout 2> run_stderr || { cat NODE.001_01 ; exit 1 ; }

}
