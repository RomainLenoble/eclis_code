#!/bin/bash
# The set of post-processing that were used for most CMIP6 HR simulation with CNRM-CM
set -x

here=${scripts_dir:-$(cd $(dirname $0) ; pwd)}

module purge >/dev/null 2>&1
module load intel netcdf/4.4.0 nco/4.5.5 >/dev/null 2>&1

# Define utility function
fix_weight_function()
{
    variable_1=$1
    variable_2=$2
    variable_out=$3
    pattern=$4
    tmp_output_log=$5
    if (tmp_output_log==""); then
	tmp_output_log="fix_${variable_1}.out.$sji"
    fi
    echo -e "\n Fixing $variable_1\n" > $output_log 2>&1
    input_files=$(echo $(ls "$DATADIR/${variable_1}$pattern" 2>/dev/null))
    time $here/fix_weighted_variables.sh $variable_1 $variable_2 $variable_out $input_files > $tmp_output_log 2>&1
}

output_log="$LISTINGS/fix_CMIP6_HR.out.$sji"


# Fixes for CMIP6 Data Request variables
fix_weight_function "siage" "sivolm" "new_siage" "_SImon*.nc" $output_log

fix_weight_function "sicompstren" "siconcm" "new_sicompstren" "_SImon*.nc" $output_log

fix_weight_function "sidhci" "siconcim" "new_sidhci" "_SImon*.nc" $output_log

fix_weight_function "sifb" "siconcm" "new_sifb" "_SImon*.nc" $output_log

fix_weight_function "siflcondbot" "siconcim" "new_siflcondbot" "_SImon*.nc" $output_log

fix_weight_function "siflcondtop" "siconcim" "new_siflcondtop" "_SImon*.nc" $output_log

fix_weight_function "siflatstop" "siconcim" "new_siflatstop" "_SImon*.nc" $output_log

fix_weight_function "sifllwutop" "siconcim" "new_sifllwutop" "_SImon*.nc" $output_log

fix_weight_function "siflsensupbot" "siconcim" "new_siflsensupbot" "_SImon*.nc" $output_log

fix_weight_function "siflswdbot" "siconcim" "new_siflswdbot" "_SImon*.nc" $output_log

fix_weight_function "siflswdtop" "siconcim" "new_siflswdtop" "_SImon*.nc" $output_log

fix_weight_function "siflswutop" "siconcim" "new_siflswutop" "_SImon*.nc" $output_log

fix_weight_function "sisali" "sivolm" "new_sisali" "_SImon*.nc" $output_log

fix_weight_function "sisnthick" "sisnconcm" "new_sisnthick" "_SImon*.nc" $output_log

fix_weight_function "sispeed" "siconcm" "new_sispeed" "_SImon*.nc" $output_log

fix_weight_function "sitempbot" "siconcm" "new_sitempbot" "_SImon*.nc" $output_log

fix_weight_function "sitempsnic" "siconcim" "new_sitempsnic" "_SImon*.nc" $output_log

fix_weight_function "sitemptop" "siconcm" "new_sitemptop" "_SImon*.nc" $output_log

fix_weight_function "sithick" "siconcm" "new_sithick" "_SImon*.nc" $output_log

fix_weight_function "sithick" "siconcm" "new_sithick" "_SIday*.nc" $output_log

# Fixes for Home Data Request variables
fix_weight_function "siflendbot" "siconcim" "new_siflendbot" "_SImon*.nc" $output_log

fix_weight_function "siflnsntop" "siconcim" "new_siflnsntop" "_SImon*.nc" $output_log

fix_weight_function "siflrentop" "siconcim" "new_siflrentop" "_SImon*.nc" $output_log

fix_weight_function "siflsaltbot" "siconcim" "new_siflsaltbot" "_SImon*.nc" $output_log

fix_weight_function "siflsentop" "siconcim" "new_siflsentop" "_SImon*.nc" $output_log

fix_weight_function "siflswntop" "siconcim" "new_siflswntop" "_SImon*.nc" $output_log
