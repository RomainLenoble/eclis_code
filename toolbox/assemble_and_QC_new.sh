#!/bin/bash

# Assembly, post-pro, quality control and output archival at end of a CNRM-CM CMIP6 simulation

# Peut etre utilisé en fin de simu, ou ultérieurement depuis données sur scratch, ou sur
# données sur hendrix qu'il rapatrie par ftget depuis le répertoire IOXOUTARCH

# Ce dernier cas est piloté par la condition IOXKEEPDIR="" et permet de spécifier par
# PATTERNS une liste de regexp restreignant les données qu'on veut rapatrier. Par ailleurs,
# on  peut alors itérer le lancement pour finir le rapatriement des données

# Si demandé, fait d'abord l'assemblage des fichiers présents, dans un répertoire assembled,
# et travaille ensuite sur ce répertoire. (pas applicable au cas où on récupère les données depuis
# hendrix)

# Force une sauvegarde des fichiers vers IOXOUTARCH/../output_originals si :
#  - on ne travaille pas avec des fichiers rapatriés d'hendrix
#  - et on travaille sur des fichiers assemblés (détecté par MUST_NCRCAT=1 ou DATADIR=*/assembled)
#  - et LSAVEORIGINALS (arg#4) n'a pas été explicitement mis à 0
#  - et il n'y a pas dans le répertoire IOXKEEPDIR de fichier témoin 'originals_were_saved',
# (cette dernière condition permet de ne pas sauver de multiples fois les originaux)

# Comme la sauvegarde décrite ci-dessus n'est pas active quand on rapatrie les inputs d'hendrix, il
# vaut mieux pouvoir mettre les outputs ailleurs que dans IOXOUTARCH; ca se fait alors via ALTOUTARCH
# (et concerne bien sur uniquement les fichiers matchant un des PATTERNS)

# Ensuite, le script enchaine les post-traitements / corrections du script UPOSTPRO, avant de passer
# aux scripts de  QC et à la sauvegarde des output, qu'on peut désactiver en mettant DONT_SEND (arg#2) à 1

# Le script supprime de /scratch les données qu'il a générées (ou en les assemblant, ou en les récupérant
# d'hendrix); ce, sauf si CAN_ERASE_DATADIR est mis 0

# Must have exported environment variables EXPID, RUNMAIL, RELDIR, IOXKEEPDIR, IOXOUTARCH,
# And, if some  QC are wished, must also export values for PREPARE, PNQC, NCTIME
# Can also export DATADIR, as name of local output dir for pre-existing assembled data (default is
# $IOXKEEPDIR/assembled)
# Can export SPLIT_FREQ and UPOSTPRO. If SPLIT_FREQ is not a file, it should be a max size in Mbytes.


# If first arg is 1, will first assemble output files using ncrcat_wrapper.sh
#      Steps after assembling will use DATADIR=IOXKEEPDIR/assembled, except if DATADIR is set in environment
# If second arg is not set to 0, will send file to archive machine.
# If third arg is 1, we assume we are going on assembling files after a first run, which undergoes
#    e.g. a time limit, and so, the 'transpose' and other initial steps of transpose_and_ncrcat.sh
#    are not done
# fourth arg is LSAVEORIGINALS (see above) and defaults to 1

# Can run as batch job or interactively
# Can also export $maxproc , e.g. maxproc=1 for running interactively (default is 40)
# Can also export $nctime_maxproc for setting a distinct value of proc number for nctime

# Summary output is mailed to $RUNMAIL if set, otherwise goes to stdout
# Detailed listings go to $RELDIR/listings/*out (or RELDIR/*out if RELDIR ends with "/listings"):
#        assemble_and_QC.out, nctime_overlap.out, prepare.out, pnqc.out

# Examples for postprocessing data

