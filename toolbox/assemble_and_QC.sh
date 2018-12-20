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

# Ensuite, le script enchaine des post-traitements / corrections, avant de passer aux scripts de 
# QC et à la sauvegarde des output, qu'on peut désactiver en mettant DONT_SEND (arg#2) à 1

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


#SBATCH --time=1440
#SBATCH --mem=60gb
#SBATCH --exclusive
#SBATCH --export=ALL
#SBATCH --partition=normal64
#SBATCH --qos=normal
setx="set -x"  # Pour un mode verbeux

$setx
[[ $0 != *slurm* ]] && maxproc=1
maxproc=${maxproc:-40} ; export maxproc
MUST_NCRCAT=${1:-0} # should we assemble data from subdirs before any other task
DONT_SEND=${2:-0} # for the rare case one doesn't want to archive post-processed files
CARRY_ON_NCRCAT=${3:-0}
LSAVEORIGINALS=${4:-1} # if working with data from local dir, default is to
                       # save a copy after assembling (if any) and before post-pro
PATTERNS=${PATTERNS:-'.*'}  # filter when getting data from hendrix
echo IOXOUTARCH=$IOXOUTARCH  # hendrix input dir (if IOXKEEPDIR is empty) and default output dir
echo ALTOUTARCH=$ALTOUTARCH # hendrix output dir (optional, default is IOXOUTARCH)
echo IOXKEEPDIR=$IOXKEEPDIR # local dir containing simulation output (can be "" -> get data from IOXOUTARCH)
echo RAZ_DATADIR=${RAZ_DATADIR:=0} # when getting files from hendrix, default is to re-use already dowloaded data

echo LFIX_UA7H=${LFIX_UA7H:=1} # toggles for various post-processing
echo LFIX_HISTORY=${LFIX_HISTORY:=1}
echo LFIX_OZONE=${LFIX_OZONE:=1}
echo LFIX_BGCHEM=${LFIX_BGCHEM:=1}
echo LFIX_STDNAMES=${LFIX_STDNAMES:=1}
echo LFIX_PARENT_LABEL=${LFIX_PARENT_LABEL:=1}
echo LFIX_PARENT_NONE=${LFIX_PARENT_NONE:=1}
echo LFIX_AREA_IN_OCE_FILES=${LFIX_AREA_IN_OCE_FILES:=1}
echo UPOSTPRO=${UPOSTPRO:-no}; export UPOSTPRO

echo SPLIT_FREQ=${SPLIT_FREQ} 
echo NCTIME=$NCTIME # quality control scripts
echo PREPARE=$PREPARE
echo PNQC=$PNQC
echo QC_is_blocking=${QC_is_blocking:=1} # Change to 0 under your own responsibility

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
if [[ $0 == *slurm_script ]] ; then
    Path=$(scontrol show job ${SLURM_JOB_ID}|grep -i Command|sed -e 's/Command=//'| awk '{print $1}')
    here=$(dirname $Path)
else here=$(cd $(dirname $0); pwd) ; fi

sji=${SLURM_JOB_ID}
set -e

QCMAIL=$RUNMAIL
# Avoid next scripts to send a mail
export RUNMAIL=

[[ $(uname -n) =~ beaufix* ]] && relais="ssh beaufixtransfert7"
[[ $(uname -n) =~ prolix*  ]] && relais="ssh prolixtransfert7"

if [[ -d $RELDIR/listings ]] ; then LISTINGS=$RELDIR/listings ;
else LISTINGS=$RELDIR ; mkdir -p $LISTINGS ; fi

OUTARCH=${ALTOUTARCH:-$IOXOUTARCH}

