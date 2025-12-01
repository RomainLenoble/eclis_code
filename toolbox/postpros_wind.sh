#!/bin/bash
# The set of post-processing that were used for most CMIP6 HR simulation with CNRM-CM
set -x

here=${scripts_dir:-$(cd $(dirname $0) ; pwd)}

module purge >/dev/null 2>&1
module load intel netcdf/4.4.0 nco/4.5.5 >/dev/null 2>&1

# Define utility function
fix_weight_function()
{
    set -ex
    variable_1=$1
    variable_2=$2
    tmp_output_log=$3
    if ["$tmp_output_log" == ""]; then
	    tmp_output_log="fix_${variable_1}.out.$sji"
    fi
    echo -e "\n Fixing variable wind\n" >> $output_log 2>&1
    input_files=$(echo $(ls $DATADIR/${variable_1}_*.nc 2>/dev/null))
    echo $input_files >> $output_log 2>&1
    time $here/fix_wind_variables.sh "$variable_1" "$variable_2" "$DATADIR/coefuv.nc" $input_files >> $tmp_output_log 2>&1
}

output_log="$LISTINGS/fix_wind.out.$sji"
echo $output_log >> $output_log


# Fixes for CMIP6 Data Request variables
fix_weight_function "ua" "va" $output_log

fix_weight_function "uas" "vas" $output_log

fix_weight_function "sfcWind" "" $output_log