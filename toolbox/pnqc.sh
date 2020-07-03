#!/usr/bin/env bash
#
# Passage du quality control pnqc.ncl (script co-localisé)
# en mode série ou parallèle
#
# Argument obligatoire : nom du répertoire des sorties NetCDF
# Arguent optionnel : liste de sfichiers à traiter
#
# Variables d'environnement  :
#   EXPID   : nom de l'expérience (optionnel, utilisé comme titre)
#   RUNMAIL : adresse mail où envoyer pour les compte-rendus; par défaut : stdout
#   maxproc : nombre de coeurs à utiliser; par défaut : un seul; plafonné
#                 à $proc_number_ceiling (cf infra)

# Peut être lancé en batch, exemple :
#      sbatch --partition=normal64 --nodes=1  --mem=60gb -J $EXPID"_pnqc" \
#             --export=EXPID=$EXPID,RUNMAIL=$RUNMAIL,maxproc=40 --out=[DIRREL]/listings/pnqc.out \
#             --time=10 --verbose pnqc.sh $IOXKEEP

# sbatch --partition=huge256 --nodes=1  --mem=60gb -J test_pnqc  --time=30 --verbose --export=RUNMAIL=senesi@meteo.fr,maxproc=40 /home/gmgec/mrgu/senesi/eclis/new_dev/toolbox/pnqc.sh /scratch/work/senesi/outputs/CMIP6/DECK/AGCMQC

#sbatch --partition=huge256 --nodes=1  --mem=250gb -J test_pnqc  --time=1440 --verbose --export=RUNMAIL=senesi@meteo.fr,maxproc=40 /home/gmgec/mrgu/senesi/eclis/new_dev/toolbox/pnqc.sh /scratch/work/senesi/outputs/CMIP6/CFMIP/CNRM-CM6-1_amip-m4K_r1i1p1f2/assembled filtre="cls_CF3hr*1979*.nc"

# SS - 06/2018


set -x
# Directory of data_files
export pnqc_dir=$1
filtre=${2:-"*.nc"}

# Optional list of files to process (default : all pnqc_dir content)
#[ "$2" ] && echo "$(basename $0) does not suport a file list anymore , and process only a whole dir" && exit 1
#export files=$2

#
proc_number_ceiling=4

#
# A trick for the case when this script is launched by sbatch
if [[ $0 == *slurm_script ]] ; then
    Path=$(scontrol show job ${SLURM_JOB_ID}|grep -i Command|sed -e 's/Command=//'| awk '{print $1}')
    here=$(dirname $Path)
else here=$(cd $(dirname $0); pwd) ; fi


# Launch ncl script

module load ncl
echo "Results of PNQC for experiment $EXPID" > pnqc.out.tmp

# Try to get enough memory for reading 6Go files with 63 Go memory per node
[ ${maxproc:=1} -gt $proc_number_ceiling ] && maxproc=$proc_number_ceiling

if [ $maxproc -gt 1 ]; then
    
    find . -name "pnqcout*.txt" -exec rm {} \; 

    # A complicated syntax for building sub-list of files, to feed each thread
    # and , finally, not really used , because of exceeded memory (see -n1)
    (cd $pnqc_dir ; find . -name $filtre | sed -r -e "s%^./%%" ) | \
	xargs -i -n1 -P${maxproc} bash -c \
	   "for f ; do  pnqc_files+=\" \$f\"; done ;  export pnqc_files ; ncl -Q $here/pnqc.ncl " bash

    # Must concatenate pnqc.ncl output, even when list of files is very long
    find . -name "pnqcout*.txt" -exec cat {} \; 
    find . -name "pnqcout*.txt" -exec rm {} \; 

else
    # serial execution
    ncl -Q $here/pnqc.ncl
    
fi \
    >> pnqc.out.tmp


# Dispose of results

if [ $EXPID ] && [ $RUNMAIL ] ; then
    subject="Experiment $EXPID - PNQC results"
    [[ $(uname -n) =~ beaufix* ]] && relais="ssh beaufixtransfert7"
    [[ $(uname -n) =~ prolix*  ]] && relais="ssh prolixtransfert7"
    $relais mail -s \"$subject\" $RUNMAIL < pnqc.out.tmp
else
    cat pnqc.out.tmp 
fi
rm pnqc.out.tmp
