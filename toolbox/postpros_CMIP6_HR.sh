#!/bin/bash
# The set of post-processing that were used for most CMIP6 HR simulation with CNRM-CM
set -x

here=${scripts_dir:-$(cd $(dirname $0) ; pwd)}

module purge >/dev/null 2>&1
module load intel netcdf/4.4.0 nco/4.5.5 >/dev/null 2>&1

# Remove a variable that is erroneously produced by CNRM-CM6
rm -f $DATADIR/nep_*_CNRM-CM6-1_*.nc 2>/dev/null

# Fixes for CMIP6 Data Request variables
echo -e "\nFixing siage\n"
time $here/fix_weighted_variables.sh "siage" "sivolm" "new_siage" "_SImon*.nc" $LISTINGS/fix_siage.out.$sji

echo -e "\nFixing sicompstren\n"
time $here/fix_weighted_variables.sh "sicompstren" "siconcm" "new_sicompstren" "_SImon*.nc" $LISTINGS/fix_sicompstren.out.$sji

echo -e "\nFixing sidhci\n"
time $here/fix_weighted_variables.sh "sidhci" "siconcim" "new_sidhci" "_SImon*.nc" $LISTINGS/fix_sidhci.out.$sji

echo -e "\nFixing sifb\n"
time $here/fix_weighted_variables.sh "sifb" "siconcm" "new_sifb" "_SImon*.nc" $LISTINGS/fix_sifb.out.$sji

echo -e "\nFixing siflcondbot\n"
time $here/fix_weighted_variables.sh "siflcondbot" "siconcim" "new_siflcondbot" "_SImon*.nc" $LISTINGS/fix_siflcondbot.out.$sji

echo -e "\nFixing siflcondtop\n"
time $here/fix_weighted_variables.sh "siflcondtop" "siconcim" "new_siflcondtop" "_SImon*.nc" $LISTINGS/fix_siflcondtop.out.$sji

echo -e "\nFixing siflatstop\n"
time $here/fix_weighted_variables.sh "siflatstop" "siconcim" "new_siflatstop" "_SImon*.nc" $LISTINGS/fix_siflatstop.out.$sji

echo -e "\nFixing sifllwutop\n"
time $here/fix_weighted_variables.sh "sifllwutop" "siconcim" "new_sifllwutop" "_SImon*.nc" $LISTINGS/fix_sifllwutop.out.$sji

echo -e "\nFixing siflsensupbot\n"
time $here/fix_weighted_variables.sh "siflsensupbot" "siconcim" "new_siflsensupbot" "_SImon*.nc" $LISTINGS/fix_siflsensupbot.out.$sji

echo -e "\nFixing siflswdbot\n"
time $here/fix_weighted_variables.sh "siflswdbot" "siconcim" "new_siflswdbot" "_SImon*.nc" $LISTINGS/fix_siflswdbot.out.$sji

echo -e "\nFixing siflswdtop\n"
time $here/fix_weighted_variables.sh "siflswdtop" "siconcim" "new_siflswdtop" "_SImon*.nc" $LISTINGS/fix_siflswdtop.out.$sji

echo -e "\nFixing siflswutop\n"
time $here/fix_weighted_variables.sh "siflswutop" "siconcim" "new_siflswutop" "_SImon*.nc" $LISTINGS/fix_siflswutop.out.$sji

echo -e "\nFixing sisali\n"
time $here/fix_weighted_variables.sh "sisali" "sivolm" "new_sisali" "_SImon*.nc" $LISTINGS/fix_sisali.out.$sji

echo -e "\nFixing sisnthick\n"
time $here/fix_weighted_variables.sh "sisnthick" "sisnconcm" "new_sisnthick" "_SImon*.nc" $LISTINGS/fix_sisnthick.out.$sji

echo -e "\nFixing sispeed\n"
time $here/fix_weighted_variables.sh "sispeed" "siconcm" "new_sispeed" "_SImon*.nc" $LISTINGS/fix_sispeed.out.$sji

echo -e "\nFixing sitempbot\n"
time $here/fix_weighted_variables.sh "sitempbot" "siconcm" "new_sitempbot" "_SImon*.nc" $LISTINGS/fix_sitempbot.out.$sji

echo -e "\nFixing sitempsnic\n"
time $here/fix_weighted_variables.sh "sitempsnic" "siconcim" "new_sitempsnic" "_SImon*.nc" $LISTINGS/fix_sitempsnic.out.$sji

echo -e "\nFixing sitemptop\n"
time $here/fix_weighted_variables.sh "sitemptop" "siconcm" "new_sitemptop" "_SImon*.nc" $LISTINGS/fix_sitemptop.out.$sji

echo -e "\nFixing sithick\n"
time $here/fix_weighted_variables.sh "sithick" "siconcm" "new_sithick" "_SImon*.nc" $LISTINGS/fix_sithick.out.$sji

echo -e "\nFixing sithick\n"
time $here/fix_weighted_variables.sh "sithick" "siconcm" "new_sithick" "_SIday*.nc" $LISTINGS/fix_sithick.out.$sji

# Fixes for Home Data Request variables
echo -e "\nFixing sifliendbot\n"
time $here/fix_weighted_variables.sh "siflendbot" "siconcim" "new_siflendbot" "_SImon*.nc" $LISTINGS/fix_siflendbot.out.$sji

echo -e "\nFixing siflnsntop\n"
time $here/fix_weighted_variables.sh "siflnsntop" "siconcim" "new_siflnsntop" "_SImon*.nc" $LISTINGS/fix_siflnsntop.out.$sji

echo -e "\nFixing siflrentop\n"
time $here/fix_weighted_variables.sh "siflrentop" "siconcim" "new_siflrentop" "_SImon*.nc" $LISTINGS/fix_siflrentop.out.$sji

echo -e "\nFixing siflsaltbot\n"
time $here/fix_weighted_variables.sh "siflsaltbot" "siconcim" "new_siflsaltbot" "_SImon*.nc" $LISTINGS/fix_siflsaltbot.out.$sji

echo -e "\nFixing siflsentop\n"
time $here/fix_weighted_variables.sh "siflsentop" "siconcim" "new_siflsentop" "_SImon*.nc" $LISTINGS/fix_siflsentop.out.$sji

echo -e "\nFixing siflswntop\n"
time $here/fix_weighted_variables.sh "siflswntop" "siconcim" "new_siflswntop" "_SImon*.nc" $LISTINGS/fix_siflswntop.out.$sji
