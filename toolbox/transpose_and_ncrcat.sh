#!/usr/bin/env bash
#
# transpose_and_ncrcat.sh
#
# Applies ncrcat across files scattered in all subdirs of a dir, taking as much
# file as exists in each dir. Searched dirs have an 8-digit name (YYYYMMDD)
# Input files are kept at their original location
#
# Files must have a regular naming pattern with begin and end date at filename end
# Files matching 'fx_g' are considered fixed files and are processed by simple copy
# Other files end up in directory $out/outliers

# In 1st step, files are grouped (by 'ln -s') by var+table+grid in dirs named
#   $out/tocat_<var>_<table>_<grid>
# In 2nd step, they are ncrcat-ed from these dirs to $out/series ;

# Error recovery :
#-----------------
# After each ncrcat operations, the symlinks processed are erased
# After the successful processing of a dir of symlinks, this dir is erased, and the corresponding log too
# The last date processed is written in file 'last_date-processed', and, depending
# on value of arg 'raz', step1 does process only dirs after that date
# step2 (actually ncrcating) is done unconditionnaly, while step1 is done only if arg carry_on == 0
#
# ALL THAT COMBINED, ONE CAN re-launch :
#  - IN CASE OF FAILURE in first step AND IN CASE OF COMPLEMENTING duration, BY SETTING ARG RAZ to 0
#  - in case of failure durins step2 (e.g. time limit), by setting carry_on to 1

# Issue investigation : have a look at $out/log to identify which field has an issue

# Parallel operations
#--------------------
# Use xargs to work on a thread number given by env variable maxproc (defaults
# to 1 or 40 depending on launch method)

# Use two auxilliary scripts for the benefit of using xargs : transpose.sh and ncrcat_dir.sh

# For now, not optimized for Lustre

# On 42 dirs of yearly outputs for experiment 'historical' with ~500 files each :
#    takes 50 minutes on a node with 40 threads

# Examples of sbatch launch :
# sbatch -J ncrcat $ECLIS/toolbox/transpose_and_ncrcat.sh input_dir split_freqs output_dir
#
# sbatch -J ncrcat --partition=pptparty --export=maxproc=1 $ECLIS/toolbox/transpose_and_ncrcat.sh ~/dev/toy_sous_eclis/toy_dr/nmonth/relance_nmonth1/iox_keep
# sbatch /home/gmgec/mrgu/senesi/SAVE/eclis/new_dev/toolbox/transpose_and_ncrcat.sh /scratch/work/stmartin/outputs/CMIP6/DECK/CNRM-CM6-1_historical_r4i1p1f2 /scratch/work/senesi/outputs/TECH/CNRM-CM6-1_historical_r4i1p1f2 1 1 # for a running simulation

# Debugging :
#--------------
# Can set env vars
#  - pattern   : for restricting actions to a given file name pattern (syntax as for ls)
#  - testing=1 : no actual ncrcat nor rm, and some prints


#SBATCH --ntasks=40
#SBATCH --ntasks-per-core=1
#SBATCH --time=600
#SBATCH --mem=60gb
#SBATCH --exclusive
#SBATCH --export=ALL
#SBATCH --partition=normal64
#SBATCH --qos=normal
#SBATCH --no-requeue

set -e

dir=$1  # Input directory, containing subdirs anmes YYYYMMDD
out=${2:-$dir} ; mkdir -p $out ; out=$(cd $out; pwd)  # Output directory
carry_on=${3:-0} # if set to 1, no transpose step, no intital steps, only ncrcat-ing on remaining link dirs
raz=${4:-1}  # Do you want to start from scratch (default) or to complement a previous run
on_fly=${5:-0} # If set to 1, last dir is skipped (useful if simulation is still running and files are not complete in last dir)
split_freqs=${6:-/scratch/CMIP6/V2/data/dr2xml/tl127/splitfreqs.dat} # To drive file sizes. Can also provide rather a max size (in Mbytes)
hdl=${7:-"21.14100"}
project=${8:-"default"}

pattern=${pattern:-"*nc"}
testing=${testing:-0}