# (1) if pre-existing assembled data are available @beaufix/prolix:$IOXKEEPDIR/assembled ,
# ==> export IOXKEEPDIR and specify '0 0 0 1' arguments
# example : sbatch --partition=normal64 -N 1 --mem=60gb -J CNRM-CM6-1_ssp245_r7i1p1f2_postpro --out=/home/gmgec/mrgc/stmartin/relances/CMIP6/ScenarioMIP/CNRM-CM6-1_ssp245_r7i1p1f2/listings/assemble_and_QC_postpro.out --time=1440 '--export=EXPID=CNRM-CM6-1_ssp245_r7i1p1f2,RELDIR=/home/gmgec/mrgc/stmartin/relances/CMIP6/ScenarioMIP/CNRM-CM6-1_ssp245_r7i1p1f2,RUNMAIL=david.saint-martin@meteo.fr,IOXOUTARCH=~/CMIP6/ScenarioMIP/CNRM-CM6-1_ssp245_r7i1p1f2/iox/output,IOXKEEPDIR=/scratch/work/stmartin/outputs/CMIP6/ScenarioMIP/CNRM-CM6-1_ssp245_r7i1p1f2' /home/gmgec/mrgu/senesi/eclis/new_dev/toolbox/assemble_and_QC.sh 0 0 0 1

# Note that, in this case, pre-existing assembled data are archived @hendrix:$IOXOUTARCH/../output_originals and the directory $IOXKEEPDIR/assembled is modified (it is the working directory).


# (2) if pre-existing assembled data are not available @beaufix/prolix, but available @hendrix ,
# => don't specify IOXKEEPDIR and specify '0 0 0 1' arguments
# example : sbatch --partition=normal64 -N 1 --mem=60gb -J CNRM-CM6-1_ssp245_r8i1p1f2_postpro --out=/home/gmgec/mrgc/stmartin/relances/CMIP6/ScenarioMIP/CNRM-CM6-1_ssp245_r8i1p1f2/listings/assemble_and_QC_postpro.out --time=1440 '--export=EXPID=CNRM-CM6-1_ssp245_r8i1p1f2,RELDIR=/home/gmgec/mrgc/stmartin/relances/CMIP6/ScenarioMIP/CNRM-CM6-1_ssp245_r8i1p1f2,RUNMAIL=david.saint-martin@meteo.fr,IOXOUTARCH=~/CMIP6/ScenarioMIP/CNRM-CM6-1_ssp245_r8i1p1f2/iox/output' /home/gmgec/mrgu/senesi/eclis/new_dev/toolbox/assemble_and_QC.sh 0 0 0 1

# Note that, in this case, the working directory is /scratch/work/stmartin/postpro~%CMIP6%ScenarioMIP%CNRM-CM6-1_ssp245_r8i1p1f2%iox%output. iti is erased on succesful termination


# (2') Same as (2), but you don't have a copy of original data, so you want to use another output dir on hendrix rather than replacing your orginal data with modified data
# => add ALTOUTARCH=<my_other_dir_on_hendrix>


# (3) if pre-existing assembled data are not available, but yearly data directories still available
# ==> export IOXKEEPDIR and specify '1 0 0 1' arguments
# example : sbatch --partition=normal64 -N 1 --mem=60gb -J CNRM-CM6-1_ssp245_r9i1p1f2_postpro --out=/home/gmgec/mrgc/stmartin/relances/CMIP6/ScenarioMIP/CNRM-CM6-1_ssp245_r9i1p1f2/listings/assemble_and_QC_postpro.out --time=1440 '--export=EXPID=CNRM-CM6-1_ssp245_r9i1p1f2,RELDIR=/home/gmgec/mrgc/stmartin/relances/CMIP6/ScenarioMIP/CNRM-CM6-1_ssp245_r9i1p1f2,RUNMAIL=david.saint-martin@meteo.fr,IOXOUTARCH=~/CMIP6/ScenarioMIP/CNRM-CM6-1_ssp245_r9i1p1f2/iox/output,IOXKEEPDIR=/scratch/work/stmartin/outputs/CMIP6/ScenarioMIP/CNRM-CM6-1_ssp245_r9i1p1f2' /home/gmgec/mrgu/senesi/eclis/new_dev/toolbox/assemble_and_QC.sh 1 0 0 1

# Note that, in this case, the directory $IOXKEEPDIR/assembled will be created (it is the working directory), assembled data will be archived @hendrix:$IOXOUTARCH/../output_originals, and the post-processed data will be availabe on $IOXKEEPDIR/assembled and @hendrix:$IOXOUTARCH/output

# This script has been modified to avoid direct ssh connection between compute and transfer nodes.

# Initialize mtool variables

here=$(cd $(dirname $0); pwd)

TMP_FILE_NAME=$$
export TMP_FILE_NAME

JOB="assemble_and_QC.$TMP_FILE_NAME.job"

