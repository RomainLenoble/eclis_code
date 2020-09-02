#!/usr/bin/env bash
[ $# -eq 0 ] && $0 -h  && exit

here=$(cd $(dirname $0); pwd)
bn=$(basename $0)

RUNMAIL=
EXPID= #CNRM-ESM2-1_hist-1950HC_r2i1p1f2
MIP= #AerChemMIP
user=$(whoami)
from_hendrix=0
NCRCAT=1
CARRY_ON=0
do_QC=1
if [[ $(uname -n) == belenos* || $(uname -n) == taranis* ]] ; then
  NCTIME="CFsubhr_frequency=30 /home/gmgec/mrgu/rigoudyg/tools/nctime-4.6.4/nctime_wrapper.sh"
  PREPARE="/home/gmgec/mrgu/rigoudyg/tools/prepare/do_prepare.sh"
else
  NCTIME="CFsubhr_frequency=30 /scratch/CMIP6/V2/externals/nctime-4.5/nctime_wrapper.s"
  PREPARE="/scratch/CMIP6/V2/externals/prepare/do_prepare_V2.sh"
fi
PNQC="$here/pnqc.sh"   # For now, pnqc do not scale
do_nctime=1
do_prepare=1
do_pnqc=0
BEGIN_DATE=""
END_DATE=""

LSAVEORIGINALS=1

GROUP=CMIP6
PROJECT="default"
PATTERNS=".*nc"
DontSaveList=""         # a file containing a list of erroneous files that shouldn't be saved
QC_is_blocking=1
DONT_SEND=0
ONLY_MAKE_TRANSFER=0
EXCLUDED_FILES=""
BEGIN_DATE=""
END_DATE=""

while getopts m:e:M:u:H:F:a:c:C:iQ:s:p:b:l:n:o:j:hxz:g:G:r:s:X:N:P:q:B:E:T opt
do
    case  $opt in
	m) RUNMAIL=$OPTARG ;;
	e) EXPID=$OPTARG; [ ${OPTARG:0:1} = "-" ] && echo "EXP cannot begin with '-'" && exit ;;
	M) MIP=$OPTARG ;;
	g) GROUP=$OPTARG ;;
  G) PROJECT=$OPTARG ;;
	u) user=$OPTARG ; [ ${OPTARG:0:1} = "-" ] && echo "USER cannot begin with '-'" && exit ;;
	H) huser=$OPTARG ;;
	F) FTUSER=$OPTARG ;;
	a) from_hendrix=$OPTARG ;;
	c) NCRCAT=$OPTARG ;;
	C) CARRY_ON=$OPTARG ;;
	Q) do_QC=$OPTARG ;;
  N) do_nctime=$OPTARG ;;
  P) do_prepare=$OPTARG ;;
  q) do_pnqc=$OPTARG ;;
	i) setdatadir=yes ;;
	s) LSAVEORIGINALS=$OPTARG; [ ${OPTARG:0:1} = "-" ] && echo "VERSION cannot begin with '-'" && exit ;;
	z) MAXSIZE=$OPTARG ;;
	p) PATTERNS=$OPTARG; [ ${OPTARG:0:1} = "-" ] && echo "PATTERNS cannot begin with '-'" && exit ;;
  B) BEGIN_DATE=$OPTARG ;;
  E) END_DATE=$OPTARG ;;
	b) QC_is_blocking=$OPTARG ;;
	l) DontSaveList=$OPTARG ;;
	n) DONT_SEND=$OPTARG ;;
	o) OTHER_SETTINGS=$OPTARG ;;
	j) JOB_SETTINGS=$OPTARG ;;
	r) here=$OPTARG ;;
  T) ONLY_MAKE_TRANSFER=1 ;;
	x) setx="set -x" ;;
	X) EXCLUDED_FILES=$OPTARG ;;
	h) echo -e "
$bn : pour re-traiter des données par assemble_and_QC, pour un peu tous les cas

Les données d'entrée sont supposées être sur hendrix ou sur scratch,
à un emplacement conventionnel (déductible du nom d'expérience), et
seront archivées sur hendrix à l'emplacement conventionnel
Néanmoins : quand les données sont prises d'hendrix, on ne les écrase pas (on écrit
 les données retraitées dans un répertoire frère : output_postprocessed)
Et aussi : on peut désigner explicitement le répertoire des données d'entrée en
 exportant la variable IOXKEEPDIR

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
\t-H USER_HENDRIX  Quel user cible sur hendrix (par défaut : idem -u USER)
\t-F USER_FTPUT    Quel user utiliser pour FTPUT (par défaut : idem -u USER)
\t-g GROUP         Pour simus non CMIP6 : champ GROUP d'Eclis (ça rend le MIP optionnel)
\t-G PROJECT       Pour spécifier le projet auquel se rattache la simulation (ex ALADIN), defaut default
\t-a from_archive  Faut-il aller chercher les données sur hendrix (0/1) (defaut 0)
\t-c NCRCAT        Faut-il assembler les données (0/1) (defaut : 1); ne sert que si a=0
\t-C CARRY_ON      Faut-il poursuivre un assemblage pas terminé (0/1) (defaut : 0)
\t-T ONLY_MAKE_TRANSFER Désactive l'assemblage, le post-traitement, le contrôle qualité et la sauvegarde des fichiers
                        originaux). A n'utiliser que quand les fichiers finaux ont déjà été produits.
