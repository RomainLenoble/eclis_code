#!/bin/bash

# Script pour re-traiter des données par assemble_and_QC, pour un peu tous les cas
# A noter : quand les données sont prises d'hendrix, on ne les écrase pas (on écrit 
# les données retraitées dasn un répertoire frère)

set -x
user=stmartin
MIPS=DECK
export EXPID=CNRM-CM6-1_historical_r10i1p1f2 # CNRM-ESM2-1_sspfix  #CNRM-ESM2-1_esm-piControl-spinup_r1i1p1f2
NCRCAT=0 # 0/1 ...
LSAVE_ORIGINALS=0 # 0/1
from_hendrix=1  # 0/1
export PATTERNS=".*"  # Used only if from_hendrix=1
#export PATTERNS="tas_Amon.*"  # Used only if from_hendrix=1

#export QC_is_blocking=0 # Only for wizzards

# No need to change anything below that line, usually
################################################################

export NCTIME="CFsubhr_frequency=30 /scratch/CMIP6/V2/externals/nctime-4.5/nctime_wrapper.sh"
export PREPARE=/scratch/CMIP6/V2/externals/prepare/do_prepare.sh
export IOXOUTARCH=/home/${user}/CMIP6/${MIPS}/${EXPID}/iox/output

export RUNMAIL=senesi@meteo.fr
if [ $user = $(whoami) ] ; then
    export RELDIR=/home/gmgec/mrgu/${user}/relances/CMIP6/${MIPS}/${EXPID}
else
    [ $from_hendrix -eq 0 ] && \
	echo "Cannot work in a dir owned by another user, try with from_hendrix=1" && exit 1
    export RELDIR=/scratch/utmp/$(whoami)/postpros ; mkdir -p $RELDIR $RELDIR/listings
fi

if [ $from_hendrix -eq 0 ] ; then

    # if data are still stored on beaufix/prolix
    export IOXKEEPDIR=/scratch/work/${user}/outputs/CMIP6/${MIPS}/${EXPID}
    [ "$NCRCAT" = 0 ] && export DATADIR=${IOXKEEPDIR}

else

    # data are taken from hendrix; want to set another output dir
    if [ $user = $(whoami) ] ; then 
	export ALTOUTARCH=/home/${user}/CMIP6/${MIPS}/${EXPID}/iox/output_postprocessed
    else
	export ALTOUTARCH=/home/$(whoami)/CMIP6/${MIPS}/${EXPID}/iox/output_postprocessed
    fi
fi


jobout=${RELDIR}/listings/assemble_and_QC_postpro.out #.%A

sbatch -N 1 -J ${EXPID}_postpro --out=$jobout \
       $(pwd)/assemble_and_QC.sh $NCRCAT 0 0 $LSAVE_ORIGINALS
#       /scratch/CMIP6/V2/eclis_V6.37/toolbox/assemble_and_QC.sh $NCRCAT 0 0 $LSAVE_ORIGINALS
# 
