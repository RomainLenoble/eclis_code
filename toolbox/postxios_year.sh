#!/usr/bin/env bash
set -ex
#---------------------------------
# General doc for a script for post-processing some run outputs (e.g. Xios ones) in Eclis 
# Valid for Eclis V6.11, and maybe beyond ...
#---------------------------------
# Text below uses these argument names :
expid=$1
year=$2
month=$3
patterns=$4
ftios=$5
at_end=$6
postsave=$7
posterase=$8
shift ; target_host=$8
shift ; target_dir=$8

# For use in Eclis, such a script must :
#   - identify the directories to process, on the basis of directory $ftios
#     complementing it with any iosdir$year$month value
#     it wishes (as e.g. only the current $year$month, or more ) 
#   - identify the relevant files there (those matching argument $patterns)
#   - process it as he wants
#   - echo on file '$postsave' a list of files to save on archive machine 
#     (as paths relatives to $ftexp)
#   - echo on file '$posterase' a list of directories (full paths) that can 
#     be erased after archiving (for house keeping)

#   - optionnally, if $target_host is non-empty, also ftput each saved file
#     to that machine on $target_dir

# Notes 
#  - arg 'AT_END' tells if this is the last run for the experiment
#    (useful to archive e.g. an uncomplete year)
#  - at launch the CWD is Eclis's $ftexp

# Ths script is called by Eclis as :
# $POSTIOS $EXPID $YEAR $MONTH "$IOSOUTPATT" ${FTIOSOUT} iosdir $AT_END $FTEXP/postout \
#     $FTEXP/postsave $FTEXP/posterase "$MACH_ANALYSIS" "$DIR_ANALYSIS"
#
#---------------------------------
# End of general doc for such scripts
#---------------------------------

#---------------------------------
# Specific doc :
#---------------------------------

# This very script applies to a standard case : input filenames are
# monthly ones, and one wishes to 'cat' them in yearly files
# Also, they do not include any date/year/month sequence, but may include a
# non-instantiated string 'EXPID'(that will be instantiated)
# And FTIOSOUT is assumed to look like $FTEXP/iosdir.$year.$month

> $postsave
if [ $month -eq 12 -o $at_end -eq 1 ]; then
  if [[ $(uname -n) == belenos* || $(uname -n) == taranis* ]] ; then
    module load intel/2018.5.274 nco/4.6.2
  else
    module load nco
  fi
    #cd $ftexp/$iosdir.$year$month
    cd $ftios
    for patt in $(ls $patterns); do
	tocat=""
	#
	out=${patt/EXPID/$expid}
	out=${out/.nc/_$year.nc} 
	for file in $(ls ../iosdir.$year*/$patt); do tocat=$tocat" "$file; done
	if [ $(echo $tocat | wc -w) -gt 1 ] ; then ncrcat $tocat $out
	else mv $tocat $out ; fi					   
	#
	echo $(pwd)/$out >> $postsave
	[ $target_host ] && ftput -o mkdir -q -h $target_host $out $target_dir/$out
    done
    cd .. ; echo "$(ls -d $(pwd)/iosdir.$year*)" > $posterase
fi

