[ PLUGIN_PREINSTALL ]
    NODES_IOS_EXCL=${NODES_IOS_EXCL:-0}
    NODES_IOS_SHAR=${NODES_IOS_SHAR:-0}
    NPROC_IOS_EXCL=${NPROC_IOS_EXCL:-0}
    NTHREADS_ARP=${NTHREADS_ARP:-1}
    LAROME_ECLIS=${LAROME_ECLIS:-1}
    SAVE_PACK_SRC=${SAVE_PACK_SRC:-1}  # 0 : do not copy the pack sources (*.F90...) to the depot

[ PLUGIN_INSTALL ]
   cat <<-EOF >> ${RELDIR}/${EXPID}.conf
NODES_IOS_EXCL=${NODES_IOS_EXCL}
NODES_IOS_SHAR=${NODES_IOS_SHAR}
NPROC_IOS_EXCL=${NPROC_IOS_EXCL:-0}
SAVE_PACK_SRC=${SAVE_PACK_SRC:-1}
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

# also save fort.4 and EXSEG1.nam into the actual xios output dir
# (parsed from the ts_prefix attribute in arpsfx_files.xml)
if [ -f arpsfx_files.xml ]; then
    XIOS_OUTDIR=$(grep -o 'ts_prefix="[^"]*"' arpsfx_files.xml | head -1 | sed -e 's/ts_prefix="//' -e 's/"$//')
    XIOS_OUTDIR=$(dirname "$XIOS_OUTDIR")
    mkdir -p $XIOS_OUTDIR
    cp fort.4 EXSEG1.nam $XIOS_OUTDIR/
fi

ATMBIN=${ATMEXE%/*}
PACKDIR=${ATMBIN%/*}
PACKDIR=${PACKDIR%/}
# skip the rsync for packs whose folder name starts with _upon
case "${PACKDIR##*/}" in _upon*) SAVE_PACK_SRC=0 ;; esac
if [ "${SAVE_PACK_SRC:-1}" -eq 1 ] ; then
rsync -av --include="*.F90" --include="*.fypp" --include="*.nam.h" --include="*/" --exclude="*" ${ATMBIN%/*}/src/local/ $MTOOL_STEP_DEPOT/local
fi


[ PLUGIN_COMPUTE_AFTER ]

cp NODE.001_01 $MTOOL_STEP_DEPOT/
cp run_stdout $MTOOL_STEP_DEPOT/
cp run_stderr $MTOOL_STEP_DEPOT/
cp env.txt $MTOOL_STEP_DEPOT/

# also save NODE.001_01 into the actual xios output dir
if [ -f arpsfx_files.xml ]; then
    XIOS_OUTDIR=$(grep -o 'ts_prefix="[^"]*"' arpsfx_files.xml | head -1 | sed -e 's/ts_prefix="//' -e 's/"$//')
    XIOS_OUTDIR=$(dirname "$XIOS_OUTDIR")
    cp NODE.001_01 $XIOS_OUTDIR/
fi