#!/usr/bin/env bash

TARGET=$(cd $(dirname $0); pwd)/post_river
. ~/arpege/library/compile_setup

cat << EOF > postriv.f90
PROGRAM post_river
!
! =======================================================================
!  Goal    : Computes :
!		- monthtly averages of TRIP output data (outflow)
!		- monthtly time series of TRIP outflows
!  Method  : Read adressed daily file names in list_files_DL, then read 
!            all these direct access files and compute averages + time 
!            series
!  Created : D. Salas y Melia (12/06/01)
!
! =======================================================================

IMPLICIT NONE 
CHARACTER(8), PARAMETER ::                                              &
  ydummy='rienrien'
INTEGER ::								&
  eof,ios,irecl,irec,ioffset
INTEGER ::								&
  jj,jl,jf,jd
INTEGER ::								&
  jpi,jpj,jpif,jpjf,jpl,jpft
CHARACTER(8) ::								&
  yword,yword0,ytygri
CHARACTER(8), DIMENSION(:), ALLOCATABLE ::				&
  ywordt
CHARACTER(80) ::							&
  yline,yfnametm,yfnametd
CHARACTER(80), DIMENSION(:), ALLOCATABLE ::				&
  ynamet
REAL*4, DIMENSION(:,:), ALLOCATABLE ::					&
  zfield4
REAL*4, DIMENSION(:,:,:), ALLOCATABLE ::				&
  zfieldt

!
!* First read input parameters
!
! Field dimensions
!
READ*,jpi
READ*,jpj
!
! Monthly file name
!
READ*,yfnametm
!
! Daily file name
!
READ*,yfnametd
!
!
PRINT*
PRINT*,'         ************************************************'
PRINT*,'         *** BEGIN RIVER ROUTING MODEL POSTPROCESSING ***'
PRINT*,'         ************************************************'
!
! We want to know how many lines there are in 'list_files_DL' file
!
jpl = 0
eof = 0
OPEN(UNIT=1,FILE='list_files_DL',FORM='FORMATTED')
DO WHILE ( eof==0 )
  READ(1,*,IOSTAT=eof) yline
  IF ( eof==0 ) jpl = jpl+1
END DO
CLOSE(1)
!
!* Allocations
!
ALLOCATE( ynamet(jpl) )
!
!* Open the file containing the list of the names of the files
! to be processed.
!
OPEN(UNIT=1,FILE='list_files_DL',FORM='FORMATTED')
!
DO jl = 1,jpl
  READ(1,*) ynamet(jl)
END DO
CLOSE(1)
!
!                *******************************
!                *** Process the daily files ***
!                *******************************
!
! Note that these files are direct access files
!
!* Find out the number of DIFFERENT fields 
! 
ALLOCATE( zfield4(jpi,jpj) )
!
eof = 0
ios = 0
irecl = 4*jpi
OPEN(UNIT=1,FILE=ynamet(1),FORM='UNFORMATTED',IOSTAT=ios,  		&
  ACCESS='DIRECT',RECL=irecl)
IF ( ios/=0 ) THEN
    PRINT*,' Error opening file'
    STOP
ELSE
!
! .. Read first field
  irec = 1
  READ(1,REC=irec,IOSTAT=eof) yword0, jpif, jpjf
!
! .. One never knows...
  IF ( jpif/=jpi ) THEN
      PRINT*,' Inconsistency between TRIP output fields dimensions :' 
      PRINT*,'   - specified in ''post_month_river'' script: ', jpi
      PRINT*,'   - read in TRIP diagnostic file: ', jpif
  ENDIF
  IF ( jpjf/=jpj ) THEN
      PRINT*,' Inconsistency between TRIP output fields dimensions :'
      PRINT*,'   - specified in ''post_month_river'' script: ', jpj
      PRINT*,'   - read in TRIP diagnostic file: ', jpjf
  ENDIF
