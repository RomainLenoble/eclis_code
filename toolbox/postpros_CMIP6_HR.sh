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
    table_1=$2
    variable_2=$3
    table_2=$4
    variable_out=$5
    table_out=$6
    tmp_output_log=$7
    if ["$table_out" == ""]; then
	    table_out=${table_1}
    fi
    if ["$tmp_output_log" == ""]; then
	    tmp_output_log="fix_${variable_1}.out.$sji"
    fi
    echo -e "\n Fixing $variable_1\n" >> $output_log 2>&1
    input_files=$(echo $(ls $DATADIR/${variable_1}_${table_1}*CNRM-CM6-1-HR*.nc 2>/dev/null))
    echo $input_files >> $output_log 2>&1
    time $here/fix_weighted_variables.sh $variable_1 $table_1 $variable_2 $table_2 $variable_out $table_out $input_files >> $tmp_output_log 2>&1
}

output_log="$LISTINGS/fix_CMIP6_HR.out.$sji"
echo $output_log >> $output_log


# Fixes for CMIP6 Data Request variables
fix_weight_function "siage" "SImon" "sivolm" "HOMSImon" "siage" "" $output_log

fix_weight_function "sicompstren" "SImon" "siconcm" "HOMSImon" "sicompstren" "" $output_log

fix_weight_function "sidhci" "HOMOImon" "siconcim" "HOMSImon" "sidhci" "" $output_log

fix_weight_function "sifb" "SImon" "siconcm" "HOMSImon" "sifb" "" $output_log

fix_weight_function "siflcondbot" "SImon" "siconcim" "HOMSImon" "siflcondbot" "" $output_log

fix_weight_function "siflcondtop" "SImon" "siconcim" "HOMSImon" "siflcondtop" "" $output_log

fix_weight_function "sifllatstop" "SImon" "siconcim" "HOMSImon" "sifllatstop" "" $output_log

fix_weight_function "sifllwutop" "SImon" "siconcim" "HOMSImon" "sifllwutop" "" $output_log

fix_weight_function "siflsensupbot" "SImon" "siconcim" "HOMSImon" "siflsensupbot" "" $output_log

fix_weight_function "siflswdbot" "SImon" "siconcim" "HOMSImon" "siflswdbot" "" $output_log

fix_weight_function "siflswdtop" "SImon" "siconcim" "HOMSImon" "siflswdtop" "" $output_log

fix_weight_function "siflswutop" "SImon" "siconcim" "HOMSImon" "siflswutop" "" $output_log

fix_weight_function "sisali" "SImon" "sivolm" "HOMSImon" "sisali" "" $output_log

fix_weight_function "sisnthick" "SImon" "sisnconcm" "HOMSImon" "sisnthick" "" $output_log

fix_weight_function "sispeed" "SImon" "siconcm" "HOMSImon" "sispeed" "" $output_log

fix_weight_function "sitempbot" "SImon" "siconcm" "HOMSImon" "sitempbot" "" $output_log

fix_weight_function "sitempsnic" "SImon" "siconcim" "HOMSImon" "sitempsnic" "" $output_log

fix_weight_function "sitemptop" "SImon" "siconcm" "HOMSImon" "sitemptop" "" $output_log

fix_weight_function "sithick" "SImon" "siconcm" "HOMSImon" "sithick" "" $output_log

fix_weight_function "sithick" "SIday" "siconcm" "HOMSIday" "sithick" "" $output_log

# Fixes for Home Data Request variables
fix_weight_function "siflendbot" "HOMOImon" "siconcim" "HOMSImon" "siflendbot" "" $output_log

fix_weight_function "siflnsntop" "HOMOImon" "siconcim" "HOMSImon" "siflnsntop" "" $output_log

fix_weight_function "siflrentop" "HOMOImon" "siconcim" "HOMSImon" "siflrentop" "" $output_log

fix_weight_function "siflsaltbot" "HOMOImon" "siconcim" "HOMSImon" "siflsaltbot" "" $output_log

fix_weight_function "siflsentop" "HOMOImon" "siconcim" "HOMSImon" "siflsentop" "" $output_log

fix_weight_function "siflswntop" "HOMOImon" "siconcim" "HOMSImon" "siflswntop" "" $output_log
