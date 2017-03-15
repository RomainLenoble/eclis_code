#!/bin/bash
set -ex
#---------------------------------
# General doc for a script for post-processing
# Xios incremental outputs in Eclis 
#---------------------------------
# Text below uses these argument names :
expid=$1
nextdate=$2  # ako next_date . e.g. 19790202 at run end if run finishes at 19790201
patterns=$3
ftios=$4
datef=$5
postsave=$6
on_error=$7
IOXINX=$8
target_host=$9
shift; target_dir=$9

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
#dirsave=$ftios/save.$nextdate # Eclis does use this dirname pattern in step1
#rm -fR $dirsave   # Do not erase, in case step3 is re-run
#mkdir -p $dirsave
#
regexp=${patterns:-".*_([0-9]{4,12})-([0-9]{4,12}).*"}
cd $ftios
files=$(ls)
for file in $files; do
    # extract begin and end date from filename
    begin=$(echo $file |  sed -r -e "s/$regexp/\1/") ; [ $begin = $file ] && continue
    end=$(echo $file |  sed -r -e "s/$regexp/\2/")   ; [ $end   = $file ] && continue
    [ ${#begin} -ne ${#end} ] && echo "Issue intepreting dates for $file by $0" && continue
    #
    # Compute a normalized end date (YYYYMMDD, regardless of month's actual days number)
    file_end=$end
    if [ ${#end} -eq 4 ] ; then file_end=$end"1231" ; fi
    if [ ${#end} -eq 6 ] ; then file_end=$end"31" ; fi
    if [ ${#end} -gt 8 ] ; then file_end=${end:0:8} ; fi
    #
    at_end=0;         [ $nextdate -gt $datef ]    && at_end=1
    file_complete=0 ; [ $file_end -lt $nextdate ] && file_complete=1
    if [ $file_complete -eq 1   -o   $at_end -eq 1   -o   $on_error -ne 0 ] ; then 
	#
	# File should be saved on Archive machine :
	# either file is complete, or simulation at end, or run error
	#
	out=$file
	#if [ $at_end -eq 1 -a $file_complete -eq 0 ] ; then
	if [ $file_complete -eq 0 ] ; then
	    #
	    # Change filename to match actual simu end date
	    # (be it due to exec error, or at normal simu end)
	    #
	    n=${#end}
	    if [ $on_error -eq 0 ] ; then
		end_simu=${datef:0:$n}
	    else
		datefc=$((nextdate - 1))
		end_simu=${datefc:0:$n}
	    fi
	    out=${out/$end/$end_simu}
	    #
	    # Store alias scheme in index
	    #
	    sed -i -e "/$out /d" -e "\$a $out $file " $IOXINX
	    #echo -e "IOXINX=$IOXINX\n---------------"
	    #cat $IOXINX
	fi
	[ $out !=  $file ] && mv -f $file $out
	echo $(pwd)/$out >> $postsave
	#
	[ $target_host ] && ftput -o mkdir -q -h $target_host $out $target_dir/$(basename $out)
    fi
done
exit 0
#
#echo $dirsave > $postsave

