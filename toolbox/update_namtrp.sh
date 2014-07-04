#!/bin/ksh
#
# Update Trip namelist according to YEAR and MONTH to run NDAY
#
Namelist=$1
YEAR=$2
MONTH=$3
DAY=$4
NDAY=$5
#
# Read time-step length
grep "rdt=" $Namelist | sed 's/,/ /' | sed 's/ //g' |sed 's/\.//' > ccT1 ; . ./ccT1
#
# Number of time step per day
TSPDAYR=$(( 86400 / $rdt ))
#
# Number of time step for the run
NSTOP=$((TSPDAYR * $NDAY ))

# Fonction de changement d'une variable dans la nameliste
#
  change_string () {
# =============
FILE_NAME=$1
VAR_A_MODIFIER=$2
NEW_VALUE=$3
#
sed "s/^\( *	* *${VAR_A_MODIFIER} *=\)\(.*\)$/\1 ${NEW_VALUE},/" ${FILE_NAME} > cc1
mv cc1 ${FILE_NAME}
}
#
# Update namelist
change_string $Namelist ntstp $NSTOP
change_string $Namelist ndate0 ${YEAR}${MONTH}${DAY}
