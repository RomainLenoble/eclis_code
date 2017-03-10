#!/bin/bash
set -ex
#---------------------------------
# General doc for a script for post-processing
# Xios incremental outputs in Eclis 
#---------------------------------
# Text below uses these argument names :
expid=$1
year=$2
month=$3
patterns=$4
ftios=$5
at_end=$6
datef=$7
postsave=$8
posterase=$9
shift ; on_error=$9
shift ; target_host=$9
shift ; target_dir=$9

# For use in Eclis, such a script must :
#   - work on files in dir $ftios
#   - identify data period from filenames (using $patterns)
#   - echo on file '$posterase' a list of directories (full paths) which
#     content must be saved and that can be erased after archiving 
#   - if simulation is at its end (AT_END=1), change period end in filenames
#     according to DATEF
#   - if at_error is not 0, select all files in ftios
#   - optionnally, if $target_host is non-empty, also ftput each saved file
#     to that machine on $target_dir

# Notes 
#  - at launch the CWD is Eclis's $ftexp

# Ths script is called by Eclis as :
# $POSTIOS $EXPID $YEAR $MONTH "$IOSOUTPATT" ${FTIOSOUT} iosdir $AT_END $DATEF $FTEXP/postout \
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
# We move it in a dedicated subdir, named save.$year$month

# Also, filenames may include a non-instantiated string 'EXPID'(that will be instantiated)

#
dirsave=$ftios/save.$year$month # Eclis does use this dirname pattern in step1
#rm -fR $dirsave   # Do not erase, in case step3 is re-run
mkdir -p $dirsave
#
regexp=${patterns:-".*_([0-9]{4,12})-([0-9]{4,12}).*"}
cd $ftios
for patt in $(ls); do
    # extract begin and end date from filename
    begin=$(echo $patt |  sed -r -e "s/$regexp/\1/")
    [ $begin = $patt ] && continue
    end=$(echo $patt |  sed -r -e "s/$regexp/\2/")
    [ $end = $patt ] && continue
    [ ${#begin} -ne ${#end} ] && \
	echo "Issue intepreting dates for $patt by $0" && continue
    #
    end_yyyymm=$end
    if [ ${#end} -eq 4 ] ; then end_yyyymm=$end"12" ; fi
    if [ ${#end} -gt 6 ] ; then end_yyyymm=${end:0:6} ; fi
    #
    if [ $end_yyyymm -lt $year$month -o $at_end -eq 1 -o $on_error -ne 0 ] ; then 
	#
	out=$dirsave/${patt/EXPID/$expid}
	if [ $at_end -eq 1 -a $end_yyyymm -gt $year$month ] ; then
	    # Change filename period end to match simu end date
	    n=${#end}
	    end_simu=${datef:0:$n}
	    out=${out/$end/$end_simu}
	fi
	mv -f $patt $out
	#
	[ $target_host ] && ftput -o mkdir -q -h $target_host $out $target_dir/$(basename $out)
    fi
done
#
echo $dirsave > $posterase