if [ $IOXKEEPDIR ] ; then # means data is already on the file system
    #
    DATADIR=${DATADIR:-$IOXKEEPDIR/assembled}
    if [ $MUST_NCRCAT -eq 1 ] ; then
	echo -e "\nNcrcat-ing data\n"
	time $here/transpose_and_ncrcat.sh $IOXKEEPDIR $DATADIR $CARRY_ON_NCRCAT "" "" "$SPLIT_FREQ" > $LISTINGS/ncrcat.out.$sji 2>&1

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
    fi
    #
    if [ $LSAVEORIGINALS -eq 1 ] && [[ $DATADIR == */assembled ]] ; then
	if [ -f $DATADIR/originals_were_saved ] ; then
	    echo "Not saving original files because already done earlier, according to flag file 'originals_were_saved'"
	else
	    # Copy orginal assembled model outputs to archive machine, in a subdir of IOXOUTARCH
	    time $here/safe_ftput.sh $DATADIR $IOXOUTARCH/../output_originals "" "*.nc" $FTUSER \
		 > $LISTINGS/safe_ftput_orig.out.$sji 2>&1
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
		echo -e "Issue with orginal outputs transfer to archive.  " 
		echo -e "-----------------------------------------------------------------------------------"  
		exit 1
	    fi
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
	echo -e "cd $IOXOUTARCH\nls \*nc" | $relais ftp hendrix | awk '{print $9}' > all_files_to_get
	set +x
	echo "Filtering silently using $PATTERNS"
	while read file ; do
	    for pat in "$PATTERNS" ; do
		[ $file ] && [[ $file =~ $pat ]] && echo $file && break
	    done
	done < all_files_to_get > files_to_get
	$setx
    fi
    # Filter existing files out of list in files_to_get
    set +x
    echo "Silently filtering existing files"
    while read file ; do
	[ ! -f $file ] && echo $IOXOUTARCH/$file $(pwd)/$file 
    done < files_to_get > ftget.in
    $setx
    #
    nbtoget=$(cat ftget.in | wc -l)
    time  cat $(pwd)/ftget.in | $relais ftget > $LISTINGS/ftget.out.$sji 2>&1
    if [ $? -eq 0 ] ; then
	set +x ; nbnc=$(ls *.nc | wc -w) ; $setx
	[ $nbnc -lt $nbtoget ] && echo "Issue getting datafiles" && exit 1
	cat /dev/null > files_to_get
    else
	echo "Issue getting files from $IOXOUTARCH"; exit 1;
    fi
fi

########################################################################################
# Launch all postpros
########################################################################################

module purge >/dev/null 2>&1
module load intel netcdf/4.4.0 nco/4.5.5 >/dev/null 2>&1

# Remove a variable that is erroneously produced by CNRM-CM6
rm -f $DATADIR/nep_*_CNRM-CM6-1_*.nc 2>/dev/null

if [ $LFIX_UA7H -eq 1 ] ; then
    echo -e "\nFixing ua7h & Co.\n"
    time $here/fix_ua7h_and_co.sh  > $LISTINGS/fix_ua7h_and_co.out.$sji 2>&1
fi

if [ $LFIX_OZONE -eq 1 ] ; then
    echo -e "\nFixing  ozone\n"
    time cd $DATADIR ; echo $(ls o3_*_CNRM-CM6-1_*nc 2>/dev/null)| \
          xargs -P$maxproc $here/fix_ozone.sh  > $LISTINGS/fix_ozone.out.$sji 2>&1
fi 

if  [[ $EXPID =~ CNRM-ESM2-1.* ]] &&  [ $LFIX_BGCHEM -eq 1 ] ; then
    echo -e "\nFixing  ocnBgChem -> oncBgchem\n"
    time (cd $DATADIR ; echo $(ls *_O???_CNRM-ESM2-1*.nc *_E*_CNRM-ESM2-1*.nc *_HOMO???_CNRM-ESM2-1*.nc 2>/dev/null) | \
	      xargs -P$maxproc $here/fix_ocnBgChem.sh) >\
	 $LISTINGS/fix_ocnBgChem_names.out.$sji 2>&1
fi 

if [ $LFIX_STDNAMES -eq 1 ] ; then
    echo -e "\nFixing  standard names"
    time $here/fix_standard_names.sh $DATADIR > $LISTINGS/fix_standard_names.out.$sji 2>&1
fi 

# Fix branch_times for some experiments that were launched with wrong parameters
if [[ $EXPID =~ CNRM-ESM2-1_ssp.* ]] || [[ $EXPID =~ CNRM-ESM2-1_hist.*-1950HC.* ]] ; then 
    echo -e "\nFixing  branch times"
    time $here/fix_branch_times.sh $DATADIR > $LISTINGS/fix_branch_time.out.$sji 2>&1 
fi 

# Fix parent_variant_label
if [[ $EXPID == *hist* || $EXPID == *abrupt* ]] && [ $LFIX_PARENT_LABEL -eq 1 ] ; then
    echo -e "\nFixing  parent variant label"
    time $here/fix_parent_label.sh $DATADIR > $LISTINGS/fix_parent_label.out.$sji 2>&1
