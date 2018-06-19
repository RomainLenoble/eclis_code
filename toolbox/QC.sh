#!/bin/bash

# Quality control step at end of a CNRM-CM CMIP6 simulation
# Must have exported environment varianbles EXPID, RUNMAIL, RELDIR, IOXKEEP, PREPARE, PNQC, NCTIME
#    Last three are dedicated QC scripts, and can be empty strings, if not wished
# If first arg is 1, will first assemble output files using ncrcnat_wrapper.sh

# Can run as batch job or interactively
# Can also export $maxproc , e.g. maxproc=1 for running interactively

# Synthetic output is mailed ot RUNMAIL if set, otherwise goes to stdout
# Detailed listings goes to $RELDIR/listings/*out

# Example of sbatch launch :
# EXPID=nctime2 RUNMAIL=senesi@meteo.fr IOXKEEP=/scratch/work/senesi/outputs/TECH/nctime2 \
#    RELDIR=$(pwd) NCTIME=~/d/externals/nctime/nctime_wrapper.sh PREPARE=~/d/externals/prepare/do_prepare.sh \
#    PNQC=~/eclis/new_dev/toolbox/pnqc.sh sbatch QC.sh

#SBATCH --ntasks=40
#SBATCH --ntasks-per-core=1
#SBATCH --time=15
#SBATCH --mem=60gb
#SBATCH --exclusive
#SBATCH --export=ALL
#SBATCH --partition=normal64
#SBATCH --qos=normal
#SBATCH --no-requeue

#Set maxproc to 1 if not launched by sbatch
[[ $0 != *slurm* ]] && maxproc=1

# A trick for the case when this script is launched by sbatch
if [[ $0 == *slurm_script ]] ; then
    Path=$(scontrol show job ${SLURM_JOB_ID}|grep -i Command|sed -e 's/Command=//'| awk '{print $1}')
    here=$(dirname $Path)
else here=$(cd $(dirname $0); pwd) ; fi


set -x
set -e
env
out=QC.out.tmp.$$ ; > $out

QCMAIL=$RUNMAIL
# Avoid next scripts to send a mail
export RUNMAIL=

HAS_TO_NCRCAT=${1:-0}
if [ $HAS_TO_NCRCAT -eq 1 ] ; then
    echo "Cannot yet perform QC when LIOXSAFE=1" >>$out
    exit 0
    mkdir ${IOXKEEP}.tmp
    $here/ncrcat_wrapper.sh $IOXKEEP ${IOXKEEP}.tmp 40
    mv ${IOXKEEP} ${IOXKEEP]}.old
    mv ${IOXKEEP}.tmp ${IOXKEEP}
fi


# In case RELDIR is not an experiment relance directory
mkdir -p $RELDIR/listings/

if [ $NCTIME ] ;then
    nctime_maxproc=${maxproc:-40} $NCTIME $IOXKEEP > $RELDIR/listings/nctime_overlap.out 2>&1
    repnctime=$?
    echo -e "\n----------------------------------------------------------------------------------" >> $out
    echo "Nctime QC exit code is $repnctime - see $RELDIR/listings/nctime_overlap.out for details" >> $out
    echo -e "----------------------------------------------------------------------------------------\n" >> $out
fi
if [ $PREPARE ] ; then
    maxproc=${maxproc:-40} $PREPARE $IOXKEEP > $RELDIR/listings/prepare.out 2>&1
    repprepare=$?
    echo -e "\n----------------------------------------------------------------------------------" >> $out
    echo "PrePARE QC exit code is $repprepare - see $RELDIR/listings/prepare.out for details" >> $out
    echo -e "---------------------------------------------------------------------------------------\n" >> $out
fi
if [ $PNQC ] ; then
    # Sur un run d'un mois, avec 570 fichiers de l'ordre de 2Go maxi, on utilise 13 Go et 8 minutes avec 10 procs
    maxproc=10 $PNQC $IOXKEEP > $RELDIR/listings/pnqc.out 2>&1
    echo -e "\n-----------------------------------------------------------------------------------"  >> $out
    echo -e "PNQC results (also available at $RELDIR/listings/pnqc.out) " >> $out
    echo -e "----------------------------------------------------------------------------------------\n" >> $out
    cat $RELDIR/listings/pnqc.out   >> $out
fi

if [ $QCMAIL ] ; then
    subject="Experiment ${EXPID:-unknown} - QC results"
    [[ $(uname -n) =~ beaufix* ]] && relais="ssh beaufixtransfert7"
    [[ $(uname -n) =~ prolix*  ]] && relais="ssh prolixtransfert7"
    $relais mail -s \"$subject\" $QCMAIL < $out
fi
cat $out
rm $out
