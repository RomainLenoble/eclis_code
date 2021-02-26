#!/usr/bin/env bash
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

# Also :
#  - some check on model-level data with time index of size zero and with 'ps'
#  - the list of files which are complete is also written in file
#      $FTIOS/complete_files, for use by further processing, as e.g.
#      saving a copy of all complete files in a single, permanent, directory


MONTH_LENGTH () {
# ========
  local year=$1
  local month=$2
  local leap=${3:-1}
  declare month_ann=(31 28 31 30 31 30 31 31 30 31 30 31)
  declare month_bis=(31 29 31 30 31 30 31 31 30 31 30 31)
  local reste=$(( 10#$year % 4 ))
  local reste100=$(( 10#$year % 100 ))
  local reste400=$(( 10#$year % 400 ))
  if [ $reste -eq 0 ] ; then
     if [ $reste100 -ne 0 ] ; then biss=1
     else
        if [ $reste400 -ne 0 ] ; then biss=0
        else biss=1 ; fi
     fi
  else biss=0 ; fi
  if [ $biss -eq 0 -o $leap -eq 0 ] ; then
     nday=${month_ann[$((10#$month-1))]}
  else 
     nday=${month_bis[$((10#$month-1))]}
  fi 
  echo $nday ;
} 

normalize_date () {
    local date=$1
    local year=${date:0:4}
    local month=${date:4:2}
    local day=${date:6:2}
    [ $day == 00 ] && month=$((10#$month - 1))
    [ $month -eq 0 ] && month=12 && year=$(( 10#$year - 1))
    [ $day == 00 ] && day=$(MONTH_LENGTH $year $month)
    printf "%4d%02d%02d" $year $((10#$month)) $((10#$day))
}
#
file_OK () {
    #
    # Identify if a file has variable "ps" but is not named (in CMIP6
    # conventions) with ps AND has a zero-sized time axis.
    #
    file=$1
    [ $file == dummy.nc ] && return 0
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
    set +e
    module purge
    set -e
    if [[ $(uname -n) == *beaufix* || $(uname -n) == *prolix* ]] ; then
        module load intel/16.1.150 intelmpi/5.1.2.150
        if [[ $(uname -n) == *login* ]]; then  
	    module load netcdf-c/4.4.0_par_giec hdf5/1.8.16_par_thrsaf szip/2.1  zlib/1.2.8
        else # assume it is beaufixtransfer or prolixtransfert
	    module load netcdf-c/4.4.0_transf hdf5/1.8.16_transf szip/2.1_transf  zlib/1.2.8_transf
        fi
    else
        if [[ $(uname -n) == *belenos* || $(uname -n) == *taranis* ]] ; then
            module load intel/2018.5.274 intelmpi/2018.5.274 python/2.7.17 netcdf-c/4.7.1_V2 phdf5/1.8.18 szip/2.1.1  zlib/1.2.11
        fi
    fi
    tmp=$(basename $0).tmp.file_OK
}

#
regexpall="(.*)_([0-9]{4,14})([-_])([0-9]{4,14})(.*)"
regexpday="(.*)_([0-9]{4,14})([-_])([0-9]{6})([0-9]{2})(.*)"
#echo $regexp
#
mkdir -p $ftios ; rm -f $ftios/*
cd $ioxdir ; files=$(ls) ; files_to_copy=""
> $ftios/complete_files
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
    if [ $n -eq 4 ]  ; then xios_end=$end"1231" ; fi
    if [ $n -eq 6 ]  ; then xios_end=$end"31"   ; fi
    if [ $n -eq 8 ]  ; then xios_end=$end       ; fi
    if [ $n -eq 10 ] ; then echo "unknwon case" ; exit 1       ; fi
    if [ $n -eq 12 ] ; then xios_end=$end ; next=$nextdate"0000"  ; file_endday=$(echo $xios_filename |  sed -r -e "s/${regexpday}/\5/") ; fi
    if [ $n -eq 14 ] ; then xios_end=$end ; next=$nextdate"000000" ; file_endday=$(echo $xios_filename |  sed -r -e "s/${regexpday}/\5/") ; fi
    #
    if [ $xios_end -lt $next ] || [ $xios_end -eq $next -a $at_end -eq 1 ]; then
    # For handling rerun case, change 2nd comparison : NO, that doesn't work for normal cases
    #if [ $xios_end -lt $next ] || [ $xios_end -ge $next -a $at_end -eq 1 ]; then
	# For files which are definitely completed
	content_based_name=$xios_filename
	mv $xios_filename $ftios
	# Store alias scheme in index
	sed -i -e "\$a $xios_filename $xios_filename " $ioxinx
	# Record the name of the complete file
	echo $xios_filename >> $ftios/complete_files
    else
	# For files which are not complete, or which Xios may ~unduly 
	# re-generate (as empty) if it doesn't find it in dir
	if [ $forced -eq 1 -o $xios_end -eq $next ] ; then
	    # If it's time to backup (or if experiment is finished)
	    # or (file is 'just' finished and its period includes 1st day 00h of nextdate)
	    # set relevant end date in the backup/remote filename and copy
	    if [ $n -le 8 ] ; then
		# Must use previous day
		datefc=$(normalize_date $((nextdate - 1)))
                datefc=${datefc:0:$n}
	        content_based_name=$(echo $xios_filename | sed -r -e "s/(.*)_([0-9]{4,14})([-_])([0-9]{$n})(.*)/\1_\2\3${datefc}\5/")
		nd=$n
	    else
                if [ ${file_endday} -gt 1 ] ; then
		  datefc=$(normalize_date $((nextdate - 1)))
                else 
		# Must use current day, at 0h
		  datefc=$nextdate
                fi
	        content_based_name=$(echo $xios_filename | sed -r -e "s/(.*)_([0-9]{4,14})([-_])([0-9]{8})(.*)/\1_\2\3${datefc}\5/")
		nd=8
	    fi
	    content_begin=$(echo $content_based_name | sed -r -e "s/(.*)_([0-9]{4,14})([-_])([0-9]{4,14})\.nc/\2/")
	    if [ ${content_begin:0:$nd} -gt ${datefc:0:$nd} ];  then
		echo "File $xios_filename has not yet to be copied or moved "
	    else
		files_to_copy+=" $xios_filename $ftios/$content_based_name"
		# Store alias scheme in index
		sed -i -e "\$a $content_based_name $xios_filename " $ioxinx
	    fi
	fi
    fi
done

set +e
fixed_files=$(ls *_Ofx_*nc *_fx_*nc *_Efx_*nc *_AERfx_*nc *_IfxAnt_*nc *_IfxGre_*nc 2>/dev/null)
set -e
if [ $forced -eq 1 -o $at_end -eq 1 ] ; then 
    for fixed in $fixed_files; do
	files_to_copy+=" $fixed $ftios"
	# Store alias scheme in index
	sed -i -e "/$fixed /d" -e "\$a $fixed $fixed" $ioxinx
    done
fi

# Use xargs to make copies in parallel
# Don't use more than 20 threads because performance has a ceiling around this value
[ "$files_to_copy" ] && ( echo $files_to_copy | xargs -n2 -P20  cp -f )

exit 0