fi 
#
if [ $LFIX_PARENT_NONE -eq 1 ] ; then
    echo -e "\nAdding some attributes with value 'no parent' when they are missing"
    time $here/fix_parent_none.sh $DATADIR  > $LISTINGS/fix_parent_none.out.$sji 2>&1
fi
#
if [ $LFIX_HISTORY -eq 1 ] ; then
    echo -e "\nDeleting  history\n"
    time $here/fix_history.sh $DATADIR  > $LISTINGS/fix_history.out.$sji 2>&1
fi
#
if [[ $LFIX_AREA_IN_OCE_FILES -eq 1 && $EXPID == *OMIP* ]] ; then
    echo -e "\nDeleting  area variable in oce files \n"
    # This is used only for a limited number of CMIP6 experiments done
    # with a wrong Nemo binary
    cd $DATADIR ;
    time { ls *.nc | xargs -P 10 -n 1 bash -c \
          " for f ; do ncdump -h \$f | grep -q 'float area(y, x) ;' && ncks -a -O -x -v area \$f \$f ; done ; " \
          bash > $LISTINGS/fix_area_in_oce.out.$sji 2>&1 ; 
		       > $LISTINGS/fix_area_in_oce.out.$sji 2>&1 ; }
fi

if [ ${UPOSTPRO:-no} != no ] ; then
    echo -e "\nUSer define post-processing : $UPOSTPRO"
    time $UPOSTPRO $DATADIR  > $LISTINGS/postpro.out.$sji 2>&1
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
    time nctime_maxproc=$nctime_maxproc eval $NCTIME $DATADIR > $LISTINGS/nctime_overlap.out.$sji 2>&1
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
    $here/safe_ftput.sh $LISTINGS $OUTARCH/.. "" nctime_overlap.out.$sji  $FTUSER >/dev/null 2>&1
fi
#
if [ $PREPARE ] ; then
    echo -e "\nLaunching PrePARE\n"
    export LFIX_STDNAMES
    time maxproc=${maxproc:-40} $PREPARE $DATADIR > $LISTINGS/prepare.out.$sji 2>&1
    repprepare=$?
    echo -e "\n----------------------------------------------------------------------------------" 
    echo "PrePARE QC exit code is $repprepare - see $LISTINGS/prepare.out.$sji for details" 
    echo -e "---------------------------------------------------------------------------------------\n" 
    [ $repprepare -ne 0 ] && [ $QC_is_blocking -eq 1 ] && exit 1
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
    $here/safe_ftput.sh $LISTINGS $OUTARCH/.. "" pnqc.out.$sji  $FTUSER >/dev/null 2>&1
fi
#
if [ "$DontSaveList" ] ; then
    DontSaveDir=${DontSaveDir:-$DATADIR/NotSaved} ; mkdir -p $DontSaveDir
    echo "Filtering out erroneous files list (from $DontSaveList) towards dir $DontSaveDir"
    while read file ; do mv $file $DontSaveDir ;done < $DontSaveList
fi
#
if [ $DONT_SEND -ne 1 ] ; then 
    # Copy outputs to archive machine
    time $here/safe_ftput.sh $DATADIR $OUTARCH "" "*.nc"  $FTUSER > $LISTINGS/safe_ftput.out.$sji 2>&1
    ftput_exit=$?
    set +x ; nb=$(ls $DATADIR/*.nc | wc -w) ; $setx
    if [ $ftput_exit -eq 0 ] ; then
	if [ ${CAN_ERASE_DATADIR:-0} -eq 0 ]; then 
	    echo -e "\n-----------------------------------------------------------------------------------"  
	    echo " All ($nb) files have been transfered on archive at $OUTARCH - see $LISTINGS/safe_ftput.out.$sji"  
	    echo "You have to perform house-keeping for $(cd $DATADIR ; du -sh | cut -d " " -f 1 ) of data in $DATADIR" 
	    echo -e "-----------------------------------------------------------------------------------"
	fi
    else
	echo -e "\n-----------------------------------------------------------------------------------"  
	echo "Issue with outputs transfer to archive. Please retry later by : " 
	echo "      $here/safe_ftput.sh $DATADIR $OUTARCH" 
	echo -e "-----------------------------------------------------------------------------------"  
    fi
    $here/safe_ftput.sh $LISTINGS $OUTARCH/.. "" safe_ftput.out.$sji  $FTUSER >/dev/null 2>&1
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
    echo -e " $textadd See detailed listings in $LISTINGS " | $relais mail -s \"$subject\" $QCMAIL 
fi
