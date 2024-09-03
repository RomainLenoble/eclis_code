#!/bin/ksh
#
# Update Arpege namelist according to YEAR and MONTH to run NDAY
# Also account fo NPROC, ARPOUTSTEP
# CMIP-6 version
#
set -x
Namelist=$1
YEAR=$2
MONTH=$3
DAY=$4
HOUR=$5
NDAY=$6
NPROC=$7
save_all_restart=$8
namvars=$9
namscen=${10}
year_ghg=${11}
LCPL=${12:-0}
NHH=${13}
LSFXIOS=${14}
LATMIOS=${15}
# Nouveautés
NCMIP=${16}
NSCEN=${17}
namscendir=`dirname $namscen `
[ $NCMIP == 6 ] && [ $NSCEN == 1 ] && constsol=${namscendir}/sol_SSP126.dat
[ $NCMIP == 6 ] && [ $NSCEN == 2 ] && constsol=${namscendir}/sol_SSP245.dat
[ $NCMIP == 6 ] && [ $NSCEN == 3 ] && constsol=${namscendir}/sol_SSP370.dat
[ $NCMIP == 6 ] && [ $NSCEN == 4 ] && constsol=${namscendir}/sol_SSP585.dat

# Some namelist variables are transformed into UNIX variables
grep "TSTEP=" $Namelist >cc1
grep "NFRPOS="  $Namelist >>cc1
grep "NFRHIS="  $Namelist >>cc1
grep "N1POS="  $Namelist >>cc1
grep "NINDAT="  $Namelist >>cc1
grep "LINC="  $Namelist >>cc1
sed -e "s/,/ #/" -e "s/= */=/" cc1 >cc2
. ./cc2

ISTEP=${TSTEP%*.}
# EAC fixe NFRPOS par NHH et TSTEP, ASTER met NFRPOS dans la namelist ...
if [[ $NFRPOS = *AUTO* ]] ; then 
    NFRPOS=$(( NHH * 3600 ))
    NFRPOS=$(( NFRPOS / ISTEP ))
fi

if [ $LSFXIOS -eq 1 ] ; then 
    # When Sfx outputs are handled by XIOS, it make sense that Arpege 
    # calls Sfx IO scheme at each time-step 
    NFRSFXHIS=1 ;
else
    if [ "$SFXSTEPOUT" ] ; then NFRSFXHIS=$(( SFXSTEPOUT / ISTEP ))
    else NFRSFXHIS=$NFRPOS ; fi
fi
if [ ${CSTOP:-AUTO} == AUTO ] ; then 
    NSTOP=$(( NDAY * 86400 / ISTEP ))
fi
#
[ -z "$N1POS" -o "$N1POS" == AUTO ] && N1POS=$((1 - $LATMIOS))
#
if [ $save_all_restart -ne 0 ] ; then
    if [[ $NFRHIS = *AUTO* ]] ; then 	NFRHIS=$NFRPOS ; fi
else
    NFRHIS=$NSTOP;
