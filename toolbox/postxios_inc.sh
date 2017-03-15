#!/bin/bash
set -ex
# Text below uses these argument names :
nextdate=$1  # As EClis NEXTDATE - e.g. 19790202 at run end if run finishes at 19790201
patterns=$2
ftios=$3
datef=$4
postsave=$5
on_error=$6
IOXINX=$7
target_host=$8
target_dir=$9

# This script list (in file $POSTSAVE), possibly after a rename, Xios
# incremental files contained in dir FTIOS and which should be saved
# by a later script.

# They should be saved if:
#  - they are completed (their end date is before $NEXTDATE), or
#  - the simulation is finished ( NEXTDATE -gt DATEF )
#  - the simulation is in error (ON_ERROR==1)
# ...
# They should be renamed if not completed.
# Anyway, the renaming scheme is written in IOXINX
#
regexp=${patterns:-".*_([0-9]{4,12})-([0-9]{4,12}).*"}
cd $ftios
files=$(ls)
at_end=0; [ $nextdate -gt $datef ]    && at_end=1
echo > $postsave

#
for xios_filename in $files; do
    #
    # extract begin and end date from filename
    begin=$(echo $xios_filename |  sed -r -e "s/$regexp/\1/") ;
    [ $begin = $xios_filename ] && continue
    #
    end=$(echo $xios_filename |  sed -r -e "s/$regexp/\2/")   ;
    [ $end   = $xios_filename ] && continue
    #
    [ ${#begin} -ne ${#end} ] && echo "Issue intepreting dates for $xios_filename by $0" && continue
    #
    # Compute a normalized end date (YYYYMMDD, regardless of date format in filename
    xios_end=$end
    if [ ${#end} -eq 4 ] ; then xios_end=$end"1231" ; fi
    if [ ${#end} -eq 6 ] ; then xios_end=$end"31" ; fi
    if [ ${#end} -gt 8 ] ; then xios_end=${end:0:8} ; fi
    file_complete=0 ; [ $xios_end -lt $nextdate ] && file_complete=1
    #
    if [ $file_complete -eq 1   -o   $at_end -eq 1   -o   $on_error -ne 0 ] ; then 
	#
	# File should be saved on Archive machine :
	# either file is complete, or simulation at end, or run error
	#
	content_based_name=$xios_filename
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
	    content_based_name=${content_based_name/$end/$end_simu}
	fi
	#
	# Store alias scheme in index
	#
	sed -i -e "/$content_based_name /d" -e "\$a $content_based_name $xios_filename " $IOXINX
	#echo -e "IOXINX=$IOXINX\n---------------"
	#cat $IOXINX
	[ $content_based_name !=  $xios_filename ] && mv -f $xios_filename $content_based_name
	echo $(pwd)/$content_based_name >> $postsave
	#
	[ $target_host ] && ftput -o mkdir -q -h $target_host $content_based_name $target_dir/$(basename $content_based_name)
    fi
done
exit 0
#
#echo $dirsave > $postsave

