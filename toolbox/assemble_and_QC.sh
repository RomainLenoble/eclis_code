#!/bin/bash

# Assembly, quality control and output archival at end of a CNRM-CM CMIP6 simulation
# Must have exported environment varianbles EXPID, RUNMAIL, RELDIR, IOXKEEPDIR, IOXOUTARCH, PREPARE, PNQC, NCTIME 
#    Last three are dedicated QC scripts, and can be empty strings, if not wished
# Can also export DATADIR, as name of output dir (default is $IOXKEEPDIR/assembled)
# If first arg is 1, will first assemble output files using ncrcat_wrapper.sh

# Can run as batch job or interactively
# Can also export $maxproc , e.g. maxproc=1 for running interactively

# Synthetic output is mailed to $RUNMAIL if set, otherwise goes to stdout
# Detailed listings go to $RELDIR/listings/*out (orRELDIR/*out if RELDIR ends with "/listings"):
#        assemble_and_QC.out, nctime_overlap.out, prepare.out, pnqc.out

# Example of sbatch launch :
# EXPID=nctime2 RUNMAIL=senesi@meteo.fr IOXKEEPDIR=/scratch/work/senesi/outputs/TECH/nctime2 \
#    RELDIR=$(pwd) NCTIME=~/d/externals/nctime/nctime_wrapper.sh PREPARE=~/d/externals/prepare/do_prepare.sh \
#    PNQC=~/eclis/new_dev/toolbox/pnqc.sh sbatch assemble_and_QC.sh

##SBATCH --ntasks=40
##SBATCH --ntasks-per-core=1
#SBATCH --time=15
#SBATCH --mem=60gb
#SBATCH --exclusive
#SBATCH --export=ALL
#SBATCH --partition=normal64
#SBATCH --qos=normal
#SBATCH --no-requeue

#Set maxproc to 1 if not launched by sbatch
[[ $0 != *slurm* ]] && maxproc=1
MUST_NCRCAT=${1:-0}

# A trick for the case when this script is launched by sbatch
if [[ $0 == *slurm_script ]] ; then
    Path=$(scontrol show job ${SLURM_JOB_ID}|grep -i Command|sed -e 's/Command=//'| awk '{print $1}')
    here=$(dirname $Path)
else here=$(cd $(dirname $0); pwd) ; fi


set -x
#set -e

out=QC.out.tmp.$$ ; > $out
QCMAIL=$RUNMAIL
[[ $(uname -n) =~ beaufix* ]] && relais="ssh beaufixtransfert7"
[[ $(uname -n) =~ prolix*  ]] && relais="ssh prolixtransfert7"

# Avoid next scripts to send a mail
export RUNMAIL=

if [[ $RELDIR == */listings ]] ; then LISTINGS=$RELDIR ; else LISTINGS=$RELDIR/listings ; fi 
# In case RELDIR is not an experiment relance directory
mkdir -p $LISTINGS

ok=1

if [ $MUST_NCRCAT -eq 1 ] ; then
    DATADIR=${DATADIR:-$IOXKEEPDIR/assembled}
    maxproc=${maxproc:-40} $here/transpose_and_ncrcat.sh $IOXKEEPDIR $DATADIR
    if [ $? -eq 0 ] ; then 
	echo -e "\n----------------------------------------------------------------------------------" >> $out
	echo "ncrcat-ing experiment outputs was successful. Output files are at $DATADIR " >> $out
	echo -e "----------------------------------------------------------------------------------------\n" >> $out

    else
	ok=0
	subject="Experiment ${EXPID:-unknown} - final ncrcat has issues ! "
	echo "See $(ls $DATADIR/log/*)" >> $out
    fi
else
    DATADIR=${DATADIR:-$IOXKEEPDIR}
fi