fi
NSTEP_ATM=$( printf "%04d" $NSTOP )
# AROME output files are named in hours and not in timesteps
[ ${LINC:=.FALSE.} == ".TRUE." -o  ${LINC:=.FALSE.} == ".T." ] && NSTEP_ATM=$((NSTEP_ATM * ISTEP / 3600))
NSSSSS=$((HOUR*3600))
# post CY41
CSTOP=t$NSTOP
# Every 15'
NRADFR=$(( 900 / ISTEP ))
set -x
#--------------------------------------------------------------
# And the namelist is updated:
#--------------------------------------------------------------
sed -e "s/;.*//"  -e "/^ *$/d" \
    -e "s/NINDAT=.*/NINDAT=${YEAR}${MONTH}${DAY},/" \
    -e "s/NSSSSS=.*/NSSSSS=$NSSSSS,/" \
    -e "s/CSTOP=.*/CSTOP=t$NSTOP,/" \
    -e "s/NFRHIS=.*AUTO.*/NFRHIS=$NFRHIS,/" \
    -e "s/NFRSFXHIS=.*/NFRSFXHIS=$NFRSFXHIS,/" \
    -e "s/NFRPOS=.*AUTO.*/NFRPOS=$NFRPOS,/" \
    -e "s/N1POS=.*AUTO.*/N1POS=$N1POS,/" \
    -e "s/NFRRAZ=.*AUTO.*/NFRRAZ=$NFRPOS,/" \
    -e "s/NRADFR=.*/NRADFR=$NRADFR,/"   \
    -e "s:GHGDATADIR=.*:GHGDATADIR=\"${namscendir}/\",:" \
    -e "s/NGHGCMIP=.*/NGHGCMIP=$NCMIP,/"   \
    -e "s/NRCP=.*/NRCP=$NSCEN,/"   \
    -e "s/NPROC=.*/NPROC=$NPROC,/" \
    -e "s/NSTRIN=.*AUTO.*/NSTRIN=$NPROC,/" \
    -e "s/NSTROUT=.*AUTO.*/NSTROUT=$NPROC,/" \
    -e "s/NSTRIN=.*NPROC.*/NSTRIN=$NPROC,/" \
    -e "s/NPROC_IO=.*,/NPROC_IO=0,/" \
    -e "s/NPROCESS_LEVEL=.*,/NPROCESS_LEVEL=0,/" \
    -e "/CNMEXP/d" \
    -e "/CLSURFEX_FNAME/d" \
    -e "/NPRGPNS/d" \
    -e "/NPRGPEW/d" \
    -e "/NPRTRW/d" \
    -e "/NPRTRV/d" \
    -e "s/MBX_SIZE=.*AUTO.*/MBX_SIZE=2048000000,/" \
    $Namelist > Namelist.tmp

if egrep -q "NFPOS *= *AUTO" Namelist.tmp ; then
    NFPOS=1 ; [ $LSFXIOS -eq 1 ] && NFPOS0=
    sed -i -e "s/NFPOS *= *AUTO/NFPOS=$NFPOS/" Namelist.tmp 
fi

if egrep -q "LMCC03=.*AUTO" Namelist.tmp ; then
    LMCC03=.FALSE. ; [ $LCPL -eq 1 ] && LMCC03=.TRUE.
    sed -e  "s/LMCC03=.*AUTO.*/LMCC03=$LMCC03,/" Namelist.tmp >  Namelist.tmp2
    mv -f Namelist.tmp2  Namelist.tmp 
fi

# Updating GHG and solar irradiance if forcing file provided

