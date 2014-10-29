#!/bin/ksh
### #######################################################################
###    Creation de fichiers mensuels de diagnostics journaliers de modele
###  de routage de fleuves.
###    Principe : on conserve, par mois :
###     - un fichier de debit moyen mensuel de fleuves
###     - un fichier de debits journaliers
###    David Salas - 12/06/01
###    A. Voldoire - 15/06/07 Adapted for NEC
###    S. Sénési   - adapt interface to ECLIS : 
##        * only three input arguments : EXPID, YYMM, DATEF
##        * echo the list of files to save
##        * clean other files
### #######################################################################
#
#  usage: post_month_river <EXPID> <yyyymm> <vel0> <tool_path>
#
#  needs a file containing the names of the datafiles to process :
#       - list_files_DL
#
##
##--- Get input arguments
##
EXPID=$1               # experience name
MDATE=$2               # yyyymm date
DATEF=$3
VEL0=${4:-'05'}        # river velocity code (ex. 0.5 m/s -->> 05)
HOM_TOOL=$(dirname $0) # path to find some tools
#
ln -sf $HOM_TOOL/post_river post_river
echo DL.${VEL0}.${DATEF}.out > list_files_DL

#
##
##--- Parameters
##
#
# field to read dimensions : field(jpi,jpj)
#
JPI=360
JPJ=180
cat << EOF > input
$JPI
$JPJ
$EXPID.MO.$VEL0.$MDATE
$EXPID.DA.$VEL0.$MDATE
EOF
#
# And now... Run the program!!
export MPIPROGINF=OFF
export F_PROGINF=NO
export F_FILEINF=NO
$(dirname $0)/post_river < input > post_river.out 2>&1 || { cat post_river.out && exit 1 ; }
#
rm -f DL.${VEL0}.${DATEF}.out list_files_DL
# Echo output filenames only if they exists (for 1-day long runs, they don't  
if [ -f ${EXPID}.MO.${VEL0}.${YYMMDATE} ] ; then 
    echo ${EXPID}.DA.${VEL0}.${YYMMDATE}  ${EXPID}.MO.${VEL0}.${YYMMDATE} 
fi
