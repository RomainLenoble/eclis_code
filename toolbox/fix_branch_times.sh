#!/usr/bin/env bash

# Change the value of branch_time_in_child and branch_time_in_parent for all NetCDF datafiles in a directory (arg #1)
# Both metadata are set to the same value (match the assumption that ref_year is 1850 for all experiments);
# the value can be provided as arg #2, but relevant value is known for selected experiments 

dir=$1
newbtime=$2

# Compute 
files=$(cd $dir; ls *.nc)
firstfile=$(echo $files | cut -d " " -f 1)
set -ex
exp=$(echo $firstfile | cut -d "_" -f 3-4 )

# Check that this case actually has a branch time
btime=$(ncdump -h $dir/$firstfile | grep branch_time_in_child | cut -d " " -f 3)
[ -z $btime ] && echo "There is no branch time to change (as shown by $firstfile)" && exit 0

# Compute relevant values to set
[[ $exp =~ CNRM-ESM2-1_ssp.* ]]         && newbtime="60265." # 1850->2016 : 165 years, Gregorian
[[ $exp =~ CNRM-ESM2-1_hist.*-1950HC.* ]] && newbtime="36524." # 1850->1950 : 100 years, Gregorian
[ -z $newbtime ] && echo "Don't know branch_time value to use" && exit 1


echo $files | xargs -n1 -P$maxproc bash -c " for f ; do ncatted -O -h -a branch_time_in_child,global,m,d,${newbtime} -a branch_time_in_parent,global,m,d,${newbtime} -a tracking_id,global,m,c,\"hdl:21.14100/\$(uuidgen)\" $dir/\$f ; done ; " bash

# Fix all files : 4 minutes on one proc for 500 files
