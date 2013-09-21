#!/bin/ksh
#
# Update OPA namelist according to YEAR and MONTH to run NDAY
#   08/2001 : AV debug RUNTIME in case of changing NFRCPL
#
namelist=$1
YEAR=$2
MONTH=$3
DAY=$4
NDAY=$5
FRCPL=$6
NPROC_ARP=$7
NPROC_OPA=$8
NPROC_IOS=${9:-0}
shift
NPROC_NIS=${9:-0}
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
change_entry \$CHANNEL "${NPROC_ARP} ${NPROC_ARP}" 2 $namelist
change_entry \$CHANNEL "${NPROC_OPA} ${NPROC_OPA}" 3 $namelist
# Inspecting the namelist for name of Nemo (because of Nemo Med habits)
nemo=$(grep "arpege *opa" $namelist | awk '{print $3}')
numprocs=$(( 3 + NPROC_IOS + NPROC_NIS ))
[ ${NPROC_IOS} -gt 0 ] && labelios=ionemo && ios99=99
[ ${NPROC_NIS} -gt 0 ] && labelnis=nis && nis99=99
change_entry \$NBMODEL "$numprocs arpege $nemo $labelios trip $labelnis 99 99  $ios99 99 $nis99" 1 $namelist

if [ $NPROC_IOS -ne 0 ] ; then sed -e "s/_nproc_ios_.*/$NPROC_IOS 0/" $namelist > tmp.nam
else sed "/_nproc_ios_/d" $namelist > tmp.nam ; fi
mv tmp.nam $namelist
if [ $NPROC_NIS -ne 0 ] ; then sed -e "s/_nproc_nis_(.*)/$NPROC_NIS \1/" $namelist > tmp.nam
else sed  "/_nproc_nis_/d" $namelist > tmp.nam ; fi
mv tmp.nam $namelist


