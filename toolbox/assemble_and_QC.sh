#!/bin/bash

# Assembly, quality control and output archival at end of a CNRM-CM CMIP6 simulation

# Must have exported environment varianbles EXPID, RUNMAIL, RELDIR, IOXKEEPDIR, IOXOUTARCH, PREPARE, PNQC, NCTIME 
#    Last three are dedicated QC scripts, and can be empty strings, if not wished
# Can also export DATADIR, as name of local output dir for assembled data (default is $IOXKEEPDIR/assembled)

# If first arg is 1, will first assemble output files using ncrcat_wrapper.sh and send file to archive machine.
#      In that case, steps after assembling will use DATADIR=IOXKEEPDIR/assembled, except if set in environment
#      Otherwise, will use DATADIR=IOXKEEPDIR, except if set in environment
#      So, when re-launching after succesful assembling, you should set yourself DATADIR=$IOXKEEPDIR/assembled
# If second arg is 1, will send file to archive machine anyway. 
# If third arg is 1, we assume we are going on assembling files after a first run, which undergoes
#    e.g. a time limit, and so, the 'transpose' and other initial steps of transpose_and_ncrcat.sh
#    are not done
# If fourth arg is 1, apply a multiplicative factor to ozone files (and move original files to $DATADIR/ozone_originals)
# For some experiments, fix the branch_time_* attributes in all files

# Can run as batch job or interactively
# Can also export $maxproc , e.g. maxproc=1 for running interactively (default is 40)
# Can also export $nctime_maxproc for setting a distinct value of proc number for nctime

# Summary output is mailed to $RUNMAIL if set, otherwise goes to stdout
# Detailed listings go to $RELDIR/listings/*out (or RELDIR/*out if RELDIR ends with "/listings"):
#        assemble_and_QC.out, nctime_overlap.out, prepare.out, pnqc.out

# Example of sbatch launch :
# EXPID=nctime2 RUNMAIL=senesi@meteo.fr IOXKEEPDIR=/scratch/work/senesi/outputs/TECH/nctime2 \
#    RELDIR=$(pwd) NCTIME=~/d/externals/nctime/nctime_wrapper.sh PREPARE=~/d/externals/prepare/do_prepare.sh \
#    PNQC=~/eclis/new_dev/toolbox/pnqc.sh sbatch assemble_and_QC.sh

##SBATCH --ntasks=40
##SBATCH --ntasks-per-core=1
#SBATCH --time=1440
#SBATCH --mem=60gb
#SBATCH --exclusive
#SBATCH --export=ALL
#SBATCH --partition=normal64
#SBATCH --qos=normal

[[ $0 != *slurm* ]] && maxproc=1
MUST_NCRCAT=${1:-0}
MUST_SEND=${2:-0}
CARRY_ON_NCRCAT=${3:-0}
FIX_OZONE=${4:-1}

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

if [[ -d $RELDIR/listings ]] ; then
    LISTINGS=$RELDIR/listings ;
else
    LISTINGS=$RELDIR ; mkdir -p $LISTINGS 
fi 


ok=1


if [ $MUST_NCRCAT -eq 1 ] ; then
    DATADIR=${DATADIR:-$IOXKEEPDIR/assembled}
    maxproc=${maxproc:-40} $here/transpose_and_ncrcat.sh $IOXKEEPDIR $DATADIR $CARRY_ON_NCRCAT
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

if [ $FIX_OZONE -eq 1 ] ; then
    o3files=$(ls $DATADIR/o3_*_CNRM-CM6-1_*nc)
    mkdir -p $DATADIR/ozone_originals
    module clear
    module load intel netcdf/4.4.0 nco
    for ofile in $o3files ; do
	# fix values only if not already done
	ncdump -h $ofile | grep fixed_for_unit && continue
	cp -f $ofile $DATADIR/ozone_originals
	ncap2 -O -h -s 'o3=o3*28.9644/47.9942' $ofile $ofile
	ncatted -O -h -a fixed_for_unit,global,o,i,1 $ofile
	ncatted -O -h -a tracking_id,global,m,c,"hdl:21.14100/$(uuidgen)" $ofile
    done					  
fi >> $out

