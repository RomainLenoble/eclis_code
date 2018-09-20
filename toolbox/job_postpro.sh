#!/bin/bash
[ $# -eq 0 ] && $0 -h  && exit

RUNMAIL=
EXPID= #CNRM-ESM2-1_hist-1950HC_r2i1p1f2
MIP= #AerChemMIP
user=$(whoami)         
from_hendrix=0          
NCRCAT=1                
LSAVEORIGINALS=1        
                        
PATTERNS=".*"           
DontSaveList=""         # a file containing a list of erroneous files that shouldn't be saved
QC_is_blocking=1        
DONT_SEND=0

while getopts m:e:M:u:a:c:s:p:b:l:n:hxz opt
do
    case  $opt in
	m) RUNMAIL=$OPTARG ;;
	e) EXPID=$OPTARG; [ ${OPTARG:0:1} = "-" ] && echo "EXP cannot begin with '-'" && exit ;;
	M) MIP=$OPTARG ;;
	u) user=$OPTARG ; [ ${OPTARG:0:1} = "-" ] && echo "USER cannot begin with '-'" && exit;;
	a) from_hendrix=$OPTARG ;;
	c) NCRCAT=$OPTARG ;;
	s) LSAVEORIGINALS=$OPTARG; [ ${OPTARG:0:1} = "-" ] && echo "VERSION cannot begin with '-'" && exit ;;
	p) PATTERNS=$OPTARG; [ ${OPTARG:0:1} = "-" ] && echo "PATTERNS cannot begin with '-'" && exit ;;
	b) QC_is_blocking=$OPTARG ;;
	l) DontSaveList=$OPTARG ;;
	n) DONT_SEND=$OPTARG ;;
	x) setx="set -x" ;;
	h) echo -e "
$0 : pour re-traiter des données par assemble_and_QC, pour un peu tous les cas

Les données d'entrée sont supposées être sur hendrix ou sur scratch,
à un emplacement conventionnel (déductible du nom d'expérience), et
seront archivées sur hendrix à l'emplacement conventionnel
Néanmoins : quand les données sont prises d'hendrix, on ne les écrase pas (on écrit 
les données retraitées dans un répertoire frère : output_postprocessed)

Un 'user' peut post-traiter les données d'un autre 'user' (mais dans le
cas de données sur scratch, ca ne marche que s'il demande
l'assemblage).  Ca change bien sûr la partie 'user' du répertoire de
destination 

Usage : $(basename $0) 
Obligatoires :
\t-e EXPID         expé à traiter
\t-M MIP           e.g. DAMIP, DECK
\t-m MAIL          pour envoyer le compte-rendu         

Optionnels :
\t-u USER          Celui qui à fait l'expé - inutile si c'est vous
\t-a from_archive  Faut-il aller chercher les données sur hendrix (0/1) (defaut 0)
\t-c NCRCAT        Faut-il assembler les données (0/1) (defaut : 1); ne sert que si a=0
\t-s SAVE_ORIGINALS  Faut-il sauver sur hendrix une copie des données assemblées avant post-pro
\t-p PATTERNS      regexp de filtre sur les données, quand on les récupère d'hendrix (defaut='.*')

Pour experts :
\t-b QC_is_blocking Faut-il s'arrêter si PrePARE ou Nctime signalent un erreur (defaut=1)
\t-n No_SEND      Faut-il supprimer la sauvegarde des données post-traitées, pour tests (defaut=0)
\t-l DontSaveList Fichier listant des fichiers à ne pas sauver
\t-x              Pour forcer un echo des commandes (set -x)
" ; exit ;;
	*) echo "option $opt is unknown" ; exit 10 ;;
    esac
done

$setx

[ -z $RUNMAIL ] && echo "Argument '-m MAIL' is mandatory" && exit 
[ -z $EXPID ] && echo "Argument '-e EXPID' is mandatory" && exit 
[ -z $MIP ] && echo "Argument '-M MIP' is mandatory" && exit 
[ "$DontSaveList" ] && [ ! -f $DontSaveList ] && echo "Cannot find $DontSaveList" && exit

#user=michou

################################################################
# No need to change anything below that line, usually
################################################################

#IOXOUTARCH is the input dir if from_hendrix=1; and ouput_dir if from_hendrix=0
IOXOUTARCH=/home/${user}/CMIP6/${MIP}/${EXPID}/iox/output 

here=$(cd $(dirname $0); pwd)
NCTIME="CFsubhr_frequency=30 /scratch/CMIP6/V2/externals/nctime-4.5/nctime_wrapper.sh"
PREPARE=/scratch/CMIP6/V2/externals/prepare/do_prepare.sh
#PNQC=$here/pnqc.sh  # For now, pnqc do not scale


if [ $user = $(whoami) ] ; then
    # Use actual relance dir for listings
    eval RELDIR=~${user}/relances/CMIP6/${MIP}/${EXPID}
else
    # Create a dedicated dir for listings and (if requested) assembled data
    RELDIR=/scratch/utmp/$(whoami)/postpros/CMIP6/$MIP/$EXPID ;
    mkdir -p $RELDIR $RELDIR/listings
fi
echo "Listings will be available in directory $RELDIR/listings"


if [ $from_hendrix -eq 0 ] ; then
    # if data are still stored on /scratch, compute and set input dir name
    IOXKEEPDIR=/scratch/work/${user}/outputs/CMIP6/${MIP}/${EXPID}
    # Set a working dir name if data dir belongs to another user
    if [ $user != $(whoami) ] ; then
	# Cannot use default DATADIR, which we do not own
	DATADIR=$RELDIR/assembled
	if [ $NCRCAT -eq 0 ] && [ ! -d $DATADIR ] ; then 
	    echo "When processing data on scratch owned by another user, must yet have NCRCAT=1 " && exit 1
	fi
    fi
fi

if [ $from_hendrix -ne 0 ] || [ $user != $(whoami) ] ; then
    # data are taken from hendrix or default hendrix output dir belongs to another user ->
    # want to set explicitly an output dir which is not the input dir
    ALTOUTARCH=/home/$(whoami)/CMIP6/${MIP}/${EXPID}/iox/output_postprocessed
fi

jobout=${RELDIR}/listings/assemble_and_QC_postpro.out.%A

export EXPID RUNMAIL PATTERNS NCTIME PREPARE PNQC IOXOUTARCH RELDIR ALTOUTARCH DATADIR QC_is_blocking IOXKEEPDIR DontSaveList
sbatch -N 1 -J ${EXPID}_postpro --out=$jobout $here/assemble_and_QC.sh $NCRCAT $DONT_SEND 0 $LSAVEORIGINALS
