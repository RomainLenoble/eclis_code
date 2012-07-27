#!/bin/sh

# creation dun executable qui permet de modifier la date et l'heure d
# un restart et de la fixer a la date donnée dans bidon_datres
#Modif SS 27/09/09: passage de lixrd + libemos à libfa

set -ex

cat <<EOF> SM.f
      PROGRAM INI
C
      CHARACTER CLLEC*16,CFNISH*16
      INTEGER IDATEF(11)
      ILAG=0
      CLLEC='CADRE LECTURE   '
      CFNISH='Restart'
      IUNTIN=2
C
      OPEN(1,FILE='bidon_datres')    
      READ(1,*) IYEAR,IMONT,IDAY,IHOUR
C
      CALL FAITOU(IREP,IUNTIN,.TRUE.,CFNISH,'OLD',.TRUE.,
     S    .TRUE.,1,1,0,CLLEC)
      CALL FADIES(IREP,IUNTIN,IDATEF)
      write(6,'(''AVANT'')')
      write(6,*)IDATEF
      IDATEF(1)=IYEAR
      IDATEF(2)=IMONT
      IDATEF(3)=IDAY
      IDATEF(4)=IHOUR
      IDATEF(7)=ILAG
      write(6,'(''APRES'')')
      write(6,*)IDATEF
      CALL FANDAR(IREP,IUNTIN,IDATEF)
      CALL FAIRME(IREP,IUNTIN,'OLD')
C
      STOP
      END
EOF
#
XRD=/cnrm/gc/mrga/mrga589/public/lib/libfa.a
#XRD=/cnrm/gc/mrga/mrga589/public/lib/libxrd.a
#EMOS=/usr/local/lib/PORT/libemos.a
#
# Fortran compiler
export FRT_NAME="sxmpif90"

# include files
export INC="-I. -I/SX/usr/include"

export LOADER=sxmpif90
export OPTSLDR="-float0 -Wl \"-h muldefs\" "

export OPTF="-Ep -float0 \
-Wf\"-O nooverlap -pvctl loopcnt=1000000 -P l -L map\""

export OPTF="$OPTF -Chopt"

$FRT_NAME -c $OPTF  SM.f
$LOADER $OPTSLDR -o datres.1 SM.o $XRD $EMOS

rm SM.f SM.o i.SM.L

