#!/bin/bash

# Script pour re-traiter des données par assemble_and_QC, pour un peu tous les cas

# Les données d'entrée sont supposées être sur hendrix ou sur scratch,
# à un emplacement conventionnel (déductible du nom d'expérience), et
# seront archivées sur hendrix à l'emplacement conventionnel
# Néanmoins : quand les données sont prises d'hendrix, on ne les écrase pas (on écrit 
# les données retraitées dans un répertoire frère : output_postprocessed)

# Un 'user' peut post-traiter les données d'un autre 'user' (mais dans le
# cas de données sur scratch, ca ne marche que s'il demande
# l'assemblage).  Ca change bien sûr la partie 'user' du répertoire de
# destination 

set -x

RUNMAIL=myself@meteo.fr
EXPID=CNRM-ESM2-1_hist-1950HC_r2i1p1f2
MIP=AerChemMIP
#user=michou
user=$(whoami)         # mettre celui qui a fait l'expé, si besoin
from_hendrix=0          # 0/1 - prend-on les données sur hendrix ?
NCRCAT=1                # 0/1 - Veut-on re-faire la phase d'assemblage
LSAVEORIGINALS=1        # 0/1 - Utilisé seulement si from_hendrix=0 et NCRCAT=1. Les 
                        # fichiers assemblés sont alors sauvés avant d'être davantage modifiés 
PATTERNS=".*"    # utilisé seulement si from_hendrix=1; permet de sélectionner les données;
                 # exemple : "tas_Amon.*"  


################################################################
# No need to change anything below that line, usually
################################################################

#QC_is_blocking=0 # Pour experts : quand on veut forcer l'archivage sur hendrix de fichiers non-conformes
DONT_SEND=0
#IOXOUTARCH is the input dir if from_hendrix=1; and ouput_dir if from_hendrix=0
IOXOUTARCH=/home/${user}/CMIP6/${MIP}/${EXPID}/iox/output 

here=$(cd $(dirname $0); pwd)
NCTIME="CFsubhr_frequency=30 /scratch/CMIP6/V2/externals/nctime-4.5/nctime_wrapper.sh"
PREPARE=/scratch/CMIP6/V2/externals/prepare/do_prepare.sh
#PNQC=$here/pnqc.sh  # For now, pnqc do not scale


if [ $user = $(whoami) ] ; then
    # Use actual relance dir for listings
    RELDIR=~${user}/relances/CMIP6/${MIP}/${EXPID}
else
    # Create a dedicated dir for listings and (if requested) assembled data
    RELDIR=/scratch/utmp/$(whoami)/postpros/CMIP6/$MIP/$EXPID ;
    mkdir -p $RELDIR $RELDIR/listings
fi
echo "Listings will be available in directory $RELDIR/listings"


if [ $from_hendrix -eq 0 ] ; then
    # if data are still stored on /scratch, compute and set input dir name
    IOXKEEPDIR=/scratch/work/${user}/outputs/CMIP6/${MIP}/${EXPID}
    # Set a working dir name if data dir belongs to another user
    if [ $user != $(whoami) ] ; then
	# Cannot use default DATADIR, which we do not own
	DATADIR=$RELDIR/assembled
	if [ $NCRCAT -eq 0 ] && [ ! -d $DATADIR ] ; then 
	    echo "When processing data on scratch owned by another user, must yet have NCRCAT=1 " && exit 1
	fi
    fi
fi

if [ $from_hendrix -ne 0 ] || [ $user != $(whoami) ] ; then
    # data are taken from hendrix or default hendrix output dir belongs to another user ->
    # want to set explicitly an output dir which is not the input dir
    ALTOUTARCH=/home/$(whoami)/CMIP6/${MIP}/${EXPID}/iox/output_postprocessed
fi

jobout=${RELDIR}/listings/assemble_and_QC_postpro.out.%A

export EXPID RUNMAIL PATTERNS NCTIME PREPARE PNQC IOXOUTARCH RELDIR ALTOUTARCH DATADIR QC_is_blocking IOXKEEPDIR
sbatch -N 1 -J ${EXPID}_postpro --out=$jobout $here/assemble_and_QC.sh $NCRCAT $DONT_SEND 0 $LSAVEORIGINALS
