#!/bin/bash
set -ex
# Comments below use these argument names :
nextdate=$1  # Same as Eclis NEXTDATE - i.e. last simulated date plus one day - e.g. 19790201 at run end if run includes 19790131
ioxdir=$2
ioxinx=$3
ftios=${4:-bidon}
forced=${5:-0}
at_end=${6:-0}
ldr=${7:-0}
rundir=${8}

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

# Also : some check on model-level data with time index of size zero and with 'ps'

#[[ "$*" == *setx* ]] && set  -x

file_OK () {
    #
    # Identify if a file has variable "ps" but is not named (in CMIP6
    # conventions) with ps AND has a zero-sized time axis.
    #
    file=$1
    variable=$(echo $file | awk -F _ '{print $1}')
    if [ $variable == "ps" ] ; then
	rep=0
    else
	ncdump -h $file > $tmp
	time_length=$(grep "time =" $tmp | sed -r -e 's/.*\(([0-9]*).*/\1/')
	if [ $time_length -ne 0 ] ; then rep=0
	elif grep -q "float ps"  $tmp ; then
	    rep=1
	    echo "file $file is not OK "
	else rep=0
	fi
	rm $tmp
    fi
    return $rep
}

init_file_OK () {
    #
    # ncdump needs machine-dependant libraries
    module purge
    module load intel/16.1.150 intelmpi/5.1.2.150
    if [[ $(uname -n) == *login* ]]; then  
	module load netcdf-c/4.4.0_par_giec hdf5/1.8.16_par_thrsaf szip/2.1  zlib/1.2.8
    else # assume it is beaufixtransfer or prolixtransfert
	module load netcdf-c/4.4.0_transf hdf5/1.8.16_transf szip/2.1_transf  zlib/1.2.8_transf
    fi
    tmp=$(basename $0).tmp.file_OK
}
#
normalize_date () {
    # allow to convert e.g. 19890200 in 19890131
    date=$1
    year=${date:0:4}
    month=${date:4:2}
    day=${date:6:2}
    rest=${date:8}
    [ $day == 00 ] && day=31 && month=$((10#$month - 1))
    [ $month -eq 0 ] && month=12 && year=$(( 10#$year - 1))
    printf "%4d%02d%02d%s" $year $((10#$month)) $((10#$day)) $rest
}
#
change_end_date() {
    # substract 1 day to endate (if asked to) and use it to replace
    # end date in filename (for only nd characters)
    local filen=$1
    local nd=$2
    local endate=$3  
    local dshift=$4
    #
    local send=$endate
    local hhmmss
    [ $nd -gt 8 ] && hhmmss=$(echo $filen | sed -r -e "s/$regexphhmmss/\5/")
    [ $dshift -ne 0 ] && send=$(normalize_date $((endate - 1 )))
    send=$send$hhmmss 
    send=${send:0:$nd}
    echo $(echo $filen | sed -r -e "s/(.*)_([0-9]{4,14})([-_])([0-9]{$nd})(.*)/\1_\2\3${send}\5/")
}

#
regexpall="(.*)_([0-9]{4,14})([-_])([0-9]{4,14})(.*)"
regexphhmmss="(.*)_([0-9]{4,14})([-_])([0-9]{8})([0-9]*)(.*)"
regexpday="(.*)_([0-9]{4,14})([-_])([0-9]{6})([0-9]{2})(.*)"
regexpmonth="(.*)_([0-9]{4,14})([-_])([0-9]{4})([0-9]{2})(.*)"
#
mkdir -p $ftios ; rm -f $ftios/*
cd $ioxdir ; files=$(ls) ; files_to_copy=""
init_file_OK
for xios_filename in $files; do
    #
    # In DR mode, delete ill-formed files and carry on
    #
    # These are files for variables on model levels with ps 
    # but no actual 3D data; due to weakness in dr2xml settings
    #
    if  [ $ldr -eq 1 ] && ! file_OK $xios_filename ; then
	rm $xios_filename
	continue
    fi
    #
    # extract begin and end date from filename
    #
    begin=$(echo $xios_filename |  sed -r -e "s/${regexpall}/\2/") ;
    [ $begin = $xios_filename ] && continue
    #
    end=$(echo $xios_filename |  sed -r -e "s/${regexpall}/\4/")   ;
    [ $end   = $xios_filename ] && continue
    #
    [ ${#begin} -ne ${#end} ] && echo "Issue intepreting dates for $xios_filename by $0" && continue
    #
    # Compute a normalized file end date (YYYYMMDD) regardless of date format in filename
    xios_end=$end
    next=$nextdate
    n=${#end} 
    if [ $n -eq 4 ]  ; then xios_end=$end"1231" 
    elif [ $n -eq 6 ]  ; then
	xios_end=$end"31" 
	# Must consider that some files contain instant fields
	#   if ncdump -h $xios_filename | grep -q 'online_operation = "instant"'
	# Faster : soilpool fields are the only ones in that case, yet. 
	[[ $xios_filename = *SoilPools* ]] && xios_end=$end"00" ;
    elif [ $n -eq 8 ]  ; then xios_end=$end 
    elif [ $n -eq 10 ] ; then echo "unknown case" ; exit 1       
    elif [ $n -eq 12 ] ; then xios_end=$end ; next=$nextdate"0000"  
    elif [ $n -eq 14 ] ; then xios_end=$end ; next=$nextdate"000000" ; fi
    #
    if [  ${xios_end:0:8} -lt $next -a $xios_end != $end"00" ] || \
	   [ ${xios_end:0:8} -eq $next -a $at_end -eq 1 ]; then
	# For files which are definitely completed
	echo "file $xios_filename is complete and moved"
	mv $xios_filename $ftios
	# Store alias scheme in index
	content_based_name=$xios_filename
	sed -i -e "/$content_based_name /d" \
	    -e "\$a $xios_filename $xios_filename " $ioxinx
    else
	# For files which are not complete, or which Xios may ~unduly 
	# re-generate (as empty) if it doesn't find it in dir
	if [ $forced -eq 1 ] ; then
	    #
	    # If it's time to backup (or if experiment is finished)
	    # set relevant end date in the backup/remote filename and copy
	    #
	    tshift=1 # default case is to shift backward one day (average fields)
	    if   [ $n -eq 6 ] && [[ $xios_end = *00  ]] ; then tshift=0
	    elif [ $n -ge 8 ] ; then
		file_endday=$(echo $xios_filename |  sed -r -e "s/${regexpday}/\5/") 
		[ $file_endday   = "01" ] && tshift=0
	    fi
	    content_based_name=$(change_end_date $xios_filename $n $nextdate $tshift)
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
if [ $forced -eq 1 -o $at_end -eq 1 ] ; then 
    for fixed in $fixed_files; do
	#cp $fixed $ftios
	#
	files_to_copy+=" $fixed $ftios"
	# Store alias scheme in index
	sed -i -e "/$fixed /d" -e "\$a $fixed $fixed" $ioxinx
    done
fi

# Use xargs to make copies in parallel
# Don't use more than 20 threads because performance has a ceiling around this value
[ "$files_to_copy" ] && ( echo $files_to_copy | xargs -n2 -P20  cp -f )

exit 0

