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
target_host=$8
target_dir=$9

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
for patt in $files; do
    # extract begin and end date from filename
    begin=$(echo $patt |  sed -r -e "s/$regexp/\1/")
    [ $begin = $patt ] && continue
    end=$(echo $patt |  sed -r -e "s/$regexp/\2/")
    [ $end = $patt ] && continue
    [ ${#begin} -ne ${#end} ] && \
	echo "Issue intepreting dates for $patt by $0" && continue
    #
    # For all files, check if there is another file with same name
    # but end date, which content should be splitted/merged
    # (this can append if a file brought to Xios for being further fed
    # does not match Xios naming scheme, due to an earlier renaming)
    other=""
    repreg="(.*)_([0-9]{4,12})-([0-9]{4,12})(.*)"
    for f in $files ; do
	changed=$(echo $f |  sed -r -e "s/$repreg/\1_\2-$end\4/")
	[ $f != $out -a $changed = $out ] && other=$f && break
    done
    [ $other ] && echo "Incremental files conflict: $f and $other - did you try to carry on beyond initial DATF ??" && exit 1
    #
    file_end=$end
    if [ ${#end} -eq 4 ] ; then file_end=$end"1231" ; fi
    if [ ${#end} -eq 6 ] ; then file_end=$end"31" ; fi
    if [ ${#end} -gt 8 ] ; then file_end=${end:0:8} ; fi
    #
    if [ $file_end -lt $nextdate -o $nextdate -gt $datef -o $on_error -ne 0 ] ; then 
	#
	#out=$dirsave/${patt/EXPID/$expid}
	out=${patt/EXPID/$expid}
	#
	#	   
	if [ $nextdate -gt $datef -a $file_end -ge $nextdate ] ; then
	    # Change filename period end to match simu end date
	    n=${#end}
	    end_simu=${datef:0:$n}
	    out=${out/$end/$end_simu}
	fi
	[ $out !=  $patt ] && mv -f $patt $out
	echo $(pwd)/$out >> $postsave
	#
	[ $target_host ] && ftput -o mkdir -q -h $target_host $out $target_dir/$(basename $out)
    fi
done
exit 0
#
#echo $dirsave > $postsave

