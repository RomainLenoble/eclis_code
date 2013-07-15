#!/bin/ksh
#
# Update Arpege namelist according to YEAR and MONTH to run NDAY
#
Namelist=$1
YEAR=$2
MONTH=$3
DAY=$4
HOUR=$5
NDAY=$6
NPROC=$7
save_all_restart=$8
namvars=$9
# Some namelist variables are transformed into UNIX variables
grep "TSTEP=" $Namelist >cc1
grep "NFLEVG=" $Namelist >>cc1
grep "NFRPOS="  $Namelist >>cc1
grep "NFRSFXHIS="  $Namelist >>cc1
sed -e "s/,/ #/" -e "s/= */=/" cc1 >cc2
. ./cc2
ISTEP=${TSTEP%*.}
NSTOP=$(( NDAY * 86400 ))
NSTOP=$(( NSTOP / ISTEP ))
if [ $save_all_restart -ne 0 ] ; then 
NFRHIS=$NFRPOS
else
NFRHIS=$NSTOP
fi
NSTEP_ATM=$( printf "%04d" $NSTOP )
NSSSSS=$((HOUR*3600))
#--------------------------------------------------------------
# And the namelist is updated:
#--------------------------------------------------------------
sed -e "s/;.*//"  -e "/^ *$/d" \
    -e "s/NINDAT=.*/NINDAT=${YEAR}${MONTH}${DAY},/" \
    -e "s/NSSSSS=.*/NSSSSS=$NSSSSS,/" \
    -e "s/NSTOP=.*/NSTOP=$NSTOP,/" \
    -e "s/NFRHIS=.*/NFRHIS=$NFRHIS,/" \
    -e "s/NPROC=.*,/NPROC=$NPROC,/" \
    -e "s/NFRCORM=.*/NFRCORM=$NFRPOS,/" \
    -e "s/NFRRAZ=.*/NFRRAZ=$NFRPOS,/" \
    -e "s/NPROC=.*,/NPROC=$NPROC,/" \
    -e "s/NPRGPNS=.*,/NPRGPNS=$NPROC,/" \
    -e "s/NPRTRW=.*,/NPRTRW=$NPROC,/" \
    -e "s/NPROCA=.*,/NPROCA=$NPROC,/" \
    -e "s/NSTRIN=.*,/NSTRIN=$NPROC,/" \
    -e "s/NSTROUT=.*,/NSTROUT=1,/" \
    $Namelist > Namelist.tmp
set -x
namscen=${10}
year_ghg=${11}
if [ ! -z "$namscen" -a ! -z $year_ghg ] ; then
  grep ^$year_ghg $namscen > concent
  read yy CO2 CH4 N2O CFC11 CFC12 SOL CLX < concent
  # Write adequate namscen
  echo  " RCCO2="${CO2}"E-06," > nam_tmp
  echo  " RCCH4="${CH4}"E-09," >> nam_tmp
  echo  " RCN2O="${N2O}"E-09," >> nam_tmp
  echo  " RCCFC11="${CFC11}"E-12," >> nam_tmp
  echo  " RCCFC12="${CFC12}"E-12," >> nam_tmp
  echo  " RCLX="${CLX}"E-12," > nam_tmp2
  echo  " RI0="${SOL}"," > nam_tmp3
  # First delete NAMSCEN from nameliste  
  sed  -e "/RCCO2/d" -e "/RCCH4/d" -e "/RCN2O/d" -e "/RCCFC1./d" \
       -e "/&NAERAD/r nam_tmp" Namelist.tmp > Namelist.tmp2
  sed  -e "/RCLX/d" -e "/&NAMTOPH/r nam_tmp2" Namelist.tmp2 > Namelist.tmp3
  sed  -e "/RI0/d" -e "/&NAMSCEN/r nam_tmp3" Namelist.tmp3 > $Namelist
  rm concent nam_tmp nam_tmp2 nam_tmp3 Namelist.tmp Namelist.tmp2  Namelist.tmp3
else 
  mv Namelist.tmp $Namelist
fi
echo "NSTOP="$NSTOP > $namvars
echo "NFRHIS="$NFRHIS >> $namvars
echo "NFRSFXHIS="$NFRSFXHIS >> $namvars
echo "NFRPOS="$NFRPOS >> $namvars
echo "NSTEP_ATM="$NSTEP_ATM >> $namvars
chmod +x $namvars
rm cc1 cc2
