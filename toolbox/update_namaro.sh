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
LLSMIOS=${14}
LATMIOS=${15}

# Some namelist variables are transformed into UNIX variables
grep "TSTEP=" $Namelist >cc1
grep "NDGLG="  $Namelist >>cc1
grep "NFRPOS="  $Namelist >>cc1
grep "NFRHIS="  $Namelist >>cc1
grep "N1POS="  $Namelist >>cc1
grep "CSTOP="  $Namelist >>cc1
grep "LINC="  $Namelist >>cc1
sed -e "s/,/ #/" -e "s/= */=/" cc1 >cc2
. ./cc2

ISTEP=${TSTEP%*.}
# EAC fixe NFRPOS par NHH et TSTEP, ASTER met NFRPOS dans la namelist ...
if [[ $NFRPOS = *AUTO* ]] ; then 
    NFRPOS=$(( NHH * 3600 ))
    NFRPOS=$(( NFRPOS / ISTEP ))
fi

#if [ $LSFXIOS -eq 1 ] ; then 
#    # When Sfx outputs are handled by XIOS, it make sense that Arpege 
#    # calls Sfx IO scheme at each time-step 
#    NFRSFXHIS=1 ;
#else
#    if [ "$SFXSTEPOUT" ] ; then NFRSFXHIS=$(( SFXSTEPOUT / ISTEP ))
#    else NFRSFXHIS=$NFRPOS ; fi
#fi
if [ ${CSTOP:-AUTO} == AUTO ] ; then
    NSTOP=$(( NDAY * 86400 / ISTEP ))
else
    # CSTOP already holds the wanted value
    NSTOP=${CSTOP#t}
fi
#
if [ -z "$N1POS" -o "$N1POS" == AUTO ] ; then
    if [ $LATMIOS -eq 0 -o $LLSMIOS -eq 0 ] ; then
        N1POS=1
    else
        N1POS=0
    fi
fi
#
if [ $save_all_restart -ne 0 ] ; then
    if [[ $NFRHIS = *AUTO* ]] ; then 	NFRHIS=$NFRPOS ; NFRSFXHIS=$NFRPOS ; fi
else
    NFRHIS=$NSTOP; NFRSFXHIS=$NSTOP ;
fi
NSTEP_ATM=$( printf "%04d" $NSTOP )
# with LINC=.TRUE. AROME output files are named in hours and not in timesteps (as update_namaro_cy46.sh)
[ "${LINC:-.FALSE.}" == ".TRUE." -o "${LINC:-.FALSE.}" == ".T." ] && NSTEP_ATM=$((NSTOP * ISTEP / 3600))
NSSSSS=$((HOUR*3600))

#set +x
#N=1 ; while [ $N -lt $NDGLG ] ; do  
#    [ $(( NPROC % N )) -eq 0 ] && NPRTRW=$N ; 
#    N=$(( N + 1 )) 
#done
#echo NPRTRW set to $NPRTRW
#set -x
#NPRTRV=$(( NPROC / NPRTRW ))
# NPROC=512
#--------------------------------------------------------------
# And the namelist is updated:
#--------------------------------------------------------------
sed -e "s/;.*//"  -e "/^ *$/d" \
    -e "s/NINDAT=.*/NINDAT=${YEAR}${MONTH}${DAY},/" \
    -e "s/NSSSSS=.*/NSSSSS=$NSSSSS,/" \
    -e "s/CSTOP=.*/CSTOP=t$NSTOP,/" \
    -e "s/NFRHIS=.*AUTO.*/NFRHIS=$NFRHIS,/" \
    -e "s/NFRSFXHIS=.*AUTO.*/NFRSFXHIS=$NFRSFXHIS,/" \
    -e "s/NFRPOS=.*AUTO.*/NFRPOS=$NFRPOS,/" \
    -e "s/N1POS=.*AUTO.*/N1POS=$N1POS,/" \
    -e "s/NFRRAZ=.*AUTO.*/NFRRAZ=$NFRPOS,/" \
    -e "s/NPROC=.*/NPROC=$NPROC,/" \
    -e "s/NPRTRW=.*AUTO.*/NPRTRW=$NPRTRW,/" \
    -e "s/NPRTRV=.*AUTO.*/NPRTRV=$NPRTRV,/" \
    -e "s/NPRGPNS=.*AUTO.*/NPRGPNS=$NPROC,/" \
    -e "s/NPRGPNS=.*NPROC.*/NPRGPNS=$NPROC,/" \
    -e "/NPRGPEW=.*AUTO.*/d" \
    -e "s/NSTRIN=.*AUTO.*/NSTRIN=$NPROC,/" \
    -e "s/NSTROUT=.*AUTO.*/NSTROUT=$NPROC,/" \
    -e "s/NSTRIN=.*NPROC.*/NSTRIN=$NPROC,/" \
    -e "s/NSTROUT=.*NPROC.*/NSTROUT=$NPROC,/" \
    -e "s/MBX_SIZE=.*AUTO.*/MBX_SIZE=2048000000,/" \
    $Namelist > Namelist.tmp

#if egrep -q "LFPOS *= *AUTO" Namelist.tmp ; then
#    LFPOS=.TRUE. ; [ $LATMIOS -eq 1 -o $LLSMIOS -eq 1 ] && LFPOS=.FALSE.
#    sed -i -e "s/LFPOS *= *AUTO/LFPOS=$LFPOS/" Namelist.tmp 
#fi

if egrep -q "LMCC03=.*AUTO" Namelist.tmp ; then
    LMCC03=.FALSE. ; [ $LCPL -eq 1 ] && LMCC03=.TRUE.
    sed -e  "s/LMCC03=.*AUTO.*/LMCC03=$LMCC03,/" Namelist.tmp >  Namelist.tmp2
    mv -f Namelist.tmp2  Namelist.tmp 
fi

# Updating GHG and solar irradiance if forcing file provided
if [ ! -z "$namscen" -a ! -z "$year_ghg" ] ; then
  grep ^$year_ghg $namscen > concent || \
  { echo "Cannot find GHG data for year $year_ghg in file FORGHG ($namscen)" ; exit 1 ; }
  read yy CO2 CH4 N2O CFC11 CFC12 SOL CLX CFC11chm CO CFC113 CCl4 CH3CCl3 CH3Cl HCFC22 CH3Br H1211 H1301 Cly Bry < concent
  # Write adequate namscen
  echo  "   RCCO2="${CO2}"E-06," > nam_tmp
  echo  "   RCCH4="${CH4}"E-09," >> nam_tmp
  echo  "   RCN2O="${N2O}"E-09," >> nam_tmp
  echo  "   RCCFC11="${CFC11}"E-12," >> nam_tmp
  echo  "   RCCFC12="${CFC12}"E-12," >> nam_tmp
  echo  "   RCLX="${CLX}"E-12," > nam_tmp2
  echo  "   RI0="${SOL}"," > nam_tmp3
  if egrep -q "LCHEM_ARPCLIM=.T." Namelist.tmp ; then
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
