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
ftexp=$5
iosdir=$6
at_end=$7
postsave=$8
posterase=$9

# For use in Eclis, such a script must :
#   - identifiy the directories to process, on the basis of directory $ftexp
#     and subdir prefix $iosdir, complementing it with any $year$month value
#     it wishes (as e.g. only the current $YEAR$MONTH) 
#   - identify the relevant files there (those matching argument PATTERNS)
#   - process it as he wants
#   - echo on file '$postsave' a list of files to save on archive machine 
#     (as paths relatives to $ftexp)
#   - echo on file '$posterase' a list of directories (full paths) that can 
#     be erased after archiving (for house keeping)

# Notes 
#  - arg 'AT_END' tells if this is the last run for the experiment
#    (useful to archive e.g. an uncomplete year)
#  - at launch the CWD is Eclis's $ftexp

# Ths script is called by Eclis as :
# $POSTIOS $EXPID $YEAR $MONTH "$IOSOUTPATT" ${FTEXP} iosdir $AT_END $FTEXP/postout $FTEXP/postsave $FTEXP/posterase

# Specific doc for this script :
#---------------------------------
# This very script applies to a standard case : input filenames are
# monthly ones and one wish to save it individually
# Additionnaly, they do not include any date/year/month sequence, but
# may include a non-instantiated sequence 'expid',

cd $ftexp/iosdir.$year$month
> $postsave
for file in $(ls $patterns); do
    out=${file/EXPID/$expid}
    out=${out/.nc/_$year$month.nc}
    mv $file $out
    echo iosdir.$year$month/$out >> $postsave
done
echo "$ftexp/iosdir.$year$month" > $posterase

