#!/bin/ksh
#
# Update Arpege namelist according to YEAR and MONTH to run NDAY
# Also account fo NPROC, ARPOUTSTEP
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

# Some namelist variables are transformed into UNIX variables
grep "TSTEP=" $Namelist >cc1
grep "NDGLG="  $Namelist >>cc1
grep "NFRPOS="  $Namelist >>cc1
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
NSTOP=$(( NDAY * 86400 / ISTEP ))
NSTOP=2
if [ $LSFXIOS -eq 1 ] ; then
    # Need on more timetsep because XIos is fed at
    # beginning of aplpar, with fields from previous timestep 
    NSTOP2=$((NSTOP + 1))
else
    NSTOP2=$NSTOP
fi
if [ $save_all_restart -ne 0 ] ; then NFRHIS=$NFRPOS ; else NFRHIS=$NSTOP; fi
NSTEP_ATM=$( printf "%04d" $NSTOP )
NSSSSS=$((HOUR*3600))
set +x
N=1 ; while [ $N -lt $NDGLG ] ; do  
    [ $(( NPROC % N )) -eq 0 ] && NPRTRW=$N ; 
    N=$(( N + 1 )) 
done
echo NPRTRW set to $NPRTRW
set -x
NPRTRV=$(( NPROC / NPRTRW ))
#--------------------------------------------------------------
# And the namelist is updated:
#--------------------------------------------------------------
sed -e "s/;.*//"  -e "/^ *$/d" \
    -e "s/NINDAT=.*/NINDAT=${YEAR}${MONTH}${DAY},/" \
    -e "s/NSSSSS=.*/NSSSSS=$NSSSSS,/" \
    -e "s/NSTOP=.*/NSTOP=$NSTOP2,/" \
    -e "s/NFRHIS=.*/NFRHIS=$NFRHIS,/" \
    -e "s/NFRSFXHIS=.*/NFRSFXHIS=$NFRSFXHIS,/" \
    -e "s/NFRCORM=.*AUTO.*/NFRCORM=$NFRPOS,/" \
    -e "s/NFRPOS=.*AUTO.*/NFRPOS=$NFRPOS,/" \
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

if egrep -q "LMCC03=.*AUTO" Namelist.tmp ; then
    LMCC03=.FALSE. ; [ $LCPL -eq 1 ] && LMCC03=.TRUE.
    sed -e  "s/LMCC03=.*AUTO.*/LMCC03=$LMCC03,/" Namelist.tmp >  Namelist.tmp2
    mv -f Namelist.tmp2  Namelist.tmp 
fi

# Updating GHG and solar irradiance if forcing file provided
if [ ! -z "$namscen" -a ! -z "$year_ghg" ] ; then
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

export $(grep -E "^ *NFRSFXHIS=" $Namelist | sed -e s/,//)
echo "NSTOP="$NSTOP > $namvars
echo "NFRHIS="$NFRHIS >> $namvars
echo "NFRSFXHIS="$NFRSFXHIS >> $namvars
echo "NFRPOS="$NFRPOS >> $namvars
echo "NSTEP_ATM="$NSTEP_ATM >> $namvars
chmod +x $namvars
rm cc1 cc2
