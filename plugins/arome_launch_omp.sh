[ PLUGIN_PREINSTALL ]
    NODES_IOS_EXCL=${NODES_IOS_EXCL:-0}
    NODES_IOS_SHAR=${NODES_IOS_SHAR:-0}
    NPROC_IOS_EXCL=${NPROC_IOS_EXCL:-0}
    NTHREADS_ARP=${NTHREADS_ARP:-1}
    LAROME_ECLIS=${LAROME_ECLIS:-1}

[ PLUGIN_INSTALL ]
   cat <<-EOF >> ${RELDIR}/${EXPID}.conf
NODES_IOS_EXCL=${NODES_IOS_EXCL}
NODES_IOS_SHAR=${NODES_IOS_SHAR}
NPROC_IOS_EXCL=${NPROC_IOS_EXCL:-0}
EOF

[ PLUGIN_COMPUTE_BEFORE ]

# RL add for saving
# save nml, local and xios
cp fort.4 $MTOOL_STEP_DEPOT/

# save xios files
# Check if there are any .xml files before copying
if ls *.xml 1> /dev/null 2>&1; then
    mkdir $MTOOL_STEP_DEPOT/xios
    cp *.xml $MTOOL_STEP_DEPOT/xios/
fi
ATMBIN=${ATMEXE%/*}
rsync -av --include="*.F90" --include="*.fypp" --include="*.nam.h" --include="*/" --exclude="*" ${ATMBIN%/*}/src/local/ $MTOOL_STEP_DEPOT/local


[ PLUGIN_COMPUTE_AFTER ]

cp NODE.001_01 $MTOOL_STEP_DEPOT/
cp run_stdout $MTOOL_STEP_DEPOT/
cp run_stderr $MTOOL_STEP_DEPOT/
cp env.txt $MTOOL_STEP_DEPOT/