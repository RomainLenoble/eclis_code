#!/bin/ksh
#
# Update oasis namelist according to YEAR and MONTH to run NDAY
#
namelist=$1
YEAR=$2
MONTH=$3
DAY=$4
NDAY=$5
FRCPL=$6
NPROC_ARP=$7
NPROC_LSM=$8
NPROC_OCE=$9
shift
NPROC_ICE=${9:-0}
shift
NPROC_RIV=${9:-0}
shift
NPROC_NIS=${9:-0}
shift
NPROC_IOS=${9:-0}
shift
LSFXCPL=${9:-0}
shift
OFILES=${*:-0}  # Just to guess what is the name 
#
RUNTIME=$(( $NDAY * 86400 ))
#
#
#
# Fonction qui change un parametre en namcouple
# pattern = nom de la variable a modifier
# value = valeur voulue
# record = numero de la ligne de la variable que l'on veut modifier 
#   car pour certains champs il y a plusieurs lignes
#
change_entry () {
awk -v pattern=$1 -v value="$2" -v record=$3 \
            'BEGIN {found=0} \
             {if ($1 != "#" && found == record ) { printf("  %s\n",value) ; found=0 } \
              else printf("%s\n",$0) ;
              if ($1 == pattern) {found=1} \
              else 
                if ( found > 0 && $1 != "#" ) {found+=1} \
              ; \
              }' $4 > entry.tmp
   mv entry.tmp $4 ; }
#
#echo $YEAR$MONTH$DAY $namelist ${NPROC_ARP} ${NPROC_OPA} 
change_entry \$INIDATE $YEAR$MONTH$DAY 1 $namelist
change_entry \$RUNTIME $RUNTIME 1 $namelist

numprocs=0
if [ $NPROC_ARP -ne 0 ] ; then 
    sed -e "s/_nproc_arp_.*/$NPROC_ARP $NPROC_ARP/" $namelist > tmp.nam # Useless from MCT version of Oasis 
    labelarp=arpege && arp99=99
    [ $LSFXCPL -eq 1 ] && labelarp=surfex
    numprocs=$(( numprocs + 1 ))
else sed "/_nproc_arp_/d" $namelist > tmp.nam ; fi
mv tmp.nam $namelist

# Inspecting the namelist for name of Nemo (because of Nemo Med habits, and change with MCT)
nemo=$(grep -E "(opa|nemo|ocean).* 99" $namelist | sed -r -e 's/.* ((opa|nemo|ocean)[^ ]*) .*/\1/')
nemo=${nemo:-ocean}
if [ $NPROC_OCE -ne 0 ] ; then 
    sed -e "s/_nproc_opa_.*/$NPROC_OCE $NPROC_OCE/" $namelist > tmp.nam
    labeloce=$nemo && oce99=99
    numprocs=$(( numprocs + 1 ))
else sed "/_nproc_oce_/d" $namelist > tmp.nam ; fi
mv tmp.nam $namelist

if [ $NPROC_LSM -ne 0 ] ; then 
    sed -e "s/_nproc_lsm_.*/$NPROC_LSM $NPROC_LSM/" $namelist > tmp.nam
    labellsm=surfex && lsm99=99
    numprocs=$(( numprocs + 1 ))
else sed "/_nproc_lsm_/d" $namelist > tmp.nam ; fi
mv tmp.nam $namelist

if [ $NPROC_ICE -ne 0 ] ; then 
    sed -e "s/_nproc_ice_.*/$NPROC_ICE $NPROC_ICE/" $namelist > tmp.nam
    labelice=gelato && ice99=99
    numprocs=$(( numprocs + 1 ))
else sed "/_nproc_ice_/d" $namelist > tmp.nam ; fi
mv tmp.nam $namelist

if [ $NPROC_RIV -ne 0 ] ; then 
    sed -e "s/_nproc_riv_.*/$NPROC_RIV $NPROC_RIV/" $namelist > tmp.nam
    labelriv=trip && riv99=99
    numprocs=$(( numprocs + 1 ))
else sed "/_nproc_riv_/d" $namelist > tmp.nam ; fi
mv tmp.nam $namelist

if [ $NPROC_NIS -ne 0 ] ; then 
    sed -e "s/_nproc_nis_\(.*\)/$NPROC_NIS $NPROC_NIS/" $namelist > tmp.nam
    labelnis=${NISCPLNAME:-grisli} && nis99=99
    numprocs=$(( numprocs + 1 ))
else sed  "/_nproc_nis_/d" $namelist > tmp.nam ; fi
mv tmp.nam $namelist

if [ $NPROC_IOS -ne 0 ] ; then 
    sed -e "s/_nproc_ios_.*/$NPROC_IOS 0/" $namelist > tmp.nam
    labelios=ionemo && ios99=99
    [[ "$OFILES" == *xiosdef.xml* ]] && labelios=xios.x
    numprocs=$(( numprocs + 1 ))
else sed "/_nproc_ios_/d" $namelist > tmp.nam ; fi
mv tmp.nam $namelist

change_entry \$NBMODEL "$numprocs $labelarp $labellsm $labeloce $labelice $labelriv $labelnis $labelios $arp99 $lsm99 $oce99 $ice99 $riv99 $nis99 $ios99 " 1 $namelist