#Set maxproc to 1 if not launched by sbatch and not instructed otherwise
if [[ $0 != *slurm* ]] ; then maxproc=${maxproc:-1} ; else maxproc=${maxproc:-40}  ; fi

# A trick for the case when this script is launched by sbatch
if [[ $0 == *slurm_script ]] ; then
    Path=$(scontrol show job ${SLURM_JOB_ID}|grep -i Command|sed -e 's/Command=//'| awk '{print $1}')
    here=$(dirname $Path)
else here=$(cd $(dirname $0); pwd) ; fi

cd $dir
#
transpose_last_date=0
if [ $raz -eq 0 ] && [ -f $out/transpose_last_date ] ; then
    transpose_last_date=$(cat $out/transpose_last_date)
fi

prefix=toncrcat  # Prefix for symlink dirs ; must have no '_' !

if [ $carry_on -eq 0 ] ; then
    # This is step 1
    # List subdirs which name matches pattern YYYYMMDD and which are not yet processed
    dirs1=$(cd $dir ; ls -d *)
    dirs="" ;
    for d in $dirs1 ; do
	if [ -d $d ] && [[ $d =~ [0-9]{8} ]] && [ $d -gt ${transpose_last_date:-0} ]; then
	    dirs+=" $d" ;
	fi
    done

    # Discard last dir if applicable
    [ $on_fly -eq 1 ] && dirs=$(echo $dirs | awk '{for (i=1 ; i<=NF-1 ; i++) print $i}')
    last=$(echo $dirs | awk '{print $NF}')

    # Loop on subdirs, linking each file in a new subdir named $out/tocat_variable_table_grid
    # This is done in parallel thanks to xargs
    echo "Creating symlink dirs transposing these dirs : $dirs"
    mkdir -p $out/outliers
    export UPOSTPRO
    export PROJECT=$project
    echo $dirs | xargs -P$maxproc -r -n1 $here/transpose.sh $prefix $out $out/outliers $pattern

    cd $out

    # Record which date has been reached in step1
    echo $last > transpose_last_date

    # Handle fixed files
    echo "Handling fixed files"
    for dfx in $(ls -d ${prefix}*fx_g* ${prefix}*fix_g* 2>/dev/null) ; do
	cp -f $dfx/* $out ; rm -fR ${dfx?} ;
    done
else
    cd $out
fi

# step 2 : actually ncrcating

# In each variable_table_grid subdir (except those with with 'fx_'), ncrcat all files
# using a constraint on max size or duration. This is done in parallel thanks to xargs
vtdirs1=$(ls -d ${prefix}_*_*_*)
vtdirs="" ; for d in $vtdirs1 ; do [ -d $d ] && [[ ! $d == *fx ]]  && [[ ! $d == *fix ]] && vtdirs+=" $d" ; done
echo "ncrcat-ing these dirs : $vtdirs"
if [ "$vtdirs" ] ; then
    module purge >/dev/null 2>&1
    if [[ $(uname -n) == belenos* || $(uname -n) == taranis* ]] ; then
      module load intel/2018.5.274 netcdf-c/4.7.1_V2 nco/4.6.2
    else
      module load intel netcdf-c nco >/dev/null  2>&1
    fi
    #   echo $vtdirs | cut -d " " -f 1-1  | \
    set +e
    # Choose a script depending on split_freqs being a file (or a max size)
    if [ -f $split_freqs ] ; then catscript=$here/ncrcat_dir.sh
    else catscript=$here/ncrcat_dir_by_size.sh ; fi
    #
    echo $vtdirs | \
	xargs -P$maxproc -n1 $catscript $out $split_freqs "$testing" $hdl
    if [ $? -ne 0 ] ; then
	echo "Some error(s) occured, see reports in $(ls $out/log)"
	exit 1
    fi
    set -e
    # Check if each variable_table_grid subdir has been processed
    pb="" ; for vt in $vtdirs ; do [ -d $vt ] && pb+=" ${vt/$prefix/}" ; done
    [ "$pb" ] && echo "Issue with some var-table pairs : $pb " && exit 1
fi

# Remove memory if OK
rm transpose_last_date
if [ $(ls $out/*.nc | wc -w) -eq 0 ] ; then echo "Issue : no output in $out" ; exit 1 ; fi
