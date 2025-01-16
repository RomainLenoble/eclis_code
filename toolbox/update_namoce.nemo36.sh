#!/bin/ksh
#
# Update OPA namelist according to YEAR and MONTH to run NDAY
#
namelist=$1
YEAR=$2
MONTH=$3
DAY=$4
NDAY=$5
OPA_RESTART=$6
namvars=$7
NPROC=${8:-1}
FREQOUT=${9:-"M"}
#
#
#  Fonction de lecture de la nameliste OPA/NEMO
#
  lecture () {
# =============
  namelist=$1
  field=$2
#  ficmd=$3
  grep $field $namelist | sed -e 's/ //g' | grep "^$field=" | sed -e 's/,/ /' -e 's/\.//' | awk 'BEGIN {FS="!"} { printf("%s\n",$1)}'  ; }
#
#
# Fonction de changement d'une variable dans la nameliste
#
  change_string () {
# =============
FILE_NAME=$1
VAR_A_MODIFIER=$2
NEW_VALUE=$3
#
sed "s/^\( *   * *${VAR_A_MODIFIER} *=\)\(.*\)$/\1 ${NEW_VALUE}/" ${FILE_NAME} > cc1
mv cc1 ${FILE_NAME}
}
#
# .. Number of time steps in one day for OPA : TSPDAYO
lecture $namelist "rn_rdt" > ccO1
. ./ccO1
TSPDAYO=$(( 86400 / $rn_rdt ))
#
# .. Number of time steps for next OPA relance
NTSO=$(( $NDAY * $TSPDAYO ))
#
lecture $namelist "nn_itend" > ccO1
. ./ccO1
#
#
# Update the namelist
change_string $namelist nn_date0 ${YEAR}${MONTH}${DAY}
change_string $namelist nn_it000 1
change_string $namelist nn_itend $NTSO
change_string $namelist nf_ptr_wri $NTSO
change_string $namelist nn_stock $NTSO
change_string $namelist ln_rstart $OPA_RESTART
# for NEMO 3.6
#change_string $namelist cn_exp    \"NN1\"
change_string $namelist nn_msh    0
change_string $namelist nn_rstctl 0
#change_string $namelist nn_leapy  0 
change_string $namelist jpnij     $NPROC

if [ $FREQOUT = "M" ] ; then 
  change_string $namelist nn_write $NTSO
else 
  change_string $namelist nn_write $TSPDAYO
fi

echo NSTEP_OCE=$NTSO > $namvars
echo NSTEP_ICE=$NTSO >> $namvars
#echo NSTEP_MBG=$NTSO >> $namvars
chmod +x $namvars