read hh mm ss <<< ${ELAPSFRONTAQC//:/ }
if [ ! -z "${mm}" ] ; then  ELAPSFRONTAQC=$(( 10#$hh * 60 +  10#$mm  )) ; fi

read hh mm ss <<< ${ELAPSAQC//:/ }
if [ ! -z "${mm}" ] ; then  ELAPSAQC=$(( 10#$hh * 60 +  10#$mm  )) ; fi

[[ $0 != *slurm* ]] && maxproc=1

maxproc=${maxproc:-40} ; export maxproc
MUST_NCRCAT=${1:-0} # should we assemble data from subdirs before any other task
export MUST_NCRCAT
DONT_SEND=${2:-0} # for the rare case one doesn't want to archive post-processed files
export DONT_SEND
CARRY_ON_NCRCAT=${3:-0}
export CARRY_ON_NCRCAT
LSAVEORIGINALS=${4:-1} # if working with data from local dir, default is to
                       # save a copy after assembling (if any) and before post-pro
export LSAVEORIGINALS
TMP_GENERIC_FTPUT_DIR=${5:-/scratch/mtool/$user/cache/ftspool}
export TMP_GENERIC_FTPUT_DIR
OUTPUTLOG=${6:-"$PWD/assemble_and_QC.$sji"}
export OUTPUTLOG
HDL=${HDL:-"21.14100"}
PATTERNS=${PATTERNS:-'*.nc'}  # filter when getting data from hendrix
echo IOXOUTARCH=$IOXOUTARCH  # hendrix input dir (if IOXKEEPDIR is empty) and default output dir
echo ALTOUTARCH=$ALTOUTARCH # hendrix output dir (optional, default is IOXOUTARCH)
echo IOXKEEPDIR=$IOXKEEPDIR # local dir containing simulation output (can be "" -> get data from IOXOUTARCH)
echo RAZ_DATADIR=${RAZ_DATADIR:=0} # when getting files from hendrix, default is to re-use already dowloaded data
echo UPOSTPRO=${UPOSTPRO:-no}; export UPOSTPRO # Script implementing datafiles post-processing
echo SPLIT_FREQ=${SPLIT_FREQ} # Either a file telling which split duration per (variable,table) or a MAXSIZE (Mbytes)
echo NCTIME=$NCTIME # quality control scripts
echo PREPARE=$PREPARE
echo PNQC=$PNQC
echo QC_is_blocking=${QC_is_blocking:=1} # Change to 0 under your own responsibility
echo PREPARE_EXCLUDED_FILES=${PREPARE_EXCLUDED_FILES:-""} # Files that should be excluded from prepare launch
echo NCTIME_EXCLUDED_FILES=${NCTIME_EXCLUDED_FILES:-$PREPARE_EXCLUDED_FILES} # Files that should be excluded from nctime launch
echo PROJECT=${PROJECT:-"default"} # The project for which the data files are produced

QCMAIL=$RUNMAIL
export QCMAIL
# Avoid next scripts to send a mail
export RUNMAIL=

JOB="assemble_and_QC.$TMP_FILE_NAME.job"

cat >$JOB <<EOJ
# -*- mode: shell-script -*-
#MTOOL autolog
#MTOOL autoclean
#MTOOL setconf files=targets.[this:host]
#MTOOL set jobname=${EXPID}_postpro
#MTOOL set bangline=/bin/bash
#MTOOL set jobtag=[this:jobname]
#MTOOL set use_other_account=no
#MTOOL set elapsfront=${ELAPSFRONT_AQC:-00:10:00}
#MTOOL set memfront=${MEMFRONT_AQC:-100Mb}
#MTOOL set nn=${NN_AQC:-1}
#MTOOL set nprocs=${NPROC_AQC:-1}
#MTOOL set nprocs_per_node=${NNP_AQC:-40}
#MTOOL set ntasks_per_core=${TASKS_PN_AQC:-1}
#MTOOL set elaps=${ELAPS_AQC:-00:10:00}
#MTOOL set mem=${MEM_AQC:-60gb}
#MTOOL set queue=${QUEUE_AQC:-normal64}
#MTOOL set qos=${QOS_AQC:-normal}
EOJ

cat >>$JOB <<'EOJ_job'
#MTOOL common

set -x  # Pour un mode verbeux

function ERROR {
    ERROR_SUBJECT="Issue during final steps of $EXPID"
    ERROR_TEXT="Some steps performed by script assemble_and_QC.sh did not succeed. You must cure that. \n\
Investigate the issue by looking at the two last listings in directory $LISTINGS"
    [ $QCMAIL ] && ( echo -e "$ERROR_TEXT" > filemssg.txt && mail -s "$ERROR_SUBJECT" $QCMAIL < filemssg.txt)
 exit 0
}
trap ERROR 1 2 3 4 5 6 7 8 10 12 13 15 30

[ -z $IOXOUTARCH ] && echo "Cannot work without an IOXOUTARCH" && exit 1

# A trick for the case when this script is launched by sbatch
# if [[ $0 == *slurm_script ]] ; then
#     Path=$(scontrol show job ${SLURM_JOB_ID}|grep -i Command|sed -e 's/Command=//'| awk '{print $1}')
#     here=$(dirname $Path)
# else here=$(cd $(dirname $0); pwd) ; fi
here=$ECLIS/toolbox

sji=${SLURM_JOB_ID}
set -e

if [[ -d $RELDIR/listings ]] ; then LISTINGS=$RELDIR/listings ;
else LISTINGS=$RELDIR ; mkdir -p $LISTINGS ; fi

OUTARCH=${ALTOUTARCH:-$IOXOUTARCH}

TMP_FTPUT_DIR=$TMP_GENERIC_FTPUT_DIR/${EXPID}_$TMP_FILE_NAME
TMP_LISTINGS_FTPUT_DIR=$TMP_FTPUT_DIR/listings

# Create the file which will contain the list of files that should be copied to the archive server
LIST_FTPUT_FILES=$TMP_FTPUT_DIR/list_ftput_files_$TMP_FILE_NAME

########################################################################################
############ From this part, the script must be launched on a transfer node ############
########################################################################################
#MTOOL step id=ftget target=[this:frontend] proftag=cnrm-cm

# Create the temporary directory from which the outputs will be copied to the archive server
if [[ -d $TMP_FTPUT_DIR ]] ; then
    echo "The temporary directory ${TMP_FTPUT_DIR} already exists."
    exit 1
else
    mkdir -p $TMP_FTPUT_DIR
    mkdir $TMP_LISTINGS_FTPUT_DIR
fi

if [ $IOXKEEPDIR ] ; then # means data is already on the file system
    #
    if [ $MUST_NCRCAT -eq 1 ] ; then
	DATADIR=${DATADIR:-$IOXKEEPDIR/assembled}
	echo -e "\nNcrcat-ing data\n"
        export pattern=$PATTERNS
	time $here/transpose_and_ncrcat.sh $IOXKEEPDIR $DATADIR $CARRY_ON_NCRCAT "" "" "$SPLIT_FREQ" $HDL $PROJECT > $LISTINGS/ncrcat.out.$sji 2>&1

	if [ $? -eq 0 ] ; then
	    echo -e "\n----------------------------------------------------------------------------------"
	    echo "ncrcat-ing experiment outputs was successful. Output files are at $DATADIR "
	    echo -e "----------------------------------------------------------------------------------------\n"
	    ls -al $DATADIR
	    # When the job has successfully created assembled data, it will erase it on successful
	    # termination, except if instructed otherwise by env variable
	    [ -z "$CAN_ERASE_DATADIR" ] && [[ $DATADIR == */assembled ]] && CAN_ERASE_DATADIR=1
	else
	    subject="Experiment ${EXPID:-unknown} - final ncrcat has issues ! "
	    echo "See $LISTINGS/ncrcat.out.$sji and $(ls $DATADIR/log/*)"
	    exit 1
	fi
	cp $LISTINGS/ncrcat.out.$sji $TMP_LISTINGS_FTPUT_DIR
	echo "$TMP_LISTINGS_FTPUT_DIR/ncrcat.out.$sji $OUTARCH/../ncrcat.out.$sji" >> $LIST_FTPUT_FILES

    else
	# Should be the case of purely incremental runs, or of a provided DATADIR
	# holding already assembled files
	DATADIR=${DATADIR:-$IOXKEEPDIR}
    fi
    #
    if [ $LSAVEORIGINALS -eq 1 ] && [[ $DATADIR == */assembled ]] ; then
	if [ -f $DATADIR/originals_were_saved ] ; then
	    echo "Not saving original files because already done earlier, according to flag file 'originals_were_saved'"
	else
	    # Copy original assembled model outputs to archive machine, in a subdir of IOXOUTARCH
	    current_directory=$here
	    mkdir $TMP_FTPUT_DIR/output_originals
	    for ftput_file in $(cd $DATADIR ; ls "*.nc") ; do
	        cp $DATADIR/$ftput_file $TMP_FTPUT_DIR/output_originals
	        echo "$TMP_FTPUT_DIR/output_originals/$ftput_file $IOXOUTARCH/../output_originals" >> $LIST_FTPUT_FILES
	    done
	    $here/safe_ftput_new.sh $LIST_FTPUT_FILES $FTUSER > $LISTINGS/safe_ftput_orig.out.$sji 2>&1
	    ftput_exit=$?
	    date > $DATADIR/originals_were_saved
	    set +x ; nb=$(ls $DATADIR/*.nc | wc -w) ; $setx
	    if [ $ftput_exit -eq 0 ] ; then
		echo -e "\n-----------------------------------------------------------------------------------"
		echo -e  " All ($nb) original files have been saved on archive at $IOXOUTARCH/../output_originals"
		echo -e " see $LISTINGS/safe_ftput_orig.out.$sji"
		echo -e "-----------------------------------------------------------------------------------"
	    else
		echo -e "\n-----------------------------------------------------------------------------------"
		echo -e "Issue with original outputs transfer to archive.  "
		echo -e "-----------------------------------------------------------------------------------"
		exit 1
	    fi
	    rm -f $LIST_FTPUT_FILES
	    cp $LISTINGS/safe_ftput_orig.out.$sji $TMP_LISTINGS_FTPUT_DIR
	    echo "$TMP_LISTINGS_FTPUT_DIR/safe_ftput_orig.out.$sji $IOXOUTARCH/../safe_ftput_orig.out.$sji" >> $LIST_FTPUT_FILES
	fi
    fi
    #
else # Must get data from hendrix
    #
    # Create the workdir
    [ ${IOXOUTARCH:0:1} = "~" ] && IOXOUTARCH=${IOXOUTARCH/\~/\~"$user"}
    DATADIR=$WORKDIR/postpro$(echo $IOXOUTARCH| tr "/" "%")
    CAN_ERASE_DATADIR=1
    mkdir -p $DATADIR ; cd $DATADIR
    [ $RAZ_DATADIR -eq 1 ] && rm -f patterns *nc *files_to_get
    # if this dir has already been used for a transfer, test if for same patterns
    if [ -f patterns ] ; then
	read lastpatterns < patterns
	if [ "$lastpatterns" != "$PATTERNS" ] ; then
	    rm -f patterns *nc *files_to_get
	fi
    fi
    echo "$PATTERNS" > patterns
    if [ ! -f files_to_get ] ; then
	# Compute list of files_to_get
	# List files on $IOXOUTARCH , filter by PATTERNS
	echo -e "cd $IOXOUTARCH\nls \*nc" | ftp hendrix | awk '{print $9}' > all_files_to_get
	set +x
	echo "Filtering silently using $PATTERNS"
	while read file ; do
	    for pat in "$PATTERNS" ; do
		[ $file ] && [[ $file =~ $pat ]] && echo $file && break
	    done
	done < all_files_to_get > files_to_get
	set -x
    fi
    # Filter existing files out of list in files_to_get
    set +x
    echo "Silently filtering existing files"
    while read file ; do
	[ ! -f $file ] && echo $IOXOUTARCH/$file $(pwd)/$file
    done < files_to_get > ftget.in
    set -x
    #
    nbtoget=$(cat ftget.in | wc -l)
    time  cat $(pwd)/ftget.in | ftget > $LISTINGS/ftget.out.$sji 2>&1
    if [ $? -eq 0 ] ; then
	set +x ; nbnc=$(ls *.nc | wc -w) ; set -x
	[ $nbnc -lt $nbtoget ] && echo "Issue getting datafiles" && exit 1
	cat /dev/null > files_to_get
    else
	echo "Issue getting files from $IOXOUTARCH"; exit 1;
    fi
    cp $LISTINGS/ftget.out.$sji $TMP_LISTINGS_FTPUT_DIR
    echo "$TMP_LISTINGS_FTPUT_DIR/ftget.out.$sji $IOXOUTARCH/../ftget.out.$sji" >> $LIST_FTPUT_FILES
fi
export DATADIR

########################################################################################
############# From this part, the script must be launched on compute nodes #############
########################################################################################
#MTOOL step id=compute target=[this:cpunodes] proftag=cnrm-cm
########################################################################################
# Launch postpros
########################################################################################
if [ ${UPOSTPRO:-no} != no ] ; then
    echo -e "\nUser defined post-processing : $UPOSTPRO"
    export EXPID DATADIR LISTINGS maxproc sji
    time $UPOSTPRO $DATADIR  > $LISTINGS/postpro.out.$sji 2>&1
    cp $LISTINGS/postpro.out.$sji $TMP_LISTINGS_FTPUT_DIR
    echo "$TMP_LISTINGS_FTPUT_DIR/postpro.out.$sji $OUTARCH/../postpro.out.$sji" >> $LIST_FTPUT_FILES
fi

########################################################################################
# QC steps
########################################################################################
#
[ $QC_is_blocking -ne 1 ] && set +e
#
if [ "$NCTIME" ] ;then
    if [ -z $nctime_maxproc ] ; then
	if [ $maxproc -eq 1 ] ; then
	    nctime_maxproc=1
	else
	    if [ $maxproc -le 10 ] ;
	    then nctime_maxproc=$maxproc
	    else nctime_maxproc=10; fi
	fi
    fi
    #
    echo -e "\nRunning nctime overlap\n"
    time nctime_maxproc=$nctime_maxproc eval $NCTIME $DATADIR $NCTIME_EXCLUDED_FILES > $LISTINGS/nctime_overlap.out.$sji 2>&1
    repnctime=$?
    [ $repnctime -ne 0 ] && [ $QC_is_blocking -eq 1 ] && exit 1
    if [ $MUST_NCRCAT -eq 1 ] ; then
	echo -e "\nRunning nctime axis\n"
	time nctime_maxproc=$nctime_maxproc nctime_option=axis eval $NCTIME $DATADIR >> $LISTINGS/nctime_overlap.out.$sji 2>&1
	repnctime=$(( repnctime + $? ))
    fi
    [ $repnctime -ne 0 ] && [ $QC_is_blocking -eq 1 ] && exit 1
    echo -e "\n----------------------------------------------------------------------------------"
    echo "Nctime QC exit code is $repnctime - see $LISTINGS/nctime_overlap.out.$sji for details"
    echo -e "----------------------------------------------------------------------------------------\n"
    # Copy
    cp $LISTINGS/nctime_overlap.out.$sji $TMP_LISTINGS_FTPUT_DIR
    echo "$TMP_LISTINGS_FTPUT_DIR/nctime_overlap.out.$sji $OUTARCH/../nctime_overlap.out.$sji" >> $LIST_FTPUT_FILES
fi
#
if [ $PREPARE ] ; then
    echo -e "\nLaunching PrePARE\n"
    export LFIX_STDNAMES
    time maxproc=${maxproc:-40} $PREPARE $DATADIR $PREPARE_EXCLUDED_FILES > $LISTINGS/prepare.out.$sji 2>&1
    repprepare=$?
    echo -e "\n----------------------------------------------------------------------------------"
    echo "PrePARE QC exit code is $repprepare - see $LISTINGS/prepare.out.$sji for details"
    echo -e "---------------------------------------------------------------------------------------\n"
    [ $repprepare -ne 0 ] && [ $QC_is_blocking -eq 1 ] && exit 1
    cp $LISTINGS/prepare.out.$sji $TMP_LISTINGS_FTPUT_DIR
    echo "$TMP_LISTINGS_FTPUT_DIR/prepare.out.$sji $OUTARCH/../prepare.out.$sji" >> $LIST_FTPUT_FILES
fi
#
if [ $PNQC ] ; then
    echo -e "\nLaunching PNQC\n"
    # Sur un run d'un mois, avec 570 fichiers de l'ordre de 2Go maxi, on utilise 13 Go et 8 minutes avec 10 procs
    time maxproc=10 $PNQC $DATADIR > $LISTINGS/pnqc.out.$sji 2>&1
    echo -e "\n-----------------------------------------------------------------------------------"
    echo -e "PNQC results (also available at $LISTINGS/pnqc.out) "
    echo -e "----------------------------------------------------------------------------------------\n\n\n"
    cat $LISTINGS/pnqc.out
    cp $LISTINGS/pnqc.out $TMP_LISTINGS_FTPUT_DIR
    echo "$TMP_LISTINGS_FTPUT_DIR/pnqc.out $OUTARCH/../pnqc.out" >> $LIST_FTPUT_FILES
fi
#
if [ "$DontSaveList" ] ; then
    DontSaveDir=${DontSaveDir:-$DATADIR/NotSaved} ; mkdir -p $DontSaveDir
    echo "Filtering out erroneous files list (from $DontSaveList) towards dir $DontSaveDir"
    while read file ; do mv $file $DontSaveDir ;done < $DontSaveList
fi
#

########################################################################################
############ From this part, the script must be launched on a transfer node ############
########################################################################################
#MTOOL step id=ftput   target=[this:frontend] proftag=cnrm-cm

if [ $DONT_SEND -ne 1 ] ; then
    # Copy output to temporary ftput directory
    current_directory=$PWD
    mkdir $TMP_FTPUT_DIR/assembled_outputs
    for file_to_cp in $(cd $DATADIR; ls *.nc); do
        mv $DATADIR/$file_to_cp $TMP_FTPUT_DIR/assembled_outputs/
        echo "$TMP_FTPUT_DIR/assembled_outputs/$file_to_cp $OUTARCH/$file_to_cp" >> $LIST_FTPUT_FILES
    done
    cd $current_directory
fi

# Save output files
set -x
$here/safe_ftput_new.sh $LIST_FTPUT_FILES $FTUSER >> $LISTINGS/safe_ftput.out.$sji 2>&1
ftput_exit=$?
cp $LISTINGS/safe_ftput.out.$sji $TMP_LISTINGS_FTPUT_DIR
[[ "$FTUSER" ]] && ftargs="-u $FTUSER" || ftargs=""
ftput -o mkdir $ftargs $TMP_LISTINGS_FTPUT_DIR/safe_ftput.out.$sji $OUTARCH/../safe_ftput.out.$sji >> $LISTINGS/safe_ftput.out.$sji 2>&1

if [ $DONT_SEND -ne 1 ] ; then
    if [ $ftput_exit -eq 0 ] ; then
        if [ ${CAN_ERASE_DATADIR:-0} ] ; then
            echo -e "\n-----------------------------------------------------------------------------------"
	        echo " All ($nb) files have been transfered on archive at $OUTARCH - see $LISTINGS/safe_ftput.out.$sji"
	        echo "You have to perform house-keeping for $(cd $DATADIR ; du -sh | cut -d " " -f 1 ) of data in $DATADIR"
	        echo -e "-----------------------------------------------------------------------------------"
	    fi
	    # Erase temporary ftput dir
	    rm -fR $TMP_FTPUT_DIR
	else
	    echo -e "\n-----------------------------------------------------------------------------------"
	    echo "Issue with outputs transfer to archive. Please retry later by : "
	    echo "      $here/safe_ftput.sh $DATADIR $OUTARCH"
	    echo -e "-----------------------------------------------------------------------------------"
	fi
fi

# On success, erase DATADIR if it was created by this script
[ ${CAN_ERASE_DATADIR:-0} -eq 1 ] && ( cd / ; rm -fR $DATADIR )

if [ $QCMAIL ] ; then
    if [ $IOXKEEPDIR ] ; then
	subject=${subject:-"Experiment ${EXPID:-unknown} - final steps succeeded"}
	jobout=${jobout:-$LISTINGS/assemble_and_QC.out.$sji}
	textadd=" See post_processing output in $jobout\n"
    else
	subject=${subject:-"Experiment ${EXPID:-unknown} - reprocessing succeeded for $IOXOUTARCH with patterns $PATTERNS "}
    fi
    echo -e " $textadd See detailed listings in $LISTINGS " | mail -s "$subject" $QCMAIL
fi
EOJ_job

. $here/../cm_environment

export MTOOL_INCPATH=$(dirname $0):$MTOOL_INCPATH

# Creation et soumission des steps via mtool. On précise MTOOL_ROOT pour des
# pbs d'homogénéité de chemins entre aneto et PC (utilisation de lien symbolique)
$MTOOL_ROOT/bin/mtool_filter.pl $JOB $CM_SUBMIT_METHOD --root=$MTOOL_ROOT --logfile=$OUTPUTLOG