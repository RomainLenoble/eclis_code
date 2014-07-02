!sxmpif90 -Ep -float0 -Wf\"-O nooverlap -pvctl loopcnt=1000000 -P l -L map\" -Chopt change_date_sfx_fa.f90 /cnrm/gc/mrga/mrga589/public/lib/libfa.a -o change_date_sfx_fa
!
! sur beaufix apres avoir source compile_setup $LOADER $OPTSLDR -o change_date_sfx_fa change_date_sfx_fa.f90 $XRD $EMOS
!
! Lecture du fichier restart fa et changer sa date avec les valeurs lues en arguments : 
!   nomfic YYYY MM DD HH
!
PROGRAM change_date_sfx_fa
!----------------------------------------------------------------------     
IMPLICIT NONE
!
CHARACTER(len=16)      :: CADRE,YNAMED,YNAMET
INTEGER                ::IREP, IUNTIN, INB,I
INTEGER, DIMENSION(11)  :: IDATE
REAL(KIND=8),DIMENSION(3)     :: ZDONNE
REAL(KIND=8)     :: ZTIME
!
YNAMED='FULLDTCUR%TDATE'
YNAMET='FULLDTCUR%TIME'
READ *,IDATE(1),IDATE(2),IDATE(3),IDATE(4)       ! YYYY MM DD HH
IDATE(5)=0     ! min
IDATE(6)=1     ! Indicateur d unite d echeance
IDATE(7:11)=0  
!
IUNTIN=41
CALL FANMSG(0)
CALL FAITOU(IREP,IUNTIN,.TRUE.,'Restart','OLD',.TRUE.,.FALSE.,0,1,INB,CADRE)
!
CALL FANDAR(IREP,IUNTIN,IDATE)
!
CALL FATALE(IREP,IUNTIN,.FALSE.)
CALL FALAIS(IREP,IUNTIN,YNAMED,ZDONNE,3)
IF ( IREP /= 0 ) THEN
  WRITE(6,*) 'New date :',IDATE(:6)
ELSE
! Dans ce cas on a affaire a des fichiers post-sfx7.2
  WRITE(6,*)'End date',ZDONNE
  CALL FALAIS(IREP,IUNTIN,YNAMET,ZTIME,1)
  WRITE(6,*)'End time',ZTIME
  !
  DO I=1,3
    ZDONNE(I)=REAL(IDATE(I))
  END DO
  ZTIME=IDATE(4)*3600.
  !
  WRITE(6,*)'Spinup ini date time',ZDONNE,ZTIME
  !
  CALL FAISAN(IREP,IUNTIN,YNAMED,ZDONNE,3)
  CALL FAISAN(IREP,IUNTIN,YNAMET,ZTIME,1)
ENDIF
!
CALL FAIRME(IREP,IUNTIN,'OLD')
!
! --------------------------------------------------------------------
END PROGRAM change_date_sfx_fa
