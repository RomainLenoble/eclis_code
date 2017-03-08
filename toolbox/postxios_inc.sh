#!/bin/bash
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
#     complementing it with any iosdir.$year$month value
#     it wishes (as e.g. only the current $year$month, or more ) 
#   - identify the relevant files there (those matching argument $patterns)
#   - process it as he wants
#   - echo on file '$postsave' a list of files to save on archive machine 
#     (as paths relatives to $ftexp)
#   - echo on file '$posterase' a list of directories (full paths) that can 
#     be erased after archiving (for house keeping)
#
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

# This very script applies to the case where XIOS works in append mode on 
# some output files in a dedicated IOSINCDIR directory (it appends data 
# throughout successive model runs and successive jobs)
# Files are named with a start and an end date, and PATTERNS allow to extract it.
# One wish to save only those
# files which end date is before $year$month (or all files at simulation end)
# We move it in a dedicated dir, named $year$month

# Also, filenames may include a non-instantiated string 'EXPID'(that will be instantiated)

> $postsave
cd $ftios
dirsave=$ftios/$year$month ; rm -fR $dirsave ; mkdir -p $dirsave
for patt in $(ls); do
    # extract end_date from filename
    regexp="$patterns"
    begin=$(echo $patt |  sed -r -e "s/"$regexp"/\1/")
    end=$(echo $patt |  sed -r -e "s/"$regexp"/\2/")
    [ $end = $patt ] && continue
    [ ${#begin} -ne ${#end} ] && echo "Issue intepreting dates for $patt by $0" && exit
    if [ ${#end} -eq 4 ] ; then end=$end"12" ; fi
    if [ ${#end} -gt 6 ] ; then end=${end:0:6} ; fi
    if [ $end -lt $year$month -o $at_end -eq 1 ] ; then 
	#
	out=$dirsave/${patt/EXPID/$expid}
	mv $patt $out
	#cp $patt $out
	#
	# Tell that file should be saved
	echo $out >> $postsave
	[ $target_host ] && ftput -o mkdir -q -h $target_host $out $target_dir/$(basename $out)
    fi
done
echo $dirsave > $posterase

