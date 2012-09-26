!sxmpif90 -Ep -float0 -Wf\"-O nooverlap -pvctl loopcnt=1000000 -P l -L map\" -Chopt change_date_sfx_fa.f90 /cnrm/gc/mrga/mrga589/public/lib/libfa.a -o change_date_sfx_fa
!
! Lecture du fichier restart fa et changer sa date avec les valeurs lues en argument : YYYY MM DD HH
!
PROGRAM change_date_sfx_fa
!----------------------------------------------------------------------     
IMPLICIT NONE
!
CHARACTER(len=16)      :: CADRE,YNAME
CHARACTER(len=200)     :: FAFILE  ! was : 'SURFOUT.fa'
INTEGER                ::IREP, IUNTIN, INB,I
INTEGER, DIMENSION(11)  :: IDATE
REAL(KIND=8),DIMENSION(3)     :: ZDONNE
!
YNAME='FULLDTCUR%TDATE'
READ *,FAFILE,IDATE(1),IDATE(2),IDATE(3),IDATE(4)       ! YYYY MM DD HH
IDATE(5)=0     ! min
IDATE(6)=1     ! Indicateur d unite d echeance
IDATE(7:11)=0  
!
IUNTIN=41
CALL FANMSG(0)
CALL FAITOU(IREP,IUNTIN,.TRUE.,TRIM(FAFILE),'OLD',.TRUE.,.FALSE.,0,1,INB,CADRE)
!
CALL FALAIS(IREP,IUNTIN,YNAME,ZDONNE,3)
WRITE(6,*)'End date',ZDONNE
!
DO I=1,3
   ZDONNE(I)=REAL(IDATE(I))
END DO
!
WRITE(6,*)'Spinup ini date',ZDONNE
!
CALL FAISAN(IREP,IUNTIN,YNAME,ZDONNE,3)
!
CALL FANDAR(IREP,IUNTIN,IDATE)
CALL FAIRME(IREP,IUNTIN,'OLD')
!
! --------------------------------------------------------------------
END PROGRAM change_date_sfx_fa