!
  jf = 0
  ioffset = 0 
  DO jj=1,jpj
    irec = ioffset+jj+1
    READ(1,REC=irec,IOSTAT=eof) zfield4(:,jj)
  END DO
  DO WHILE ( eof==0 .AND. .NOT.yword==yword0 )
    ioffset = ioffset+jpj+1
    irec = ioffset+1
    READ(1,REC=irec,IOSTAT=eof) yword, jpif, jpjf
    DO jj=1,jpj
      irec = ioffset+jj+1
      READ(1,REC=irec,IOSTAT=eof) zfield4(:,jj) 
    END DO
    jf = jf + 1
  END DO
  IF ( eof==0 ) THEN
      jpft = jf
      PRINT*
      PRINT*,'***  R I V E R   R O U T I N G  ***'
      PRINT*,'     Number of fields =', jpft
  ELSE
    PRINT*,'  River routing postpro: reached end of file. ',		&
      'No periodicity was found...'
    jpft=1
  ENDIF
  CLOSE(1)
ENDIF
!
!* Field allocations
!
ALLOCATE( zfieldt(jpi,jpj,jpft) )
zfieldt(:,:,:) = 0.
ALLOCATE( ywordt(jpft) )
!
!* Open output files
!
! .. open daily time series monthly file
OPEN(UNIT=2,FILE=TRIM(yfnametd),FORM='UNFORMATTED')
!
! .. open monthly averaged file
OPEN(UNIT=3,FILE=TRIM(yfnametm),FORM='UNFORMATTED')
!
!* Open all quoted files 
!
jd = 0
DO jl = 1,jpl
  eof = 0
  ios = 0
  OPEN(UNIT=1,FILE=ynamet(jl),FORM='UNFORMATTED',IOSTAT=ios,  		&
    ACCESS='DIRECT',RECL=irecl)
  IF ( ios/=0 ) THEN
      PRINT*,' Error opening file'
      STOP
  ELSE
    ioffset = 0
    DO WHILE ( eof==0 )
      DO jf = 1,jpft
        irec = ioffset+1
        READ(1,REC=irec,IOSTAT=eof) yword, jpif, jpjf
        DO jj=1,jpj
          irec = ioffset+jj+1
          READ(1,REC=irec,IOSTAT=eof) zfield4(:,jj) 
        END DO
        IF ( jl==1 .AND. jd==0 ) THEN
            ywordt(jf) = yword
            PRINT*,'    FIELD = ',yword
        ENDIF
        IF ( eof==0 ) THEN
! .. Print to daily file
            IF ( yword=='TORUNOFF' ) THEN 
                WRITE(2) yword
                WRITE(2) zfield4(:,:)
            ENDIF
!
! .. Accumulate to compute monthly averages
            zfieldt(:,:,jf) = zfieldt(:,:,jf)+zfield4(:,:)
        ENDIF
        ioffset = ioffset+jpj+1
      END DO
      IF ( eof==0 ) jd = jd+1
    END DO 
    PRINT*,'    FILE = ',TRIM( ynamet(jl) ),' : nday=', jd
  ENDIF
END DO
!
!* Compute average (finally!)
!
zfieldt(:,:,:) = zfieldt(:,:,:) / FLOAT(jd)
!
!* Write to monthly averaged diagnostics file
!
DO jf = 1,jpft
  ytygri = '1x1TTRP'
  WRITE(3) ywordt(jf),ytygri,ydummy,ydummy 
  WRITE(3) zfieldt(:,:,jf)
END DO
CLOSE(1)
CLOSE(2)
CLOSE(3)
!
PRINT*,'        *************************************************'
PRINT*,'        *** END OF RIVER ROUTING MODEL POSTPROCESSING ***'
PRINT*,'        *************************************************'
PRINT*

END
EOF

$FRT_NAME -c $F90FLAGS postriv.f90
$LOADER $OPTSLDR -o postriv postriv.o $XRD $EMOS
mv postriv $TARGET
rm -f postriv.o postriv.f90 i.postriv.L postriv.lst