\t-i               simu purement Incrémentale, assemblage sans objet
\t-Q doQC          Faut-il activer le contrôle qualité par nctime et Prepare (default=1)
\t-N do_nctime     Faut-il activer NCTIME (defaut, oui et utilisation du NCTIME sur /scratch/CMIP6/V2) ?
                   Possibilité de spécifier une autre chemin pour NCTIME.
                   Désactivation via 0 ou \"\"
\t-P do_prepare    Faut-il activer PrePARE (defaut, oui et utilisation du PrePARE sur /scratch/CMIP6/V2) ?
                   Possibilité de spécifier une autre chemin pour PrePARE.
                   Désactivation via 0 ou \"\"
\t-q do_pnqc       Faut-il activer PNQC (defaut, oui et utilisation du PNQC sur disponible dans Eclis) ?
                   Possibilité de spécifier une autre chemin pour PNQC.
                   Désactivation vi 0 ou \"\"
\t-s SAVE_ORIGINALS  Faut-il sauver sur hendrix une copie des données assemblées avant post-pro (defaut=1)
\t-p PATTERNS      regexp de filtre sur les données, quand on les récupère d'hendrix (defaut='.*')
\t-B BEGIN_DATE    Faut-il commencer le traitement des fichiers à une date particulière (défaut non via \"\") ?
\t-E END_DATE      Faut-il finir le traitement des fichiers à une date particulière (défaut non via \"\") ?
\t-z MAXSIZE       si pas de fichier splitfreqs.dat alors est la taille maximale des fichiers
\t-o OTHER_SETTINGS commandes shell additionnelles pour transmettre des variables
\t                    d'environnement au script appelé (assemble_and_QC.sh). Example :
\t                    -o 'export nctime_maxproc=10; export maxproc=20; export LFIX_STDNAMES=0; export UPOSTPRO=....'
\t-j JOB_SETTINGS  Pour passer des arguments additionnels liés au job (e.g. export MEM_AQC=250gb par exemple)
\t-B BEGIN_DATE    Date à partir de laquelle le post-traitement doit être fait (format YYYY[MM[DD]])
\t-E END_DATE      Date jusqu'à laquelle le post-traitement doit être fait (format YYYY[MM[DD]])

Pour experts :
\t-b QC_is_blocking Faut-il s'arrêter si PrePARE ou Nctime signalent un erreur (defaut=1)
\t-n No_SEND      Faut-il supprimer la sauvegarde des données post-traitées, pour tests (defaut=0)
\t-l DontSaveList Fichier listant des fichiers à ne pas sauver
\t-r REF_DIR      Répertoire où trouver les scripts auxilliaires PNQC.sh et assemble_and_QC.sh
\t                  (par défaut : même répertoire que le présent script)
\t-x              Pour forcer un echo des commandes (set -x)
\t-X              Pour indiquer un fichier contenant les pattern des fichiers devant être exclus pour PREPARE et NCTIME.
" ; exit ;;
	*) echo "option $opt is unknown" ; exit 10 ;;
    esac
done

$setx

[ -z $RUNMAIL ] && echo "Argument '-m MAIL' is mandatory" && exit
[ -z $EXPID ] && echo "Argument '-e EXPID' is mandatory" && exit
[ -z "${GROUP}${MIP}" ] && echo "Argument '-M MIP' or '-g GROUP' is mandatory" && exit
[ "$DontSaveList" ] && [ ! -f $DontSaveList ] && echo "Cannot find $DontSaveList" && exit
[ -z $huser ] && huser=$user


################################################################
# Load the correct python version
################################################################
[[ $(uname -n) == beaufix* ]] && module load python/2.7.5-2 2>/dev/null
[[ $(uname -n) == prolix*  ]] && module load python/2.7.5   2>/dev/null
[[ $(uname -n) == belenos* || $(uname -n) == taranis* ]] && module load python/2.7.17   2>/dev/null


################################################################
# No need to change anything below that line, usually
################################################################
if [[ $ONLY_MAKE_TRANSFER -eq 1 ]] ; then
  do_QC=0
  do_nctime=0
  do_prepare=0
  do_pnqc=0
  NCRCAT=0
  LSAVEORIGINALS=0
fi


#IOXOUTARCH is the input dir if from_hendrix=1; and ouput_dir if from_hendrix=0
IOXOUTARCH=/home/${user}/$GROUP/${MIP}/${EXPID}/iox/output

if [[ ! $do_QC -eq 1 ]] ; then
  do_nctime=0
  do_prepare=0
  do_pnqc=0
fi
if [[ -a $do_nctime ]] ; then
  NCTIME=$do_nctime
elif [[ ! $do_nctime -eq 1 ]] || [[ -z $do_nctime ]] ; then
  NCTIME=""
fi
if [[ -a $do_prepare ]] ; then
  PREPARE=$do_prepare
elif [[ ! $do_prepare -eq 1 ]] || [[ -z $do_prepare ]] ; then
  PREPARE=""
fi
if [[ -a $do_pnqc ]] ; then
  PNQC=$do_pnqc
elif [[ ! $do_pnqc -eq 1 ]] || [[ -z $do_pnqc ]] ; then
  PNQC=""
fi

eval CONFDIR=~${user}/relances/$GROUP/${MIP}/${EXPID}
if [ $user = $(whoami) ] ; then
    # Use actual relance dir for listings
    RELDIR=$CONFDIR
else
    # Create a dedicated dir for listings and (if requested) assembled data
    RELDIR=/scratch/work/$(whoami)/postpros/$GROUP/$MIP/$EXPID ;
    mkdir -p $RELDIR $RELDIR/listings
fi
echo "Listings will be available in directory $RELDIR/listings"


if [ $from_hendrix -eq 0 ] ; then
    # if data are still stored on /scratch, compute and set input dir name
    if [ $NCRCAT -eq 0 ] && [ "$user" = "$(whoami)" ]; then
        input_dir=${IOXKEEPDIR:-/scratch/work/${user}/$GROUP/${MIP}/${EXPID}/outputs/assembled}
    else
        input_dir=${IOXKEEPDIR:-/scratch/work/${user}/$GROUP/${MIP}/${EXPID}/outputs}
    fi    # Set a working dir name if data dir belongs to another user
    if [ $user != $(whoami) ] ; then
	# Cannot use default DATADIR, which we do not own
	DATADIR=${DATADIR:-/scratch/work/$(whoami)/$GROUP/${MIP}/${EXPID}/outputs/assembled}
	if [ $NCRCAT -eq 0 ] && [ ! -d $DATADIR ] ; then
	    echo "When processing data on scratch owned by another user, must yet have NCRCAT=1 " && exit 1
	fi
    fi
else
  DATADIR=${DATADIR:-/scratch/work/$(whoami)/$GROUP/${MIP}/${EXPID}/outputs/assembled}
  input_dir=$IOXOUTARCH
fi

if [ $from_hendrix -ne 0 ] || [ $user != $(whoami) ] ; then
    # data are taken from hendrix or default hendrix output dir belongs to another user ->
    # want to set explicitly an output dir which is not the input dir
    ALTOUTARCH=/home/$(whoami)/$GROUP/${MIP}/${EXPID}/iox/output_postprocessed
fi
SPLIT_FREQ=${CONFDIR}/splitfreqs.dat
if [ ! -f $SPLIT_FREQ ] ; then
  MAXSIZECONF=$(grep ASSEMBLE_MAXSIZE $CONFDIR/*conf)
  SPLIT_FREQ=${MAXSIZECONF%%#*}
  SPLIT_FREQ=${SPLIT_FREQ##A*=}
fi
SPLIT_FREQ=${MAXSIZE:-$SPLIT_FREQ}
echo $SPLIT_FREQ
jobout=${RELDIR}/listings/assemble_and_QC_postpro.out.%A
if [[ -f $jobout ]] ; then
  rm -f $jobout
fi
export jobout
[ "$setdatadir" = "yes" ] && DATADIR=$IOXKEEPDIR
eval $OTHER_SETTINGS
eval $JOB_SETTINGS
if [[ $ONLY_MAKE_TRANSFER -eq 1 ]] ; then
  UPOSTPRO=""
  PRE_UPOSTPRO=""
fi
[ "$setx" = "set -x" ] && verbose=1 || verbose=0

if [ $from_hendrix -ne 0 ] || [ $user != $(whoami) ] ; then
  output_dir=$ALTOUTARCH
else
  output_dir=$IOXOUTARCH
fi

python $here/assemble_and_QC.py --must_ncrcat="$NCRCAT" --DONT_SEND="$DONT_SEND" --carry_on_ncrcat="$CARRY_ON" \
                                --archive_user="$huser" --begin_date="$BEGIN_DATE" --end_date="$END_DATE" \
                                -- EXPID="$EXPID" --RUNMAIL="$RUNMAIL" --patterns="$PATTERNS" --NCTIME="$NCTIME" \
                                --PrePARE="$PREPARE" --PNQC="$PNQC" --output_dir="$output_dir" --RELDIR="$RELDIR" \
                                --GROUP="$GROUP/$MIP" --DATADIR="$DATADIR" \
                                --QC_is_blocking="$QC_is_blocking" --input_dir="$input_dir" \
                                --DONT_SAVE_LIST="$DontSaveList" --ftserv_user="$FTUSER" --split_freq="$SPLIT_FREQ" \
                                --PROJECT="$PROJECT" --OUTPUTLOG=$jobout \
                                --LSAVEORIGINALS="$LSAVEORIGINALS" --verbose="$verbose" >> $jobout 2>&1
