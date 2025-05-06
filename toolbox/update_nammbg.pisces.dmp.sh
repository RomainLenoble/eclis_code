#!/bin/ksh
set -vx
#
# Update TOP namelist according to YEAR and MONTH to run NDAY
#
namelist=$1
namoce=$2
LK_DMP=$3
#
#
#  Fonction de lecture de la nameliste TOP/NEMO
#
  lecture () {
# =============
  namoce=$1
  field=$2
  grep $field $namoce | sed -e 's/ //g' | grep "^$field=" | sed -e 's/,/ /' -e 's/\.//' | awk 'BEGIN {FS="!"} { printf("%s\n",$1)}'  ; }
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
# read ocean namelist
lecture $namoce "nn_itend" > ccO1
. ./ccO1

# Update pisces namelist
change_string $namelist ln_pisdmp $LK_DMP
change_string $namelist nn_pisdmp $nn_itend

