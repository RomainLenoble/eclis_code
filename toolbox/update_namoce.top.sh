#!/bin/ksh
#
# Update TOP namelist according to YEAR and MONTH to run NDAY
#
namelist=$1
TOP_RESTART=$2
#
#
#  Fonction de lecture de la nameliste TOP/NEMO
#
  lecture () {
# =============
  namelist=$1
  field=$2
  ficmd=$3
  grep $field $namelist | sed -e 's/ //g' | grep "^$field=" | sed -e 's/,/ /' -e 's/\.//' | awk 'BEGIN {FS="!"} { printf("%s\n",$1)}' > $ficmd ; }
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
# Update the namelist
change_string $namelist ln_rsttr $TOP_RESTART

