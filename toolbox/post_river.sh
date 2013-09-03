#!/bin/ksh
### #######################################################################
###    Creation de fichiers mensuels de diagnostics journaliers de modele
###  de routage de fleuves.
###    Principe : on conserve, par mois :
###     - un fichier de debit moyen mensuel de fleuves
###     - un fichier de debits journaliers
###    David Salas - 12/06/01
###    A. Voldoire - 15/06/07 Adapted for NEC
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
VEL0=$3                # river velocity code (ex. 0.5 m/s -->> 05)
HOM_TOOL=$4            # path to find some tools
#
ln -sf $HOM_TOOL/post_river post_river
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
./post_river < input || { exit 1 ; }
#
