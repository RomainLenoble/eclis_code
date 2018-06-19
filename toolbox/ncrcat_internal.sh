#!/bin/bash
# See ncrcat_wrapper.sh in same dir for comments
#
# (Must have a separate script in order to use xargs there for easy parallel execution)

set -x
out=$1
regexp=$2
pattern=$3
# Assume that files present in consecutive dirs should be cat-ed together
dirs=$(ls -d *)
first="" ; tocat=""; nb=0
for d in $dirs padding_dirname ; do
    files=$(ls $d/${pattern}*.nc 2>/dev/null)
    if [ "$files" ] ; then
        # no break in pattern existing along consecutive dirs
	if [ -z "$first" ] ; then
	    first=$(echo $files | awk '{print $1}')
	    begin=$(echo $first | sed -r "s%$regexp%\2%")
	fi
	last=$(echo $files | awk '{print $NF}')
	tocat+=" $files"
	nb=$((nb+1))
    else
        # We have a break. Use ncrcat on the past files sequence
        if [ $last ] ; then 
  	    if [ $nb -gt 1 ] ; then 
 	        end=$(echo $last | sed -r "s%$regexp%\4%")
	     	ncrcat -h -H -O $tocat $out/${pattern}_${begin}-${end}.nc
	    else cp $last $out; fi
	    first="" ; last=""; tocat=""; nb=0
        fi
    fi
done
