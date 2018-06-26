#!/bin/bash
set -x 
# Applies ncrcat across files scattered in all subdirs of a dir, taking as much
# file as exists in each dir

# Can be re-run after some failures , e.g. dtimeout

# Searched dirs have an 8-digit name (YYYYMMDD)
# Files must have a regular naming pattern with begin and end date at filename end 
# Files that do not match the pattern (e.g. fixed files) are simply copied 

# Files are first grouped (by 'mv') by var+table in dirs named tocat_<var>_<table>
# then ncrcat-ed from these dirs to $out/series ; after each ncrcat operation,
# its inputs are moved to dir processed/tocat_var_tab (in order to recover in case
# of failure or logic error, and to carry on an interrupted operation)

# Use xargs to work on a thread number given by env variable maxproc (defaults
# to 1 or 40 depending on launch method) 

# Use an auxilliary script for using xargs : ncrcat_dir.sh

# For now :
#  - not optimized for Lustre
#  - does not create new uuids for output files
#  - does not erase input files

# Not yet tested at scale (e.g. 150 dirs * 600 files per dir)
# On 10 dirs of yearly toy (25*12*L9) amip outputs with ~500 files each :
#    takes 15 minutes on a node with 40 threads

# Examples of sbatch launch :
# sbatch -J ncrcat $ECLIS/toolbox/transpose_and_ncrcat.sh input_dir split_freqs output_dir
#
# sbatch -J ncrcat --partition=pptparty --export=maxproc=1 $ECLIS/toolbox/transpose_and_ncrcat.sh ~/dev/toy_sous_eclis/toy_dr/nmonth/relance_nmonth1/iox_keep 

#SBATCH --ntasks=40
#SBATCH --ntasks-per-core=1
#SBATCH --time=300
#SBATCH --mem=60gb
#SBATCH --exclusive
#SBATCH --export=ALL
#SBATCH --partition=normal64
#SBATCH --qos=normal
#SBATCH --no-requeue

dir=$1
split_freqs=${2:-/scratch/CMIP6/V2/data/dr2xml/tl127/splitfreqs.dat}
out=${3:-$dir} ; mkdir -p $out ; out=$(cd $out; pwd)

#Set maxproc to 1 if not launched by sbatch and not instructed otherwise
if [[ $0 != *slurm* ]] ; then maxproc=${maxproc:-1} ; else maxproc=${maxproc:-40}  ; fi

# A trick for the case when this script is launched by sbatch
if [[ $0 == *slurm_script ]] ; then
    Path=$(scontrol show job ${SLURM_JOB_ID}|grep -i Command|sed -e 's/Command=//'| awk '{print $1}')
    here=$(dirname $Path)
else here=$(cd $(dirname $0); pwd) ; fi

cd $dir
# List subdirs which name matches pattern YYYYMMDD
dirs1=$(cd $dir ; ls -d *)
dirs="" ; for d in $dirs1 ; do [ -d $d ] && [[ $d =~ [0-9]{8} ]] && dirs+=" $d" ; done

# Loop on subdirs, moving each file in a new subdir named tocat_variable_table
mkdir -p outliers 
for d in $dirs ; do
    cd $d
    pwd
    ls
    for file in $(ls *nc) ; do
	vartab=$(echo $file | cut -d "_" -f 1-2)
	[ $vartab == $file ] && echo "Issue with $file" && mv $file ../outliers && continue
	mkdir -p ../tocat_$vartab
	mv $file ../tocat_$vartab
    done
    cd ..
done

# In each variable_table subdir (except ending with 'fx'), ncrcat all files
# using a constraint on max size or duration. This is done in parallel thanks to xargs
vtdirs1=$(ls -d tocat_*_*)
vtdirs="" ; for d in $vtdirs1 ; do [ -d $d ] && [[ ! $d == *fx ]] && vtdirs+=" $d" ; done
if [ "$vtdirs" ] ; then 
    mkdir -p series processed 
    echo $vtdirs | cut -f 1-1600  | \
	xargs -P$maxproc -n1 $here/ncrcat_dir.sh $(cd series; pwd) $(cd processed ; pwd) $split_freqs
fi

# Handle fixed files
for dfx in $(ls -d *fx) ; do cp $dfx/* series ; done

exit 0
