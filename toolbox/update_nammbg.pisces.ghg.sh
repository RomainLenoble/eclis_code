#!/bin/ksh
#
set -vx
# Update OPA namelist according to YEAR and MONTH to run NDAY
#
namelist=$1
YEARin=$2
SCENARIO=$3
GAS=$4
#
#
function supergrep {
    grep "^ *$1 *=" $2 | sed -e "s/ *\!.*//"
}

## -- Ensures initial date is constrained
if [ ${YEARin} -lt 1750 ] 
then
  YEAR=1750
else
  YEAR=${YEARin}
fi

## -- ghg update
#======================================================
pco2_pisces=$( supergrep ${GAS}         ${namelist} )
echo "Update ${GAS} seen by the marine biogeochemical model (pisces namelist):"
echo "${pco2_pisces}"
#
# read the ghg in the scenario file
[ ${GAS} == 'atcco2' ] && pco2_scn=$( echo "$( grep ^${YEAR} ${SCENARIO} | head -1 )" | awk '{print $2}' )
[ ${GAS} == 'atcn2o' ] && pco2_scn=$( echo "$( grep ^${YEAR} ${SCENARIO} | head -1 )" | awk '{print $4}' )
echo "To the values of : ${pco2_scn}"
# Update the namelist
sed -e "s%$pco2_pisces%  ${GAS} = ${pco2_scn} %"  ${namelist} > nam.tmp
mv nam.tmp ${namelist}

