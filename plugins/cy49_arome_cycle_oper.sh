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


mpi_list () {
# Function building the args for mpirun with arpege and ionemo only
# Usage: mpi_list <list_exec_file> [NODES_IOS_SHAR_] [NODES_IOS_EXCL_] [NPROC_IOS_EXCL_]
    set -x
#
    LIST_FILE=${1}
    NODES_IOS_SHAR_=${2:-0}
    NODES_IOS_EXCL_=${3:-0}
    NPROC_IOS_EXCL_=${4:-0}
#
    # Parse list_exec.txt (format: "model number [threads]", threads defaults to 1)
    # to recover arpege / ionemo proc & thread counts
    NPROC_ARP_=0
    NTHRD_ARPE_=1
    NPROC_XIOS_=0
    while read -r model number threads reste || [ -n "$model" ]; do
        threads=${threads:-1}
        case $model in
            ./arpege|arpege)
                NPROC_ARP_=$number
                NTHRD_ARPE_=$threads
                ;;
            ./ionemo|ionemo)
                NPROC_XIOS_=$number
                ;;
        esac
    done < "$LIST_FILE"
#
	# if [ $NODES_IOS_SHAR_ -ge 1 -o $NODES_IOS_EXCL_ -ge 1 ] ; then
    #   module load python/3.7.6 >/dev/null 2>&1
    #   nodeset -S"\n" -e $SLURM_NODELIST > nodelst
    #   raw_cmd=$(python ${TOOL}/build_mpi_command.py \
    #                 $((NODES_IOS_SHAR_+NODES_IOS_EXCL_)) \
    #                 ${NPROC_XIOS_} \
    #                 ${NPROC_ARP_} \
    #                 ${NODES_IOS_EXCL_} \
    #                 ${NODES_IOS_EXCL_} \
    #                 ${NPROC_IOS_EXCL} \
    #                 ${NTHRD_ARPE_} \
    #                 ${SLURM_NNODES})
    #   # build_mpmd_command.py already prints a complete, ready-to-use
    #   # "mpiexec.hydra -print-rank-map -np ... -hosts ... : -np ... :" string
    #   # (with per-executable -host(s)/-env OMP_NUM_THREADS/-env I_MPI_PIN_PROCESSOR_LIST
    #   # already filled in for both arpege and ionemo). Strip the leading
    #   # "mpiexec.hydra" (mpi_launch adds it back) and the "\<newline>" line
    #   # continuations that are only there for readability.
    #   args=${raw_cmd#mpiexec.hydra }
    #   args=$(printf '%s' "$args" | tr -d '\\')

    #   # Belt-and-braces: drop any "-env I_MPI_PIN_DOMAIN=" token build_mpmd_command.py
    #   # may emit. Setting it to an empty value still leaves it "defined" to Intel MPI,
    #   # which is enough to make it silently ignore I_MPI_PIN_PROCESSOR_LIST. The real
    #   # fix is that I_MPI_PIN_DOMAIN is no longer exported globally below (see mpi_launch).
    # #   args=$(printf '%s' "$args" | sed -E 's/-env I_MPI_PIN_DOMAIN=[^[:space:]]*//g')
    # #   args=$(printf '%s' "$args")
#
	if [ $NODES_IOS_SHAR_ -ge 1 -o $NODES_IOS_EXCL_ -ge 1 ] ; then
      module load python/3.7.6 >/dev/null 2>&1
      nodeset -S"\n" -e $SLURM_NODELIST > nodelst
      raw_cmd=$(python ${TOOL}/compute_hostfile_2.py \
                    $((NODES_IOS_SHAR_+NODES_IOS_EXCL_)) \
                    ${NPROC_XIOS_} \
                    ${NPROC_ARP_} \
                    ${NODES_IOS_EXCL_} \
                    ${NPROC_IOS_EXCL_} \
                    ${NODES_IOS_SHAR_} \
                    ${NTHRD_ARPE_} \
                    ${SLURM_NNODES})
      cat hostfile_1 hostfile_2 > hostfile
      args="--machinefile hostfile -print-rank-map "

    else
      args="-print-rank-map "
    fi
    # build command
    # args=$args"-genv I_MPI_PIN_DOMAIN=omp -genv I_MPI_PIN_ORDER=compact  "