repnctime=1
if [ $ok -eq 1 ] ; then
    
    if [ "$NCTIME" ] ;then
	nctime_maxproc=${maxproc:-40} eval $NCTIME $DATADIR > $LISTINGS/nctime_overlap.out 2>&1
	repnctime=$?
	if [ $MUST_NCRCAT -eq 1 ] ; then
	    nctime_maxproc=${maxproc:-40} nctime_option=axis eval $NCTIME $DATADIR >> $LISTINGS/nctime_overlap.out 2>&1
	    repnctime=$(( repnctime + $? ))
	fi
	echo -e "\n----------------------------------------------------------------------------------" >> $out
	echo "Nctime QC exit code is $repnctime - see $LISTINGS/nctime_overlap.out for details" >> $out
	echo -e "----------------------------------------------------------------------------------------\n" >> $out
    else
	repnctime=0
    fi
    if [ $PREPARE ] ; then
	maxproc=${maxproc:-40} $PREPARE $DATADIR > $LISTINGS/prepare.out 2>&1
	repprepare=$?
	echo -e "\n----------------------------------------------------------------------------------" >> $out
	echo "PrePARE QC exit code is $repprepare - see $LISTINGS/prepare.out for details" >> $out
	echo -e "---------------------------------------------------------------------------------------\n" >> $out
    fi
    if [ $PNQC ] ; then
	# Sur un run d'un mois, avec 570 fichiers de l'ordre de 2Go maxi, on utilise 13 Go et 8 minutes avec 10 procs
	maxproc=10 $PNQC $DATADIR > $LISTINGS/pnqc.out 2>&1
	echo -e "\n-----------------------------------------------------------------------------------"  >> $out
	echo -e "PNQC results (also available at $LISTINGS/pnqc.out) " >> $out
	echo -e "----------------------------------------------------------------------------------------\n\n\n" >> $out
	cat $LISTINGS/pnqc.out   >> $out
    fi

    if [ $repnctime -eq 0 ] && [ $MUST_NCRCAT -eq 1 ] && [ $IOXOUTARCH ]; then 
	# Copy outputs to archive machine
	nb=$($here/safe_ftput.sh $DATADIR $IOXOUTARCH 2>&1)
	ftput_exit=$?
	if [ $ftput_exit -eq 0 ] ; then
	    echo -e "\n-----------------------------------------------------------------------------------"  >> $out
	    echo " $nb files have been transfered on archive at $IOXOUTARCH" >> $out
	    echo -e "\n-----------------------------------------------------------------------------------"  >> $out
	    if [ ${LCAN_ERASE_AFTER_TRANSFER:-0} -eq 1 ] ; then
		rm -fR $IOXKEEPDIR
		echo -e "\n-----------------------------------------------------------------------------------"  >> $out
		echo "All outputs have been erased from $IOXKEEPDIR" >> $out
		echo -e "\n-----------------------------------------------------------------------------------"  >> $out
	    else
		echo -e "\n-----------------------------------------------------------------------------------"  >> $out
		echo "You have to perform house-keeping of $(cd $IOXKEEPDIR ; du -sh) of data in $IOXKEEPDIR" >> $out
		echo -e "\n-----------------------------------------------------------------------------------"  >> $out
	    fi
	else
	    echo -e "\n-----------------------------------------------------------------------------------"  >> $out
	    echo "Issue with outputs transfer to archive. Please retry later by : " >> $out
	    echo "      $here/safe_ftput.sh $DATADIR $IOXOUTARCH" >> $out
	    echo -e "\n-----------------------------------------------------------------------------------"  >> $out
	fi
    else
	if [ $MUST_NCRCAT -eq 1 ] ; then 
	    echo "No file was archived, repnctime=$repnctime, IOXOUTARCH=$IOXOUTARCH"
	fi
    fi
fi


if [ $QCMAIL ] ; then
    subject=${subject:-"Experiment ${EXPID:-unknown} - results for final steps"}
    $relais mail -s \"$subject\" $QCMAIL < $out
fi
cat $out
rm $out