if [ ! -z "$namscen" -a ! -z "$year_ghg" ] ; then
  grep ^$year_ghg $namscen > concent || \
  { echo "Cannot find GHG data for year $year_ghg in file FORGHG ($namscen)" ; exit 1 ; }
  read yy CO2 CH4 N2O CFC11 CFC12 < concent
  # Write adequate namscen
  echo  " RCCO2="${CO2}"E-06," > nam_tmp
  echo  " RCCH4="${CH4}"E-09," >> nam_tmp
  echo  " RCN2O="${N2O}"E-09," >> nam_tmp
  echo  " RCCFC11="${CFC11}"E-12," >> nam_tmp
  echo  " RCCFC12="${CFC12}"E-12," >> nam_tmp
  grep ^$year_ghg $constsol >constsol
  read yy SOL CLX < constsol
  echo  " RCLX="${CLX}"E-12," > nam_tmp2
  echo  " RI0="${SOL}"," > nam_tmp3
  if egrep -q "CHEM_LACTIVE=.T." Namelist.tmp ; then
    echo  " CHEM_RELA_TRO_CO2="${CO2}"E-06,"          > nam_tmp4
    echo  " CHEM_RELA_TRO_CH4="${CH4}"E-09,"         >> nam_tmp4
    echo  " CHEM_RELA_TRO_N2O="${N2O}"E-09,"         >> nam_tmp4
    echo  " CHEM_RELA_TRO_CFC11="${CFC11chm}"E-12,"  >> nam_tmp4
    echo  " CHEM_RELA_TRO_CFC12="${CFC12}"E-12,"     >> nam_tmp4
    echo  " CHEM_RELA_TRO_CO="${CO}"E-09,"           >> nam_tmp4
    echo  " CHEM_RELA_TRO_CFC113="${CFC113}"E-12,"   >> nam_tmp4
    echo  " CHEM_RELA_TRO_CCl4="${CCl4}"E-12,"       >> nam_tmp4
    echo  " CHEM_RELA_TRO_CH3CCl3="${CH3CCl3}"E-12," >> nam_tmp4
    echo  " CHEM_RELA_TRO_CH3Cl="${CH3Cl}"E-12,"     >> nam_tmp4
    echo  " CHEM_RELA_TRO_HCFC22="${HCFC22}"E-12,"   >> nam_tmp4
    echo  " CHEM_RELA_TRO_CH3Br="${CH3Br}"E-12,"     >> nam_tmp4
    echo  " CHEM_RELA_TRO_H1211="${H1211}"E-12,"     >> nam_tmp4
    echo  " CHEM_RELA_TRO_H1301="${H1301}"E-12,"     >> nam_tmp4
    echo  " CHEM_RELA_TRO_Cly="${Cly}"E-12,"         >> nam_tmp4
    echo  " CHEM_RELA_TRO_Bry="${Bry}"E-12,"         >> nam_tmp4
  fi
  # First delete NAMSCEN from nameliste  
  sed  -e "/RCCO2/d" -e "/RCCH4/d" -e "/RCN2O/d" -e "/RCCFC1./d" \
       -e "/&NAERAD/r nam_tmp" Namelist.tmp > Namelist.tmp2
  sed  -e "/RCLX/d" -e "/&NAMTOPH/r nam_tmp2" Namelist.tmp2 > Namelist.tmp3
  sed  -e "/RI0/d" -e "/&NAMSCEN/r nam_tmp3" Namelist.tmp3 > Namelist.tmp4
  sed  -e "/CHEM_RELA_TRO_N2O/d" \
       -e "/CHEM_RELA_TRO_CH4/d" \
       -e "/CHEM_RELA_TRO_CO/d" \
       -e "/CHEM_RELA_TRO_CO2/d" \
       -e "/CHEM_RELA_TRO_CFC11/d" \
       -e "/CHEM_RELA_TRO_CFC12/d" \
       -e "/CHEM_RELA_TRO_CFC113/d" \
       -e "/CHEM_RELA_TRO_CCl4/d" \
       -e "/CHEM_RELA_TRO_CH3CCl3/d" \
       -e "/CHEM_RELA_TRO_CH3Cl/d" \
       -e "/CHEM_RELA_TRO_HCFC22/d" \
       -e "/CHEM_RELA_TRO_CH3Br/d" \
       -e "/CHEM_RELA_TRO_H1211/d" \
       -e "/CHEM_RELA_TRO_H1301/d" \
       -e "/CHEM_RELA_TRO_Cly/d" \
       -e "/CHEM_RELA_TRO_Bry/d" \
       -e "s/NAMCHEMEMIS/CHEMEMIS/g" \
       -e '/&NAMCHEM *$/r nam_tmp4' Namelist.tmp4 > Namelist.tmp40
  sed  -e "s/CHEMEMIS/NAMCHEMEMIS/g" Namelist.tmp40 >  $Namelist
  rm concent nam_tmp nam_tmp2 nam_tmp3 Namelist.tmp Namelist.tmp2 Namelist.tmp3 Namelist.tmp4 Namelist.tmp40
else 
  mv Namelist.tmp $Namelist
fi

export $(grep -E "^ *NFRSFXHIS=" $Namelist | sed -e s/,//)
echo "NSTOP="$NSTOP > $namvars
echo "NFRHIS="$NFRHIS >> $namvars
echo "NFRSFXHIS="$NFRSFXHIS >> $namvars
echo "NFRPOS="$NFRPOS >> $namvars
echo "NSTEP_ATM="$NSTEP_ATM >> $namvars
chmod +x $namvars
rm cc1 cc2
