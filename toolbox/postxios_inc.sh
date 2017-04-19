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
shift ; save_timestep=$9

# This script lists (in file $POSTSAVE), possibly after a rename, Xios
# incremental files contained in dir FTIOS and which should be saved
# by a later script.

# They should be saved if:
#  - they are completed (their end date is before $NEXTDATE), or
#  - the simulation is finished ( NEXTDATE -gt DATEF )
#  - the simulation is in error (ON_ERROR==1)
#  - the current timestep is a 'save files timestep'
# ...
# They should be renamed according to $datef if completed or on error
# They are not renamed (except remotely) for a savefile timestep 

# They are not renamed nor saved if NEXTDATE is empty (case of manual
# re-launch); this will be done in next run job.

# Anyway, the renaming scheme is written in IOXINX
#
# Also : if on_error=1, rename ill-formed file, so that Xios starts a new file 


# First - a Python script for testing last time_counter of a file
cat > test.py <<-EOF
	import sys
	#from netCDF4 import Dataset as ncf  : sur bfx, rend une fillValue qui donne timeOK
	from Scientific.IO.NetCDF import NetCDFFile as ncf
	f=ncf(sys.argv[1])
	print sys.argv[1],
	if 'time_counter' in f.variables :
	    t=f.variables['time_counter']
	    if len(t) > 1 :
	      if t[-1] > 1.e+18 :
	          print 'timeNOK'
	          sys.exit(1)
	      else :
	          print 'timeOK'
	          sys.exit(0)
	    else :
	      print '0time'
	      sys.exit(0)
	else: 
	    print 'NOtime'
	    sys.exit(0)
	EOF
#module load python

normalize_date () {
    date=$1
    year=${date:0:4}
    month=${date:4:2}
    day=${date:6:2}
    [ $day==00 ] && day=31 && month=$((10#$month - 1))
    [ $month -eq 0 ] && month=12 && year=$(( 10#$year - 1))
    printf "%4d%02d%02d" $year $month $day
}

cd $ftios
#[ $on_error -ne 0 ] && $(cd $(basename $0); pwd)/fix_time.sh

[ "$nextdate" ] && datefc=$(normalize_date $((nextdate - 1)))
#regexp=${patterns:-"(.*)_([0-9]{4,12})-([0-9]{4,12})(.*)"}
regexp="(.*)_([0-9]{4,12})-([0-9]{4,12})(.*)"
files=$(ls)
at_end=0; [ $nextdate ] && [ $nextdate -gt $datef ] && at_end=1
echo > $postsave

#
for xios_filename in $files; do
    #
    # extract begin and end date from filename
    begin=$(echo $xios_filename |  sed -r -e "s/$regexp/\2/") ;
    [ $begin = $xios_filename ] && continue
    #
    end=$(echo $xios_filename |  sed -r -e "s/$regexp/\3/")   ;
    [ $end   = $xios_filename ] && continue
    #
    [ ${#begin} -ne ${#end} ] && echo "Issue intepreting dates for $xios_filename by $0" && continue
    #
    # Compute a normalized file end date (YYYYMMDD) regardless of date format in filename
    xios_end=$end
    if [ ${#end} -eq 4 ] ; then xios_end=$end"1231" ; fi
    if [ ${#end} -eq 6 ] ; then xios_end=$end"31" ; fi
    if [ ${#end} -gt 8 ] ; then xios_end=${end:0:8} ; fi
    #
    file_complete=0 ; [ $nextdate ] && [ $xios_end -lt $nextdate ] && file_complete=1
    #
    content_based_name=$xios_filename
    if [ $at_end -eq 1 -o $on_error -ne 0 -o $save_timestep -eq 1 ] ; then
	#
	# Compute content based name to match actual simu completed date
	#
	n=${#end}
	if [ $at_end -eq 1 ] ; then
	    end_simu=${datef:0:$n}
	else # on error or save timestep
	    if [ ! -z $nextdate ] ; then end_simu=${datefc:0:$n}
	    else end_simu=$end ; fi
	fi
	#content_based_name=${content_based_name/$end/$end_simu}
	# Rename with end_simu only if file is not yet complete
	[ $file_complete -eq 0 ] && \
	    content_based_name=$(echo $xios_filename | sed -r -e "s/$regexp/\1_\2-${end_simu}\4/")
    fi
    #
    # Just for a test :
    # file_complete=0
    #
    if [ $nextdate ] && [ $file_complete -eq 1  -o  $at_end -eq 1 \
		      -o  $on_error -ne 0  -o $save_timestep -eq 1 ] 
    then
	# Store alias scheme in index
	sed -i -e "/$content_based_name /d" \
	    -e "\$a $content_based_name $xios_filename " $IOXINX
	
	if [ $file_complete -eq 1  -o  $at_end -eq 1 \
		      -o  $on_error -ne 0 ] ; then
	    
	    # On error, add a unique suffix to ill-formed files
	    #[ $on_error -ne 0 ] && ! python ./test.py $f && \
		#content_based_name=${content_based_name/.nc/_$$.nc}

	    #
	    # File is complete - Rename file
	    [ $content_based_name !=  $xios_filename ] && \
		mv -f $xios_filename $content_based_name
	    # Register file for saving , with the same name (which implies 
	    # deleting it afterwards, except if on_error=1)
	    echo $(pwd)/$content_based_name $(pwd)/$content_based_name >> $postsave
	    #
	    # De-activated : use pcif.py later on
	    [ 0 -eq 1 ] && [ $target_host ] && [ $on_error -eq 0 ] && \
		ftput -o mkdir -q -h $target_host $content_based_name $target_dir/$(basename $content_based_name)
	else # only save_timestep==1 
	    # We want to save a copy of all files, for robustness
	    # but only when there was no error in compute phase
	    [ $on_error -eq 0 ] && \
		echo $(pwd)/$xios_filename $(pwd)/$content_based_name >> $postsave
	fi
    fi
done
exit 0

