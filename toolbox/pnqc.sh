#!/bin/bash
#
# Passage du quality control pnqc.ncl (script co-localisé)
#
# Argument unique : nom du répertoire des sorties NetCDF
# Variables d'environnement  :
#   EXPID   : nom de l'expérience (optionnel, utilisé comme titre)
#   RUNMAIL : adresse mail où envoyer pour les compte-rendus; par défaut : stdout
#   maxproc : nombre de coeurs à utiliser; par défaut : un seul; plafonné
#                 à $proc_numer_ceiling (cf infra)

# Peut être lancé en batch, exemple :
#      sbatch --partition=normal64 --nodes=1  --mem=60gb -J $EXPID"_pnqc" \
#             --export=EXPID=$EXPID,RUNMAIL=$RUNMAIL,maxproc=40 --out=[DIRREL]/listings/pnqc.out \
#             --time=10 --verbose pnqc.sh $IOXKEEP
# Mais, en pratique, si maxproc > 1, l'output est mal formaté car les threads écrivent
# tous dans le désordre

# SS - 06/2018


#set -x
export pnqc_dir=$1
#
proc_number_ceiling=10
#
# A trick for the case when this script is launched by sbatch

if [[ $0 == *slurm_script ]] ; then
    Path=$(scontrol show job ${SLURM_JOB_ID}|grep -i Command|sed -e 's/Command=//'| awk '{print $1}')
    here=$(dirname $Path)
else
    here=$(cd $(dirname $0); pwd) ;
fi


# Launch ncl script

module load ncl
echo "Results of PNQC for experiment $EXPID" > pnqc.out.tmp

# Try to get enough memory for reading 6Go files with 63 Go memory per node
[ ${maxproc:=1} -gt $proc_number_ceiling ] && maxproc=$proc_number_ceiling

if [ $maxproc -gt 1 ]; then
    # Use xargs to launch maxproc threads, each with its share of files
    files=$(cd $pnqc_dir; ls *nc)
    n=$(echo $files | wc -w)
    p=$(( n / maxproc +1)) # How many files per thread
    #
    echo  $files | xargs -i -n$p -P${maxproc} bash -c "for f ; do  pnqc_files+=\" \$f\"; done ;  ncl -Q $here/pnqc.ncl " bash
else
    ncl -Q $here/pnqc.ncl
fi   \
    >> pnqc.out.tmp 

# Here, when trying to sort results
#    | FS="#" sort -k 1.67 >> pnqc.out.tmp 


# Dispose of results

if [ $EXPID ] && [ $RUNMAIL ] ; then
    subject="Experiment $EXPID - PNQC results"
    [[ $(uname -n) =~ beaufix* ]] && relais="ssh beaufixtransfert7"
    [[ $(uname -n) =~ prolix*  ]] && relais="ssh prolixtransfert7"
    $relais mail -s \"$subject\" $RUNMAIL < pnqc.out.tmp
else
    cat pnqc.out.tmp ; rm pnqc.out.tmp
fi