repnctime=1
if [ $ok -eq 1 ] ; then
    #
    if [ "$NCTIME" ] ;then
	if [ -z $nctime_maxproc ] ; then
	    if [ $maxproc -eq 1 ] ; then
		nctime_maxproc=1
	    else
		if [ $maxproc -le 10 ] ;
		then nctime_maxproc=$maxproc
		else nctime_maxproc=10; fi
	    fi
	fi
	#
	nctime_maxproc=$nctime_maxproc eval $NCTIME $DATADIR > $LISTINGS/nctime_overlap.out 2>&1
	repnctime=$?
	if [ $MUST_NCRCAT -eq 1 ] ; then
	    nctime_maxproc=$nctime_maxproc nctime_option=axis eval $NCTIME $DATADIR >> $LISTINGS/nctime_overlap.out 2>&1
	    repnctime=$(( repnctime + $? ))
	fi
	echo -e "\n----------------------------------------------------------------------------------" >> $out
	echo "Nctime QC exit code is $repnctime - see $LISTINGS/nctime_overlap.out for details" >> $out
	echo -e "----------------------------------------------------------------------------------------\n" >> $out
	$here/safe_ftput.sh $LISTINGS $IOXOUTARCH/../.. "" nctime_overlap.out &
    else
	repnctime=0
    fi
    #
    # Fix branch_times for some experiments that were launched with wrong parameters
    if [[ $EXPID =~ CNRM-ESM2-1_ssp.* ]] || [[ $EXPID =~ CNRM-ESM2-1_hist.*-1950HC.* ]] ; then 
	$here/fix_branch_times.sh $DATADIR
    fi
    #
    if [ $PREPARE ] ; then
	maxproc=${maxproc:-40} $PREPARE $DATADIR > $LISTINGS/prepare.out 2>&1
	repprepare=$?
	echo -e "\n----------------------------------------------------------------------------------" >> $out
	echo "PrePARE QC exit code is $repprepare - see $LISTINGS/prepare.out for details" >> $out
	echo -e "---------------------------------------------------------------------------------------\n" >> $out
    else
	repprepare=0
    fi
    #
    if [ $PNQC ] ; then
	# Sur un run d'un mois, avec 570 fichiers de l'ordre de 2Go maxi, on utilise 13 Go et 8 minutes avec 10 procs
	maxproc=10 $PNQC $DATADIR > $LISTINGS/pnqc.out 2>&1
	echo -e "\n-----------------------------------------------------------------------------------"  >> $out
	echo -e "PNQC results (also available at $LISTINGS/pnqc.out) " >> $out
	echo -e "----------------------------------------------------------------------------------------\n\n\n" >> $out
	cat $LISTINGS/pnqc.out   >> $out
	$here/safe_ftput.sh $LISTINGS $IOXOUTARCH/../.. "" pnqc.out &
    fi
    #
    if [ $repnctime -eq 0 ] && [ $repprepare -eq 0 ] && [ $MUST_NCRCAT -eq 1 -o $MUST_SEND -eq 1 ] && [ $IOXOUTARCH ]; then 
	# Copy outputs to archive machine
	$here/safe_ftput.sh $DATADIR $IOXOUTARCH "" "*.nc" > $LISTINGS/safe_ftput.out 2>&1
	ftput_exit=$?
	nb=$(ls $DATADIR/*.nc | wc -w)
	if [ $ftput_exit -eq 0 ] ; then
	    echo -e "\n-----------------------------------------------------------------------------------"  >> $out
	    echo " All ($nb) files have been transfered on archive at $IOXOUTARCH - see $LISTINGS/safe_ftput.out"  >> $out
	    echo -e "\n-----------------------------------------------------------------------------------"  >> $out
	    if [ ${LCAN_ERASE_AFTER_TRANSFER:-0} -eq 1 ] ; then
		rm -fR $IOXKEEPDIR
		echo -e "\n-----------------------------------------------------------------------------------"  >> $out
		echo "All outputs have been erased from $IOXKEEPDIR" >> $out
		echo -e "\n-----------------------------------------------------------------------------------"  >> $out
	    else
		echo -e "\n-----------------------------------------------------------------------------------"  >> $out
		echo "You have to perform house-keeping for $(cd $IOXKEEPDIR ; du -sh | cut -d " " -f 1 ) of data in $IOXKEEPDIR" >> $out
		echo -e "-----------------------------------------------------------------------------------"  >> $out
	    fi
	else
	    echo -e "\n-----------------------------------------------------------------------------------"  >> $out
	    echo "Issue with outputs transfer to archive. Please retry later by : " >> $out
	    echo "      $here/safe_ftput.sh $DATADIR $IOXOUTARCH" >> $out
	    echo -e "-----------------------------------------------------------------------------------"  >> $out
	fi
	$here/safe_ftput.sh $LISTINGS $IOXOUTARCH/../.. "" safe_ftput.out &
    else
	if [ $MUST_NCRCAT -eq 1 -o $MUST_SEND -eq 1 ] ; then 
	    echo -e "\n-----------------------------------------------------------------------------------"  >> $out
	    echo "No file was archived, repnctime=$repnctime, repprepare=$repprepare, IOXOUTARCH=$IOXOUTARCH" >> $out
	    echo -e "\n-----------------------------------------------------------------------------------"  >> $out
	fi
    fi
fi


if [ $QCMAIL ] ; then
    subject=${subject:-"Experiment ${EXPID:-unknown} - results for final steps"}
    $relais mail -s \"$subject\" $QCMAIL < $out
fi
cat $out
$here/safe_ftput.sh $(pwd) $IOXOUTARCH/../.. "" $out
rm $out
