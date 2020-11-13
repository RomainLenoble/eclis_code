#!/usr/bin/env bash
set -x 
# Applies ncrcat across files scattered in all subdirs of a dir, taking as much
# file as exists in each dir
# Files must have a regular naming pattern with begin and end date at filename end (see $regexp)
# Files that do not match the pattern (e.g. fixed files) are simply copied 

# Assumes that ls can list these dirs in adequate order, and that a break for a
# pattern existence along dirs sequence must translate in a break in ncrcat inputs
# (and that no other break is needed)

# Using xargs, works on thread number given by third arg (defaults to 1 or 40 depending on launch method) 
# Use an auxilliary script for using xargs

# For now :
#  - does not create new uuids for output files
#  - does not put a limit on assembled file size
#  - does not erase input files

# Not yet tested at scale (e.g. 150 dirs * 600 files per dir)
# On 10 dirs of yearly toy (25*12*L9) amip outputs with ~500 files each :
#    takes 15 minutes on a node with 40 threads

# Example of sbatch launch :
# sbatch -J ncrcat $ECLIS/toolbox/ncrcat_wrapper.sh input_dir output_dir 

#SBATCH --ntasks=40
#SBATCH --ntasks-per-core=1
#SBATCH --time=59
#SBATCH --mem=60gb
#SBATCH --exclusive
#SBATCH --export=ALL
#SBATCH --partition=normal64
#SBATCH --qos=normal
#SBATCH --no-requeue

dir=$1
out=${2:-$dir} ; mkdir -p $out ; out=$(cd $out; pwd)

#Set maxproc to 1 if not launched by sbatch and not instructed otherwise
if [[ $0 != *slurm* ]] ; then maxproc=${maxproc:-1} ; else maxproc=40 ; fi

# A trick for the case when this script is launched by sbatch
if [[ $0 == *slurm_script ]] ; then
    Path=$(scontrol show job ${SLURM_JOB_ID}|grep -i Command|sed -e 's/Command=//'| awk '{print $1}')
    here=$(dirname $Path)
else here=$(cd $(dirname $0); pwd) ; fi

patterns=$out/ncrcat.patterns.tmp.$$
fixed=$out/ncrcat.fixed.tmp.$$

# A regular expression to match various parts of filenames
regexp=".*/(.*)_([0-9]{4,14})([-_])([0-9]{4,14})(.*).nc"

# List the various filename patterns
files=$(cd $dir ; ls */*.nc)
> $patterns ; >$fixed
for f in $files ; do
    pattern=$(echo $f | sed -r -e "s%$regexp%\1YYYYMMDD\5%")
    if [ $pattern != $f ] ; then
	echo $pattern >> $patterns
    else
	# Fixed field
	echo $(basename $f) > $fixed
    fi
done
sort -u $patterns > ${patterns}.sorted
cat  ${patterns}.sorted
sort -u $fixed > ${fixed}.sorted
cat ${fixed}.sorted 
module load intel nco
cd $dir
cat ${patterns}.sorted | head -n 10000 | xargs -P$maxproc -n1 $here/ncrcat_internal.sh $out $regexp
cd $dir
while read f ; do
    for d in $(ls) ; do
	[ ! -d $d ] && continue
	[ -f $d/$f ] && cp $d/$f $out && break 1
    done
done < ${fixed}.sorted
#rm $patterns ${patterns}.sorted $fixed ${fixed}.sorted
exit 0
