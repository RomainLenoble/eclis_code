#!/bin/sh
#
#
EXPID=$1
IFRELAN=${2:-1}
#
loc=`pwd`
cd $HOME/tmp
rm -f $TMPDIR/*
cd $TMPDIR
#
# Recherche du repertoire de relance
grep "^$EXPID=" $HOME/.relances/relanrc | sed s/"^$EXPID="//g > toto 
relrc=$(cat toto)
RELDIR=${relrc:-$HOME/relances/$EXPID}
#
. $RELDIR/$EXPID.conf
cd $FTEXP
#
rm ftputatm  >/dev/null 2>&1
touch ftputatm
#
ls -d tardir.* > toto 2>/dev/null
iftar=$( wc -l toto | awk '{print $1}' )
rm -f toto
if [ $iftar -gt 0 ] ; then 
  ATMOUTARCH=${ATMOUTARCH:-$OUTARCH}
  for rep in `ls -d tardir.*` ; do
    date=$( echo $rep | awk -F. '{printf("%s\n",$2)}' ) 
    cd $rep
    tar cf POST${EXPID}${date} *
    mv POST${EXPID}${date} ..
    echo ${FTEXP}/POST${EXPID}${date} $ATMOUTARCH/POST${EXPID}${date} >> ${FTEXP}/ftputatm
    cd ..
  done
  lastdate_atm=$date
  if [ $LMSE  -eq 1 ] ; then
    for rep in `ls -d sfxdir.*` ; do
      date=$( echo $rep | awk -F. '{printf("%s\n",$2)}' ) 
      cd $rep
      tar cf SFXPOST$EXPID${date} *
      mv SFXPOST${EXPID}${date} ..
      echo ${FTEXP}/SFXPOST$EXPID${date} ${SFXOUTARCH}/SFXPOST$EXPID${date} >> ${FTEXP}/ftputatm
      cd ..
    done
    lastdate_sfx=$date
    if [ $lastdate_sfx -ne $lastdate_atm ]  ; then
       echo "Il n'y a pas le même nombre de mois a sauver pour ARPEGE et SURFEX"
       echo "Il faut décider manuellement de la date de relance et verifier le fichier historique"
       IFRELAN=0
    fi
  fi
#
#
  cd $FTEXP
  for file in `ls ftput*` ; do
    echo $file
    ftput < $file
  done
#
  lastyear=$( printf "%04d" $(( $((10#$lastdate_atm)) / 100 )) )
  lastmonth=$( printf "%02d" $(( $lastdate_atm % 100 )) )
  nextmonth=$( printf "%02d" $(($((10#$lastmonth))%12 + 1)) )
  nextyear=$lastyear
  if [ $nextmonth -eq 1 ] ; then
    nextyear=$( printf "%04d" $((lastyear + 1)) )
  fi
  cd $loc
  if [ $IFRELAN -eq 1 ] ; then 
     DATFC=${nextyear}${nextmonth}00
     echo "Date de redemarrage : "${nextyear}${nextmonth}01
     echo ""
     sed -e s!^DAFC.*!DAFC\ ${DATFC}! \
         -e s!^DACT.*!DACT\ ${DATFC}! $RELDIR/${EXPID}_his > tmp_his
     mv tmp_his $RELDIR/${EXPID}_his
     relan $EXPID
  fi
else 
  if [ $IFRELAN -eq 1 ] ; then
    echo "Plantage tout au debut, on relance quand meme"
    echo o | relan $EXPID
  fi
fi