#
    # Build the mpiexec argument list directly from list_exec.txt
    while read -r model number_proc threads || [ -n "$model" ]; do
        threads=${threads:-1}
    if [ $number_proc -ne 0 ] ; then
        if [ $threads -ne 1 ] ; then
            args=$args" -env OMP_NUM_THREADS=${threads} -np $number_proc  $model :"
        else
            args=$args" -env OMP_NUM_THREADS=${threads} -np $number_proc  $model :"
        fi
    fi
    done < "$LIST_FILE"
    args="${args%?}"
#
  echo "$args"
}

mpi_launch () {
# Usage: mpi_launch <list_exec_file> [NODES_IOS_SHAR_] [NODES_IOS_EXCL_] [NPROC_IOS_EXCL_]

# source ${MPIENV}

ulimit -S -s unlimited  # stack
ulimit -S -d unlimited  # data area
ulimit -S -m unlimited  # memory
# ulimit -S -c 2000
ulimit -S -n unlimited  # memory
ulimit -S -q unlimited  # memory

# MPI env
export OMP_STACKSIZE=4G
export KMP_STACKSIZE=4G
export KMP_MONITOR_STACKSIZE=4G


source /opt/softs/intel/oneapi/2023.2/mpi/2021.10.0/env/vars.sh
export SLURM_CPU_BIND=none

# DrHook internal profiler :
export DR_HOOK=0
export DR_HOOK_IGNORE_SIGNALS=-1
export DR_HOOK_SILENT=1
export DR_HOOK_SHOW_PROCESS_OPTIONS=0
export DR_HOOK_NOT_MPI=0
export MPL_MBX_SIZE=2048000000
export EC_PROFILE_HEAP=0
export EC_PROFILE_MEM=0
export EC_MPI_ATEXIT=0
export EC_MEMINFO=0
# export OPENBLAS_NUM_THREADS=1
export MKL_CBWR="AUTO,STRICT"
# export MKL_NUM_THREADS=1
# export MKL_DEBUG_CPU_TYPE=5


#############
# Gildas env
### From Eviden (06/2025)
export FI_PROVIDER=mlx
export I_MPI_OFI_PROVIDER=mlx
export I_MPI_FABRICS=shm:ofi
export I_MPI_SHM=auto
export I_MPI_HYDRA_IFACE=ib0
export I_MPI_HYDRA_BRANCH_COUNT=4
export I_MPI_EXTRA_FILESYSTEM=1
export I_MPI_EXTRA_FILESYSTEM_FORCE=lustre
export I_MPI_HYDRA_PMI_CONNECT=alltoall
export I_MPI_COLL_EXTERNAL=0
export UCX_TLS=dc,dc_x,shm,self
export FI_MLX_TLS=$UCX_TLS
export KMP_STACKSIZE=4G
export KMP_MONITOR_STACKSIZE=4G
#############


# # Env from mpiauto
export DAPL_ACK_RETRY=7
export DAPL_ACK_TIMER=20
export DAPL_IB_SL=0
export DAPL_MAX_INLINE=64
export DAPL_RNR_RETRY=10
export DAPL_RNR_TIMER=12
export DAPL_UCM_CQ_SIZE=8192
export DAPL_UCM_QP_SIZE=8192
export DAPL_UCM_REP_TIME=10000
export DAPL_UCM_RETRY=7
export DAPL_UCM_RTU_TIME=8000
export DAPL_UCM_TX_BURST=100
export I_MPI_CHECK_DAPL_PROVIDER_COMPATIBILITY=0
export I_MPI_CHECK_DAPL_PROVIDER_MISMATCH=none
export I_MPI_DAPL_SCALABLE_PROGRESS=1
export I_MPI_DAPL_TRANSLATION_CACHE=1
export I_MPI_DAPL_UD_TRANSLATION_CACHE=1
export I_MPI_DAPL_UD_ACK_RECV_POOL_SIZE=8704
export I_MPI_DAPL_UD_ACK_SEND_POOL_SIZE=8704
export I_MPI_DAPL_UD_DIRECT_COPY_THRESHOLD=65536
export I_MPI_DAPL_UD_DESIRED_STATIC_CONNECTIONS_NUM=20
export I_MPI_DAPL_UD_EAGER_DYNAMIC_CONNECTION=0
export I_MPI_DAPL_UD=on
export I_MPI_DAPL_UD_PROVIDER=ofa-v2-mlx5_0-1u
export I_MPI_DAPL_UD_RDMA_MIXED=1
export I_MPI_DAPL_UD_RECV_BUFFER_NUM=8208
export I_MPI_DAPL_UD_REQUEST_QUEUE_SIZE=80
export I_MPI_DAPL_UD_RNDV_DYNAMIC_CONNECTION=1
export I_MPI_DAPL_UD_RNDV_EP_NUM=4
export I_MPI_DAPL_UD_SEND_BUFFER_NUM=8208
export I_MPI_DYNAMIC_CONNECTION=1
export I_MPI_EAGER_THRESHOLD=65536
export I_MPI_EXTRA_FILESYSTEM_LIST=lustre
export I_MPI_EXTRA_FILESYSTEM=on
export I_MPI_FABRICS=shm:dapl
export I_MPI_FALLBACK=0
export I_MPI_FALLBACK_DEVICE=disable
export I_MPI_FAST_COLLECTIVES=1
export I_MPI_HARD_FINALIZE=1
export I_MPI_HYDRA_BOOTSTRAP=slurm
export I_MPI_HYDRA_IFACE=ib0
export I_MPI_HYDRA_PMI_CONNECT=alltoall
export I_MPI_LARGE_SCALE_THRESHOLD=8192
export I_MPI_LIBRARY_KIND=release_mt
export I_MPI_PLATFORM_CHECK=0
export I_MPI_PLATFORM=uniform
export I_MPI_SCALABLE_OPTIMIZATION=0
export I_MPI_SHM_SPIN_COUNT=10
export I_MPI_SPIN_COUNT=10
export PMI_TIME=10
export OMP_NUM_THREADS=${NTHREADS_ARP}

# source  /scratch/work/lenobler/eclis/V8.0_arome/mpi_env/mpi_env_1

if [ $LIOS = 1 ]; then
  export ARPIFS_USE_XIOS=1
  export ARPIFS_XIOS_INVERT_LEVELS=1
fi


# debug
export I_MPI_DEBUG=5
export I_MPI_PIN_ORDER=compact

# add in global env
export I_MPI_PIN_DOMAIN=omp

set -vx

env > env.txt

#####################

# time /opt/softs/intel/oneapi/2023.2/mpi/2021.10.0/lib/../bin/mpiexec.hydra -print-rank-map -ppn 64 \
#   -env OMP_NUM_THREADS=2 \
#   -np 630 ./arpege \
#   : \
#   -env OMP_NUM_THREADS=1 \
#   -np 10 ./ionemo \
#   > run_stdout 2> run_stderr

time mpiexec.hydra $(mpi_list $*) > run_stdout 2> run_stderr

# time /opt/softs/intel/oneapi/2023.2/mpi/2021.10.0/lib/../bin/mpiexec.hydra -env OMP_NUM_THREADS=2 -env I_MPI_PIN_DOMAIN=omp -np 610 -ppn 62 ./arpege : -env OMP_NUM_THREADS=1 -np 10 ./ionemo > run_stdout 2> run_stderr

}