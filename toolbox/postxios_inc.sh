#!/bin/bash
set -ex
# Comments below use these argument names :
nextdate=$1  # Same as Eclis NEXTDATE - i.e. last simulated date plus one day - e.g. 19790201 at run end if run includes 19790131
ioxdir=$2
ioxinx=$3
ftios=${4:-bidon}
forced=${5:-0}

# This script makes a copy (or moves) incremental files contained
# in dir IOXDIR, to dir FTIOS, for a transfer to  be done by a later script.

# Let us say that a file is 'complete' if the end date component of its name
# is before NEXTDATE.
# Files which are complete are moved whatever the value of FORCED
# If FORCED=1 :
#   - files which are not complete are copied
#   - files which name include "fx_" are also copied

# For files which are not complete, this script tells how
# the filename should be changed at remote location to represent the
# actual content (based on NEXTDATE)
# The local->remote renaming scheme is written in IOXINX

normalize_date () {
    date=$1
    year=${date:0:4}
    month=${date:4:2}
    day=${date:6:2}
    [ $day == 00 ] && day=31 && month=$((10#$month - 1))
    [ $month -eq 0 ] && month=12 && year=$(( 10#$year - 1))
    printf "%4d%02d%02d000000" $year $((10#$month)) $((10#$day))
}
#
regexp="(.*)_([0-9]{4,14})([-_])([0-9]{4,14})(.*)"
#echo $regexp
#
mkdir -p $ftios ; rm -f $ftios/*
cd $ioxdir ; files=$(ls) ; files_to_copy=""
for xios_filename in $files; do
    #
    # extract begin and end date from filename
    begin=$(echo $xios_filename |  sed -r -e "s/$regexp/\2/") ;
    [ $begin = $xios_filename ] && continue
    #
    end=$(echo $xios_filename |  sed -r -e "s/$regexp/\4/")   ;
    [ $end   = $xios_filename ] && continue
    #
    [ ${#begin} -ne ${#end} ] && echo "Issue intepreting dates for $xios_filename by $0" && continue
    #
    # Compute a normalized file end date (YYYYMMDD) regardless of date format in filename
    xios_end=$end
    next=$nextdate
    n=${#end} 
    if [ $n -eq 4 ]  ; then xios_end=$end"1231" ; fi
    if [ $n -eq 6 ]  ; then xios_end=$end"31"   ; fi
    if [ $n -eq 8 ]  ; then xios_end=$end       ; fi
    if [ $n -eq 10 ] ; then echo "unknwon case" ; exit 1       ; fi
    if [ $n -eq 12 ] ; then xios_end=$end ; next=$nextdate"0000" ; fi
    if [ $n -eq 14 ] ; then xios_end=$end ; next=$nextdate"000000" ; fi
    #
    if [ $xios_end -lt $next ] ; then
	# For files which are definitely completed
	content_based_name=$xios_filename
	mv $xios_filename $ftios
	# Store alias scheme in index
	sed -i -e "/$content_based_name /d" \
	    -e "\$a $xios_filename $xios_filename " $ioxinx
    else
	# For files which are not complete, or which Xios may ~unduly 
	# re-generate (as empty) if it doesn't find it in dir
	if [ $forced -eq 1 ] ; then
	    # If it's time to backup (or if experiment is finished)
	    
	    # set relevant end date in the backup/remote filename and copy
	    if [ $n -le 8 ] ; then
		# Must use previous day
		datefc=$(normalize_date $((nextdate - 1)))
	    else
		# Must use current day, at 0h
		datefc=$nextdate"000000"
	    fi
	    dafc=${datefc:0:$n}
	    content_based_name=$(echo $xios_filename | sed -r -e "s/$regexp/\1_\2\3${dafc}\5/")
	    #cp $xios_filename $ftios/$content_based_name
	    files_to_copy+=" $xios_filename $ftios/$content_based_name"
	    # Store alias scheme in index
	    sed -i -e "/$content_based_name /d" \
		-e "\$a $content_based_name $xios_filename " $ioxinx
	fi
    fi
done

set +e
fixed_files=$(ls *_Ofx_*nc *_fx_*nc *_Efx_*nc *_AERfx_*nc *_IfxAnt_*nc *_IfxGre_*nc 2>/dev/null)
set -e
if [ $forced -eq 1 ] ; then 
    for fixed in $fixed_files; do
	#cp $fixed $ftios
	files_to_copy+=" $fixed $ftios"
	# Store alias scheme in index
	sed -i -e "/$fixed /d" -e "\$a $fixed $fixed" $ioxinx
    done
fi

# Use xargs to make copies in parallel
# Don't use more than 20 threads because performance has a ceiling around this value
[ "$files_to_copy" ] && ( echo $files_to_copy | xargs -n2 -P20  cp )

exit 0

