#!/usr/bin/env bash
#
# Library of small functions used in script to run the model
#
# Functions defined here  RECUP, TOPUT, EFPUT, EFGET, RENUMBER and YEAR_EFF, DEL_OLDER, NBDAY_MONTH
#  set_coupling_period_in_namcouple, set_lag_in_namcouple, change_var_in_namelist, get_timestep, MPO
#  change_string_ocenam, change_date_sfx
#
#  09/2007 : A. Voldoire
#  08/2009 : S. Senesi
#  10/2010 : S. Senesi (allow for site tuning via $FTPUT and $FTGET)
#  02/2011 : S.Senesi : introduce function ON2DATE ("output number to date")
#                       and function COMBINE (to copy some Surfex diag fields in 
#                       Arpege restarts)
#  08/2011 : A. Voldoire : correct bug in change_var_in_namelist 
#


# ===============================================================
# -- To retrieve non local files from $ARCHIVE
#  Test before if the file is not already on the local file system
#  Also test if it exists as an un-compressed file (i.e. discarding .gz at end of filename)
#
  RECUP () {
# ===== RECUP basename target_dir source_dir command_file [new_basename]
   if [ $# -gt 4 ] ; then
     filenew=$5
   else
     filenew=$1
   fi
   file_archive=$1
   path_local=$2
   path_archive=$3
   file_get=$4
   archive_user=${FTPUTOPT:-$USER}
   path_archive=$(echo ${path_archive} | sed s/'^\~\/'/"\~${archive_user}\/"/g)
   path_local=$(echo ${path_local} | sed s/'^\~\/'/"\~${USER}\/"/g)

   if [ ! -s ${path_local}/$filenew -a ! -s ${path_local}/${filenew/.gz/} ] ; then
     mkdir -p $(dirname ${path_local}/$filenew)
     echo ${path_archive}/${file_archive} ${path_local}/$filenew >> ${file_get}
   fi ; 
}
# ===============================================================
# -- To retrieve non local files from $ARCHIVE
#
  GETFOREIGN () {
# ===== GETFOREIGN basename source_dir altsource_dir target_dir command_file [new_basename]
   file_archive=$1
   file_local=$2
   archive_server=$3
   file_get=$4

   case ${archive_server} in
       local|`uname -n`) echo "Could not find the file ${file_archive} on the current server" ; export err=1 ;;
       $ARCHIVE|hendrix|hendrix.meteo.fr) echo ${file_archive} ${file_local} >> ${file_get} ;;
       login0|login|nemo1|nemo2) scp "${archive_server}:${file_archive}" ${file_local} ;;
       *) ${RCP:-rcp} "${archive_server}:${file_archive}" ${file_local} ;;
   esac
}
# ===============================================================
# -- To send local files to $ARCHIVE
#
  PUTFOREIGN () {
# ===== PUTFOREIGN basename source_dir altsource_dir target_dir command_file [new_basename]
   file_local_basename=$1
   file_local_path=${2}
   if [[ -z $file_local_path ]] ; then
       file_local_path=$(dirname $file_local_basename)
       file_local_basename=$(basename $file_local_basename)
   fi
   file_archive_path=$3
   archive_server=$4
   file_get=$5
   file_archive_basename=${6:-${file_local_basename}}
   tmp_dir=${7:-no}

   file_local=${file_local_path}/${file_local_basename}
   file_archive=${file_archive_path}/${file_archive_basename}
   if [[ "${tmp_dir}" != "no" ]]; then
      [ ! -d ${tmp_dir} ] && mkdir -p ${tmp_dir}
      tmp_file_local=${tmp_dir}/${file_local_basename}
      case ${archive_server} in
         local|`uname -n`) cp ${tmp_file_local} ${file_archive} ;;
         $ARCHIVE|cougar|hendrix|hendrix.meteo.fr) cp ${file_local} ${tmp_file_local} ; echo "${tmp_file_local} ${file_archive}" >> ${file_get} ;;
         login0|login|nemo1|nemo2) scp ${tmp_file_local} "${archive_server}:${file_archive}" ;;
         *) ${RCP:-rcp} ${file_local} "${archive_server}:${file_archive}" ;;
      esac
   else
      case ${archive_server} in
         local|`uname -n`) cp ${file_local} ${file_archive} ;;
         $ARCHIVE|cougar|hendrix|hendrix.meteo.fr) echo "${file_local} ${file_archive}" >> ${file_get} ;;
         login0|login|nemo1|nemo2) scp ${file_local} "${archive_server}:${file_archive}" ;;
         *) ${RCP:-rcp} ${file_local} "${archive_server}:${file_archive}" ;;
      esac
   fi
}
#
# ===============================================================
# -- To retrieve non local files from $ARCHIVE
#  Test before if the file is not already on the local file system
#  Also test if it exists as an un-compressed file (i.e. discarding .gz at end of filename)
#
  RECUPALT () {
# ===== RECUPALT basename source_dir altsource_dir target_dir command_file archive_server [new_basename]
   file_archive=$1
   path_archive=$2
   path_ref_dir=${3:-"/foo"}
   path_local=$4
   file_get=$5
   archive_server=$6
   filenew=${7:-${file_archive}}
   action=${8:-"ln -sf"}
   action_alt="cp -f"

   archive_user=${FTPUTOPT:-$USER}
   path_archive=$(echo ${path_archive} | sed s/'^\~\/'/"\~${archive_user}\/"/g)
   path_local=$(echo ${path_local} | sed s/'^\~\/'/"\~${USER}\/"/g)
   path_ref_dir=$(echo ${path_ref_dir} | sed s/'^\~\/'/"\~${USER}\/"/g)
   real_cache=true
   [[ $path_ref_dir == $path_local ]] && real_cache=false

   path_local_filenew=$(eval realpath -m ${path_local}/$filenew)
   path_ref_dir_filenew=$(eval realpath -m ${path_ref_dir}/$filenew)
   path_ref_dir_filearch=$(eval realpath -m ${path_ref_dir}/${file_archive})
   path_archive_filearch=$(eval realpath -m ${path_archive}/${file_archive}) #ca fait l'hypothese que archive peut etre local?

   if [[ ! -s "${path_local_filenew}" && ! -s "${path_local_filenew/.gz/}" ]] ; then
     if [[ -s "${path_ref_dir_filenew}" ]] ; then
       ${action} "${path_ref_dir_filenew}" "${path_local_filenew}" || ${action_alt} "${path_ref_dir_filenew}" "${path_local_filenew}"
     else
       if [[ -s "${path_ref_dir_filenew/.gz/}" ]] ; then
         ${action} "${path_ref_dir_filenew/.gz/}" "${path_local_filenew/.gz/}" || ${action_alt} "${path_ref_dir_filenew/.gz/}" "${path_local_filenew/.gz/}"
       else
         if [[ -s "${path_ref_dir_filearch}" ]] ; then
           ${action} "${path_ref_dir_filearch}" "${path_local_filenew}" || ${action_alt} "${path_ref_dir_filearch}" "${path_local_filenew}"
         else
           if [[ -s "${path_ref_dir_filearch/.gz/}" ]] ; then
             ${action} "${path_ref_dir_filearch/.gz/}" "${path_local_filenew/.gz/}" || ${action_alt} "${path_ref_dir_filearch/.gz/}" "${path_local_filenew/.gz/}"
           else
# teste d'abord si archive server est l'archive distante, si c'est le cas, prepare un get du fichier 
#     sinon, on peut arriver a ce que le fichier soit trouve sur la machine locale meme si l'utilisateur a specifie une machine distante = source d'erreurs
             if [[ "$ARCHIVE" == "${archive_server}"* ]] ; then
                # a des fins de documenttation, si on va chercher sur la machine distante et que l'utilisateur a indique un "vrai" cache 
                # on met un message pour que l'utilisateur sache que le fichier a du etre repris sur la machine distante
                [ $real_cache == true ] && echo "$path_ref_dir_filenew and/or $path_ref_dir_filearch" 
                GETFOREIGN "${path_archive}/${file_archive}" "${path_local_filenew}" "${archive_server}" "${file_get}"
             else
               if [[ -s "${path_archive_filearch}" ]] ; then
                 ${action} "${path_archive_filearch}" "${path_local_filenew}" || ${action_alt} "${path_archive_filearch}" "${path_local_filenew}"
               else
                 if [[ -s "${path_archive_filearch/.gz/}" ]] ; then
                   ${action} "${path_archive_filearch/.gz/}" "${path_local_filenew/.gz/}" || ${action_alt} "${path_archive_filearch/.gz/}" "${path_local_filenew/.gz/}"
                 fi
               fi
             fi
           fi
         fi
       fi
     fi
   fi
}
# ===============================================================
  FILE_PATT () {
# ======
  # given that FORCING_NAME can now be machine:patt:cache_dir
  # provides only the file_name pattern ie patt with directory removed
  FORCING_NAME=$1
  FORCING_FOLLOW=${FORCING_NAME#*:}
  FORCING_PATH=${FORCING_FOLLOW%%"?"*}
  FORCING_FILENAME=$(basename $FORCING_PATH)
  echo $FORCING_FILENAME
   }

# ===============================================================
  RECUPFORCING () {
#   forcing name syntax : FNAME=${FCACHE}?${FMACHINE}:${FDIRNAME}/$FFILENAME_PATT
#          in this syntax only ${FDIRNAME}/$FFILENAME_PATT is mandatory
#          by default FMACHINE is the local machine and ${FCACHE} is not searched for
# ======
   FORCING_NAME=$1
   FORCING_FTEXP=$2
   ACTUAL_YEAR=$3
   ACTUAL_MONTH=$4
   FORCING_YEAR=$5
   file_get=$6
   real_cache=true
   if [[ ! -z "$FNAME" ]] ; then
       FCACHE=${FNAME%%"?"*}
       if [ "$FNAME" == "$FCACHE" ] ; then
          FCACHE=${FORFTEXP}
          real_cache=false
       fi
       FOLLOW=${FNAME#*"?"}
       FMACHINE=${FOLLOW%%:*}
       [ "$FMACHINE" == "${FOLLOW}" ] && FMACHINE=$(uname -n) # par defaut les forcages sont sur la machine locale
       FPATH=${FOLLOW#*:}
       FDIRNAME=$(dirname $FPATH)
       FFILENAME_PATT=$(basename $FPATH)
       FFILENAME=$( FORCING "${FFILENAME_PATT}" "${ACTUAL_YEAR}" "${ACTUAL_MONTH}" "${FYEAR}" )
       mkdir -p ${FORFTEXP} || echo "Warning can not write on $FORFTEXP"
       if [ $real_cache == true ] ; then
          [ -f ${file_get} ] && lcount=$(wc -l  ${file_get} | awk '{print $1}' ) || lcount=0
       fi
       RECUPALT "$FFILENAME" "$FDIRNAME" "$FCACHE" "$FORFTEXP" "${file_get}" $FMACHINE
       if [ $real_cache == true ] ; then
          [ -f ${file_get} ] && lcount_after=$(wc -l  ${file_get} | awk '{print $1}' ) || lcount_after=0
          if [ ${lcount_after} -gt ${lcount} ] ; then
                  echo "$FFILENAME not available on $FCACHE, it has been retrieved from $FMACHINE:$FDIRNAME\n"
          fi
       fi
   fi
   }
# ===============================================================
  RECUPNAMELIST () {
#   namelist name syntax : NNAME={NMACHINE}:${NDIRNAME}/$NFILENAME
#          in this syntax ${NMACHINE} is optional
#          by default NMACHINE is the local machine
# ======
   NNAME=$1
   NAMELIST_MODEL_FILENAME=$2
   NAMELIST_DIRNAME=$3
   file_get=$4
   if [[ ! -z "$NNAME" ]] ; then
      NMACHINE=${NNAME%%:*}
      [ "$NMACHINE" == "${NNAME}" ] && NMACHINE=$(uname -n) # par defaut les forcages sont sur la machine locale
      NPATH=${NNAME#*:}
      NDIRNAME=$(dirname $NPATH)
      NFILENAME=$(basename $NPATH)
      RECUPALT "$NFILENAME" "$NDIRNAME" "$NAMELIST_DIRNAME" "${NAMELIST_DIRNAME}" "${file_get}" "${NMACHINE}" "$NAMELIST_MODEL_FILENAME" "cp"
      if [[ -s "$NAMELIST_DIRNAME/$NAMELIST_MODEL_FILENAME" ]] ; then
        chmod u+w $NAMELIST_DIRNAME/$NAMELIST_MODEL_FILENAME
      fi
   fi
   }
# ===============================================================
  RECUPRESTART () {
#  restart name syntax : RNAME=${RCACHE}?${RMACHINE}:${RDIRNAME}/$RFILENAME
#          in this syntax only ${RDIRNAME}/$RFILENAME is mandatory
#          by default RMACHINE is the local and ${RCACHE} is not searched for
#          RCACHE can be a directory or a full filename
#     
# ======
   RNAME=$1
   RFTDIR=$2
   RESTART_MODEL_NAME=$3
   file_get=$4
   substring=${5:-"_NUMPROC"}
   nmax=${6:-"_1"}
   ndigit=${7:-4}
   real_cache=True
   if [[ ! -z "$RNAME" ]] ; then
       RCACHE=${RNAME%%"?"*}
       FOLLOW=${RNAME#*"?"}
       RMACHINE=${FOLLOW%%:*}
       [ "$RMACHINE" == "${FOLLOW}" ] && RMACHINE=$(uname -n) # par defaut les restarts sont sur la machine locale
       RPATH=${FOLLOW#*:}
       RDIRNAME=$(dirname $RPATH)
       RFILENAME=$(basename $RPATH)
       if [ "$RNAME" == "$RCACHE" ] ; then
          real_cache=False
       fi
       mkdir -p $RFTDIR || echo "Warning can not write on $RFTDIR"
       if [ $real_cache == "True" ] ; then
          [ -f ${file_get} ] && lcount=$(wc -l  ${file_get} | awk '{print $1}' ) || lcount=0
       fi
       if [[ $1 != *.tar ]] ; then
          RECUPALT "${RFILENAME}" "$RDIRNAME" "${RCACHE}" "${RFTDIR}" "${file_get}" "${RMACHINE}" "$RESTART_MODEL_NAME" "cp"
       else
          RECUPALTTAR "${RFILENAME}" "$RDIRNAME" "${RCACHE}" "${RFTDIR}" "${file_get}" "${RMACHINE}" "$RESTART_MODEL_NAME" "cp" "${substring}" "${nmax}" "${ndigit}"
       fi
       if [ $real_cache == "True" ] ; then
          [ -f ${file_get} ] && lcount_after=$(wc -l  ${file_get} | awk '{print $1}' ) || lcount_after=0
          if [ ${lcount_after} -gt ${lcount} ] ; then
                  echo "$RFILENAME not available on $RCACHE, it has been retrieved from $RMACHINE:$RDIRNAME\n"
          fi
       fi
   fi
  }
# ===============================================================
# --  As TOPUT but indicate directly the complete path of the archive file
#
  RECUPD () {
# ======
   filearch=$1
   dirarch=$( dirname $filearch )
   filenamearch=$( basename $filearch )
   RECUPALT "$filenamearch" "$dirarch" "" "$2" "$3" "$ARCHIVE" "$4" "cp -f"
   }
#
# ===============================================================
# -- To retrieve tar files from $ARCHIVE, that could already exist locally
# as un-tared or tar. Assume that component file names include a substring (arg#5)
# which stands for a number varying from 1 to arg#6, and that the tar file has
# the same name with that string replaced by the empty string, plus a .tar suffix
# e.g :   "toto.nc.tar" has component files  "toto_NUMPROC.nc"  with arg5="NUMPROC"
#
# - Also handle the case of non-tar file (when arg1 does not end with ".tar")
# - Also handle the case of tar file with a single sub-file (which does not show arg5 string )
# - Does not un-tar by itself (see RECUPTAR_END)
#
  RECUPALTTAR () {
# ===== RECUPTAR basename target_dir source_dir command_file pattern nmax [ ndigits ]
   file_archive=$1
   path_archive=$2
   path_ref_dir=$3
   path_local=$4
   file_get=$5
   archive_server=$6
   filenew=${7:-${file_archive}}
   action=${8:-"ln -sf"}
   substring=${9}
   nmax=${10/_/}
   ndigit=${11:-4}
   if [[ $1 != *.tar ]] ; then # Non-tar file, standard case
       RECUPALT ${file_archive} ${path_archive} ${path_ref_dir} ${path_local} ${file_get} ${archive_server} ${file_new} ${action}
   else
       tar_file_archive=$(SUBS ${file_archive} ${substring} "")
       typeset i=0
       typeset missing=0
       typeset missing_unique=1
       typeset tarfile=$(SUBS ${filenew} ${substring} "")
       if [ ! -s $targetdir/$tarfile ] ; then
	   # check if all component files do exist
	   while [ $i -lt $nmax -a $missing -eq 0 ] ; do
	       [ ! -s ${path_local}/$(SUBM $(basename ${file_archive}) $substring "_"$(printf "%0${ndigit}d" $((10#$i))) "\.tar\$" "" ) ] && \
		   missing=1
	       i=$(( 10#$i + 1 ))
	   done
	   # Check also for the case of a single file in the tar file
	   [ -s ${path_local}/$(SUBM $(basename ${file_archive}) $substring "" "\.tar\$" "" ) ] && missing_unique=0
	   [ $missing -eq 1 ] && [ $missing_unique -eq 1 ] && RECUPALT "${tar_file_archive}" "${path_archive}" "${path_ref_dir}" "${path_local}" "${file_get}" "${archive_server}" "${tarfile}" "${action}"
       fi
   fi
   return 0
  }
#
# ===============================================================
# -- To retrieve tar files from $ARCHIVE, that could already exist locally 
# as un-tared or tar. Assume that component file names include a substring (arg#5) 
# which stands for a number varying from 1 to arg#6, and that the tar file has 
# the same name with that string replaced by the empty string, plus a .tar suffix
# e.g :   "toto.nc.tar" has component files  "toto_NUMPROC.nc"  with arg5="NUMPROC"
#
# - Also handle the case of non-tar file (when arg1 does not end with ".tar")
# - Also handle the case of tar file with a single sub-file (which does not show arg5 string )
# - Does not un-tar by itself (see RECUPTAR_END)
#
  RECUPTAR () {
# ===== RECUPTAR basename target_dir source_dir command_file pattern nmax [ ndigits ]
   RECUPALTTAR "$1" "$3" "" "$2" "$4" "$ARCHIVE" "" "cp -f" "$5" "$6" "$7"
   return $?
  }
# ===============================================================
#  After using RECUPTAR, untar the tar file designated by PATTERN 
#  iff component files are not already available
#
  RECUPTAR_END () {
# ===== RECUPTAR_END pattern substring nmax [ ndigits ]
#
    [[ $1 != *.tar ]] && return # Non-tar file, nothing to do
    typeset pattern=$1
    typeset substring=$2
    typeset nmax=$3
    typeset ndigit=${4:-4}
    typeset i=0
    typeset missing=0
    typeset missing_unique=1
    typeset tarfile

#    set +x
    # check if all component files do exist
    while [ $i -lt $nmax -a $missing -eq 0 ] ; do 
	[ ! -s $(SUBM $pattern $substring "_"$(printf "%0${ndigit}d" $((10#$i))) "\.tar\$" "" ) ] && missing=1
	i=$(( 10#$i + 1 ))
    done
    # Check also for the case of a single file in the tar file
    [ -s $(SUBM $pattern $substring "" "\.tar\$" "" ) ] && missing_unique=0
#    set -x
    # Act if needed
    if [ $missing -eq 1 ] && [ $missing_unique -eq 1 ] ; then 
	tarfile=$(SUBS $pattern $substring "")
	[ ! -s $tarfile ] && echo "Issue in RECUPTAR_END : $tarfile missing" >&2 && exit 1
	(cd $(dirname $tarfile) ; tar xf $(basename $tarfile))
    fi
    return 0
  }
# ===============================================================
# -- Retrieve a series of files (commands written in a file)
#  The files list is sorted unique, for avoiding redundant retrieval
#
  EFGET () {
# =====
   if [ -s $1 ] ; then
     set +e
     sort -u $1 | $FTGET
     rr=$?
     [ $rr -ne 0 ] && ERROR
     #\rm -f $1
   fi ; 
}
# ===============================================================
# -- Retrieve a series of files (commands written in a file) from a login node
#  The files list is sorted unique, for avoiding redundant retrieval
#
  EFGETNEW () {
# =====
   ftget_files=$1
   archive_server=$2
   err=$3

   module load python > /dev/null 2>&1
   export PYTHONPATH=${PYTHONPATH}:${ECLIS}
   export ECLIS_DEFAULT_SENDER="${USER}@meteo.fr"
   export ECLIS_SMTP="smtp.meteo.fr"
   export ECLIS_SEND_MAIL="False"
   python $ECLIS/toolbox/assemble_and_QC/archive_get.py --files_list=${ftget_files} --expid=$EXPID --ftarchive=${archive_server} --archive_user=${ARCHIVE_USER:-FTPUTOPT}
   err=$?
   return $err
}
#
# ===============================================================
#  -- TOPUT : To move output files and prepare ftput files
#
  TOPUT () {
# ===== TOPUT command file ftdir archive_dir cmd_file [ newname ]
   if [ $# -gt 5 ] ; then
     filenew=$6
   else
     filenew=$2
   fi
   if [ $1 != noop ] ; then 
       # Either move or copy the file to $ftdir
       $1 $2 $3/$filenew
       echo $3/$filenew $4/$filenew >> $5 ; 
   else
       # Do not move nor copy (applies to files already on ftdir)
       # This assumes that file is not deleted before calling EFPUT !
       filenew=$(basename $filenew)
       echo "$(readlink -f $2) $4/$filenew" >> $5
   fi
}
#
# ===============================================================
# -- As EFGET for storing files on cougar - also erases local files if requested (by arg2=yes)
#
  EFPUT0 () {
# =====
   if [ -s $1 ] ; then
     set +e
     set -x
     $FTPUT<$1
     rr=$?
     [ $rr -eq 0 ] && [ ${2:-no} == yes ] && \
	 while read local remote ; do rm $local ; done < $1
     [ $rr -ne 0 ] && ERROR
     rm -f $1
#     set $eset
#     set $xset
   fi ; }
#
# ===============================================================
# EFPUT with a check of FTPUT output for aborted transfers, and a loop of trials
#
  EFPUT () {
# =====
   if [ -s $1 ] ; then
     typeset filelist=$1
     typeset erase=${2:-no}
     typeset trials=${3:-0}
     typeset ftput_func=${4:-"FTPUT"}
     typeset err_func=${5:-"ERROR"}
     typeset maxtrials=3
     typeset log=ftputout.$trials.$$
     typeset rest=ftputin.$trials.$$
     typeset errs=ftputerrs.$trials.$$

     set +e
     # echo "Trying to transfer:" && cat $filelist
     ${ftput_func}<$filelist | tee $log 2>&1
     cat $log | grep $FTABORT | grep -v "vide" | awk "{print \$$FTFIELDNUMBER}" | sort > $errs
     if [ -s $errs ] ; then
	 # cat $log
	 trials=$(( 10#$trials + 1 ))
	 if [ $trials == $maxtrials ] ; then ${err_func}
	 else
	     echo "Trying again for these files (trial #$trials) :" && cat $errs
	     sort $filelist | join - $errs > $rest ; ${ftput_func} $rest "$erase" $trials ;
	 fi
       set -e
     fi
     if [ ${erase} = erase ] ; then
	 sort $filelist | join -v 1 - $errs | xargs rm 2>/dev/null
     fi
     rm -f $log $rest $errs
   fi
   rm -f $filelist
   }
#
# ===============================================================
# EFPUT_async with a check of FTPUT output for aborted transfers, and a loop of trials
#
  EFPUT_async () {
# =====
   if [ -s $1 ] ; then
     filelist=$1
     archive_server=$2
     ftserv_user=$3
     archive_user=$4
     erase=${5:-False}
     trials=${6:-0}
     step=${7:-install}
     maxtrials=5
     job=${DIR_LISTING}/ftput_${step}.$$.sh
     job_out=${DIR_LISTING}/ftput_${step}.$$.out
     job_err=${DIR_LISTING}/ftput_${step}.$$.err

     rm -f ${job} ${job_out} ${job_err}

     cat >$job <<'EOJ_ftput_async'
#!/usr/bin/env bash
#SBATCH --job-name=transfert_install
#SBATCH --time=08:00:00
#SBATCH --partition=transfert

set -e

listfiles=${1}
remove=${2}
max_trials=${3}
expid=${4}
step=${5}
archive=${6}
ftserv_user=${7}
archive_user=${8}

module load python

export PYTHONPATH=${PYTHONPATH}:$ECLIS

export ECLIS_DEFAULT_SENDER="${USER}@meteo.fr"
export ECLIS_SMTP="smtp.meteo.fr"
export ECLIS_SEND_MAIL="False"

python $ECLIS/toolbox/assemble_and_QC/archive_put.py ${listfiles} --remove_files=${remove} --max_trials=${max_trials} --expid=${expid} --step=${step} --ftarchive=${archive} --ftuser=${ftserv_user} --archive_user=${archive_user} -v

EOJ_ftput_async

      echo "Asynchroneous put on ${archive_server}: output available in ${job_out} and error in ${job_err}"
      sbatch --output=${job_out} --error=${job_err} $job ${filelist} ${erase} ${maxtrials} ${EXPID:-unknown} ${step} ${archive_server} ${ftserv_user} ${archive_user}
   fi
   }
#
# ===============================================================
# -- RENUMBER : To rename output arpege files 
#
  RENUMBER () {
# ========
    if [ $1 -ge 1 ] ; then
       NBFILE=$(( 10#$2 / $1 ))
       NBFILEPERDAY=$(( 10#${NBFILE} / $3 ))
       NBFILECUM=$(( 10#$4 * ${NBFILEPERDAY} ))
       IFL=0
       until [ $IFL -ge ${NBFILE} ] ; do
         IFL=$(( 10#$IFL + 1 ))
         NBFILECUM=$(( 10#${NBFILECUM} + 1 ))
         IECH=$( printf "%04d" $(( 10#$1 * 10#$IFL )) )
         mv $5+$IECH $6${NBFILECUM}
       done
    fi ; }
#
# ===============================================================
# -- RENUMBER : To rename output arpege files according to the date
#    01/2009 : modified to use SUBS
  REDATEOLD() {
# ========
    PATTERN=$1
    PATTERNOUT=$2
    STEP_DUR=$3 # length of the time interval between to ouptputs, in the unit
                # used for numbering the files (usually the model time step)
    DUR=$4      # total duration for the run, in the same unit
    NBJOUR=$5   # number of days of the run
    MIN=${10}
    HEURE=$9
    JOUR=$8
    MOIS=$7
    ANNEE=$6
    NBFILE=$(( 10#$DUR / STEP_DUR ))
    STEP_DUR_MIN=$(( 10#$NBJOUR * 24 * 60 / 10#$NBFILE ))
    IFL=0
    until [ $IFL -ge ${NBFILE} ] ; do
      IFL=$(( 10#$IFL + 1 ))
      IECH=$( printf "%04d" $(( 10#$STEP_DUR * 10#$IFL )) )
      MINTOT=$(( 10#$MIN + 10#$STEP_DUR_MIN ))
      STEP_DUR_HEURE=$(( 10#$MINTOT / 60 ))
      MIN=$( printf "%02d" $(( 10#$MINTOT - 10#$STEP_DUR_HEURE * 60 )) )
      HEURETOT=$(( 10#$HEURE + 10#$STEP_DUR_HEURE ))
      STEP_DUR_JOUR=$(( 10#$HEURETOT / 24 ))
      HEURE=$( printf "%02d" $(( 10#$HEURETOT - 10#$STEP_DUR_JOUR * 24 )) )
      JOURTOT=$(( 10#$JOUR + 10#$STEP_DUR_JOUR ))
      NBJOURMOIS=$(MONTH_LENGTH $ANNEE $MOIS )
      STEP_DUR_MOIS=$(( 10#$JOURTOT / ( 10#$NBJOURMOIS + 1 ) ))
      JOUR=$( printf "%02d" $(( 10#$JOURTOT - 10#$STEP_DUR_MOIS * 10#$NBJOURMOIS )) )
      MOISTOT=$(( 10#$MOIS + 10#$STEP_DUR_MOIS ))
      STEP_DUR_ANNEE=$(( 10#$MOISTOT / 13 ))
      MOIS=$( printf "%02d" $(( 10#$MOISTOT - 10#$STEP_DUR_ANNEE * 12 )) )
      ANNEE=$( printf "%04d" $(( 10#$ANNEE + 10#$STEP_DUR_ANNEE)) )
      mv $( SUBS $PATTERN +IECH +${IECH} ) $( SUBS ${PATTERNOUT} _DDDD_ $ANNEE$MOIS$JOUR$HEURE$MIN )
    done ; }
#
#
# ===============================================================
# -- ON2DATE : Converts an "Arpege output number" for a run starting at a given date
# to corresponding date (YYYYMMJJHHMM). Applicable either to POST files or Restart files
# assuming that the right time interval is provided (in minutes)
  ON2DATE() {
# ========
    STEPN=$1 # Output number
    STEP_DUR_MIN=$2 # Interval between to ouptuts, in minutes 
    ANNEE=$3   # Starting date 
    MOIS=$4
    JOUR=$5
    HEURE=$6
    MIN=$7

    MINTOT=$(( 10#$MIN + 10#$STEP_DUR_MIN * 10#$STEPN ))
    STEP_DUR_HEURE=$(( 10#$MINTOT / 60 ))
    MIN=$(printf "%02d" $(( 10#$MINTOT - 10#$STEP_DUR_HEURE * 60 )) )
    HEURETOT=$(( 10#$HEURE + 10#$STEP_DUR_HEURE ))
    STEP_DUR_JOUR=$(( 10#$HEURETOT / 24 ))
    HEURE=$( printf "%02d" $(( 10#$HEURETOT - 10#$STEP_DUR_JOUR * 24 )) )
    JOURTOT=$(( 10#$JOUR + 10#$STEP_DUR_JOUR ))
    NBJOURMOIS=$(MONTH_LENGTH $ANNEE $MOIS )
    STEP_DUR_MOIS=$(( 10#$JOURTOT / ( 10#$NBJOURMOIS + 1 ) ))
    JOUR=$( printf "%02d" $(( 10#$JOURTOT - 10#$STEP_DUR_MOIS * 10#$NBJOURMOIS )) )
    MOISTOT=$(( 10#$MOIS + 10#$STEP_DUR_MOIS ))
    STEP_DUR_ANNEE=$(( 10#$MOISTOT / 13 ))
    MOIS=$( printf "%02d" $(( 10#$MOISTOT - 10#$STEP_DUR_ANNEE * 12 )) )
    ANNEE=$( printf "%04d" $(( 10#$ANNEE + 10#$STEP_DUR_ANNEE)) )
    echo $ANNEE$MOIS$JOUR$HEURE$MIN 
}
#
#
# ===============================================================
# -- REDATE : To rename arpege or surfex output files according to the date
#    Will not process output number 0 (which actually is an input), except if arg[13] == -1
#    01/2009 : modified to use SUBS
#    02/2011 : modified to use ON2DATE
  REDATE() {
# ========
    PATTERN=$1
    PATTERNOUT=$2
    STEP_DUR=$3 # length of the time interval between to ouptputs, in the unit
                # used for numbering the files 
    DUR=$4      # total duration for the run, in the same unit
    NBJOUR=$5   # number of days of the run
    ANNEE=$6
    MOIS=$7
    JOUR=$8
    HEURE=$9
    MIN=${10}
    NUMBERPATTERN=${11:-"+IECH"}
    IECH_FORMAT=${12:-"%04d"}
    IFL=${13:-0}
    NBFILE=$(( 10#$DUR / 10#$STEP_DUR ))
    STEP_DUR_MIN=$(( 10#$NBJOUR * 24 * 60 / 10#$NBFILE ))
    #IFL=0
    until [ $IFL -ge ${NBFILE} ] ; do
      IFL=$(( 10#$IFL + 1 ))
      IECH=$( printf "$IECH_FORMAT" $(( 10#$STEP_DUR * 10#$IFL )) )
      DATE=$(ON2DATE $IFL $STEP_DUR_MIN $ANNEE $MOIS $JOUR $HEURE $MIN )
      mv $( SUBS $PATTERN $NUMBERPATTERN +${IECH} ) $( SUBS ${PATTERNOUT} _DDDD_ $DATE)
    done ; }
#
#
# ===============================================================
# -- COMBINE : To re-combine a series of Arpege restart files with a series of 
#    SUrfex diagnostic files. Arpege restart filenames are changed from Arpege 
#    convention and Arpege numbering scheme to another convention based on a 
#    pattern and the date. Surfex diag files are supposed to already match 
#    a similar scheme (with date in the name)
#    The series of files is defined from time 0 of a run (so, the initial restart)
#    up to the last time of the run (restart for next run)
#    For compatibility with REDATE, which moves the restart files, the arpege restart 
#    files are deleted after being input-ed to the combiner 
  COMBINE() {
# ========
    OPERATOR=$1      # recombination operation
    PATTERN_ARP=$2     # Pattern for Arpege file in input - should include "+IECH"
    PATTERN_ARP_OUT=$3 # Pattern for naming Arpege file in output - should include "_DDDD_"
    PATTERN_SFX=$4     # Pattern for Surfex file - should include "_DDDD_"
    STEP_DUR=$5 # length of the time interval between to ouptputs, in the unit
                # used for numbering the files (can receive NFRHIS, for instance)
    DUR=$6      # total duration for the run, in the same unit. Must be larger than STEP_DUR. NSTOP
    NBJOUR=$7   # number of days of the run
    ANNEE=$8
    MOIS=$9
    JOUR=${10}
    HEURE=${11}
    MIN=${12}
    IECH_FORMAT=${13:-"%04d"}

    NBSTEPS=$(( 10#$DUR / 10#$STEP_DUR ))
    NBFILE=$(( 10#$NBSTEPS + 1 ))
    STEP_DUR_MIN=$(( 10#$NBJOUR * 24 * 60 / 10#$NBSTEPS ))
    echo $NBJOUR days are divided in $(( NBFILE - 1)) steps of length $STEP_DUR_MIN minutes
    IFL=0
    until [ $IFL -ge ${NBFILE} ] ; do
      IECH=$( printf "$IECH_FORMAT" $(( 10#$STEP_DUR * 10#$IFL )) )
      DATE=$(ON2DATE $IFL $STEP_DUR_MIN $ANNEE $MOIS $JOUR $HEURE $MIN )
      ARP_RES_FILE=$( SUBS $PATTERN_ARP +IECH +${IECH} ) 
      SFX_DIAG_FILE=$( SUBS ${PATTERN_SFX} +IECH +${IECH} ) 
      # First arpege restart do not need to be updated
      [ $IFL -ne 0 ] && $OPERATOR $SFX_DIAG_FILE $ARP_RES_FILE 
      mv $ARP_RES_FILE $( SUBS ${PATTERN_ARP_OUT} _DDDD_ $DATE)
      IFL=$(( 10#$IFL + 1 ))
    done ; }
#
#
# ===============================================================
#  DEL_OLDER : delete in a recursive way files older than NN minutes 
#            from the specified directory
  DEL_OLDER () {
# ===========
set -eu
REP=$1
NN=${2:-10000}
if [ ${REP} != "" ] ; then
  cd ${REP} || exit
  find . -type f -cmin +${NN} -print > delete_files
  for file in $(cat delete_files) ; do
    rm $file
  done
  rm delete_files 
fi ; }
#
# ===============================================================
# -- Provide the actual year to use for a forcing
#       given the current year of the run
#     TYPE should be of the form : 
#         SCEN_YYY1_YYY2  if the forcing evolves between year YYY1 and YYY2 and 
#                         is equals to YYY1 before YYY1, and to YYY2 after YYY2
#         SCEC_YYY1_YYY2  if the forcing evolves between year YYY1 and YYY2 and 
#                         is equals to 'CLIM' before YYY1 and after YYY2
#         SCED_YYY1_YYY2  if the forcing evolves every decade between year YYY1 and YYY2
#                         ! identical to SCEN but take the nearest decade 
#         SCYC_YYY1_YYY2  if the forcing evolves cyclically between year YYY1 and YYY2
#                         ! in that case, environment variable INIDATE is used
#         SCYC_YYY1_YYY2_YYY3   if the forcing evolves cyclically between year YYY1 and YYY2
#                         ! as long as actual year < YYY1 and then shows a regular date
#                         ! increase (returned value = input value) 
#      or YYY1            if the forcing is constant over the simulation
# 
#
  YEAR_EFF () {
# ========
  YEAR=$(printf %02d $((10#$1)))
  TYPE=$2
  # Defaut
  YYYY=$TYPE
  # Otherwise
  TYPE_CHP1=$( echo $TYPE  | cut -b 1-4 )
  yydeb=$( echo $TYPE  | cut -b 6-9 )
  yyfin=$( echo $TYPE  | cut -b 11-14 )
  case ${TYPE_CHP1} in
      "SCEN"|"SCED")
          if [ $YEAR -gt ${yydeb} ] ; then
              if [ $YEAR -lt ${yyfin} ] ; then
		  YYYY=$YEAR
              else YYYY=$yyfin ; fi
          else YYYY=$yydeb ; fi  
	  [ ${TYPE_CHP1} = "SCED" ] && YYYY=$(((10#$YYYY+5)/10*10))
	  ;;
      "SCEC")
          if [ $YEAR -ge ${yydeb} -a $YEAR -le ${yyfin} ] ; then
              YYYY=$YEAR
          else YYYY="CLIM" ; fi  ;;
      "SCYC")
	  INIYEAR=$(echo $INIDATE | cut -b 1-4)
          [ $YEAR -lt $INIYEAR ] && YEAR=$INIYEAR
	  # [ $YEAR -lt $INIYEAR ] && \
	  #     echo "YEAR_EFF with SCYC doesn't handle YEAR < INIDATE" >&2 && exit 1
	  CYCLE=$(( 10#$yyfin - 10#$yydeb + 1 ))
	  yyy3=$( echo $TYPE  | cut -b 16-19 )
	  if [ -z "$yyy3" -o $YEAR -lt $yydeb ] ; then
	      YYYY=$(( 10#$yydeb + ( 10#$YEAR - 10#$INIYEAR ) % 10#$CYCLE ))
	  else YYYY=$YEAR ; fi
	  ;;
  esac
  echo $YYYY ; }
  
# ===============================================================
# -- Substitute pattern with newstring in the string name
#      could be easily done in bash by ${name/$pattern /$newstring}
  SUBS () {
# =========
  name=$1
  pattern=$2
  newstring=$3
  echo "$( echo $name | sed -e s/$pattern/$newstring/g )" ;
  }
  
# ===============================================================
# -- Substitute patterns with new strings in the first argument string
#    e.g $(SUBS a_YYYY_MM YYYY 1980 MM 04)
  SUBM () {
# =========
  typeset name=$1 ; shift
  typeset pattern=""
  typeset newstring=""
  while [ $# -ge 2 ] ; do
      pattern="$1" ; shift ; newstring="$1" ; shift
#      name=${name/$pattern/$newstring}
      name=$(SUBS "$name" "$pattern" "$newstring")
  done
  echo "$name"
}
  
# ===============================================================
# -- Replace strings YYYY and MM in a given string
#     If YEAR_PATTERN and/or MONTH_PATTERN is set, it replaces YYYY / MM
#     could be easily done in bash by ${file/YYYY/$year}
  NAME () {
# ========
  file=$1
  year=$2
  month=$3
  echo $( echo $file | sed -e s/${YEAR_PATTERN}/$year/g \
                           -e s/${MONTH_PATTERN}/$month/g ) ; }

# ===============================================================
# -- Replace strings YYYY and MM in a given string (the file forcing name)
#     YEAR_EFF and NAME done together
#     TYPE should be of the form : 
#         SCEN_YYY1_YYY2  if the forcing evolves between year YYY1 and YYY2
#         SCED_YYY1_YYY2  if the forcing evolves every decade between year YYY1 and YYY2
#                         ! identical to SCEN but take the nearest decade 
#      or YYY1            if the forcing is constant over the simulation
  FORCING () {
# ========
  FILE=$1
  YEAR=$2
  MONTH=$3
  TYPE=$4
  YYYY=$( YEAR_EFF $YEAR $TYPE )
  FILOUT=$( NAME $FILE $YYYY $MONTH )
  echo $FILOUT ; }

# ===============================================================
forcing_names ()
{ 
# Computes forcing filename and linkname , from their patterns, the forcing_scenario pattern, 
# and a year, month and a shift (in months, and less than 12)
# The shift is interpreted in month even if if the pattern doesn't match $MONTH_PATTERN, 
# Both names are echoed on standard output

    typeset filepattern=$1  # e.g. /home/c/cglo/cglo765/COREv2/OONLY/v10_core_yYYYY_oonly.nc
    typeset linkpattern=$2  # e.g. v10_core_yYYYY.nc; can be the empty string if no need for linkname
    typeset yearpatt=$3     # e.g. SCEN_1979_1983 - see function YEFF
    typeset IYEAR=$4 
    typeset IMONTH=$5
    IMONTH=$(printf "%02d" $((10#$IMONTH)))
    filename=$(FORCING "$filepattern" $IYEAR $IMONTH $yearpatt) 
    if [ "$linkpattern" ] ; then 
	linkname=$(NAME "$linkpattern" ${IYEAR} $IMONTH)
	echo $filename $linkname
    else 
	echo $filename ; 
    fi
}


# ===============================================================
# -- Number of days in the current month 
#     deals correctly with bissextile years
#    leap = 1  --> gregorian calendar
#         = 0  --> 365d/year calendar
MONTH_LENGTH () {
# ========
  year=$1
  month=$2
  leap=${3:-1}
  declare month_ann=(31 28 31 30 31 30 31 31 30 31 30 31)
  declare month_bis=(31 29 31 30 31 30 31 31 30 31 30 31)
# Version ksh. Ne marche pas sur PC au CNRM
#  set -A month_ann 31 28 31 30 31 30 31 31 30 31 30 31
#  set -A month_bis 31 29 31 30 31 30 31 31 30 31 30 31
  reste=$(( 10#$year % 4 ))
  reste100=$(( 10#$year % 100 ))
  reste400=$(( 10#$year % 400 ))
  if [ $reste -eq 0 ] ; then
     if [ $reste100 -ne 0 ] ; then
        biss=1
     else
        if [ $reste400 -ne 0 ] ; then
           biss=0
        else 
           biss=1
        fi
     fi
  else
     biss=0
  fi
  if [ $biss -eq 0 -o $leap -eq 0 ] ; then
     nday=${month_ann[$((10#$month-1))]}
  else 
     nday=${month_bis[$((10#$month-1))]}
  fi 
  echo $nday ; } 
# ===============================================================
# -- Number of days in the current monthstarting from day
#    leap = 1  --> gregorian calendar
#         = 0  --> 365d/year calendar
NBDAY_MONTH () {
# ========
  year=$1
  month=$2
  day=$3
  leap=${4:-1}
  nday=$( MONTH_LENGTH $year $month $leap )
  echo $((10#$nday  - 10#$day + 1)); }
#
# ===============================================================
# -- Change a variable value in the nemo namelist
change_string_ocenam () {
# =============
FILE_NAME=$1
VAR_A_MODIFIER=$2
NEW_VALUE=$3
#
sed "s/^\( *   * *${VAR_A_MODIFIER} *=\)\(.*\)$/\1 ${NEW_VALUE}/" ${FILE_NAME} > cc1
mv cc1 ${FILE_NAME}
}
#
# ===============================================================
# -- Change the date and time in a surfex text restart file
change_date_sfx () {
# =============
FILE=$1
YEAR=$2
MONTH=$3
DAY=$4
HOUR=${5:-12}

change_entry () {
awk -v type="$1" -v pattern="$2" -v value="$3" -v record=$4 \
            'BEGIN {found=0 } \
             {if ($1 != "#" && found == record ) { printf(" %s\n",value) ; found=0 } \
              else printf("%s\n",$0) ;
              if ($1 == type && $2 == pattern) {found=1} \
              else 
                if ( found > 0 && $1 != "#" ) {found+=1} \
              ; \
              }' ${FILE} > entry.tmp
   mv entry.tmp ${FILE} ; }

change_entry "&FULL" "DTCUR%TDATE" "$YEAR $MONTH $DAY" 2
change_entry "&FULL" "DTCUR%TIME" "$((10#$HOUR*3600))" 2
}


get_timestep () { 
##################################
# Gets the model time step value from any model namelist
model=$1; 
namlist=$2; 
case $model in
    arpege)  grep "TSTEP="         $namlist | sed -e 's/[\\.\\,]//g' -e 's/TSTEP=//' ;;
    surfex)  grep "XTSTEP_SURF *=" $namlist | sed -r -e 's/[\\.\\,]//g' -e 's/[[:space:]]*XTSTEP_SURF *= *//' ;;
    gelato)  grep "^ *dtt *="      $namlist | sed -e 's/\( *dtt *= *\)\([0-9]*\)\(.*\)/\2/g' ;;
    trip)    grep "^ *rdt *="      $namlist | sed -e 's/\( *rdt *= *\)\([0-9]*\)\(.*\)/\2/g' ;;
    nemo3.1) grep "^ *rdt *="      $namlist | sed -e 's/\( *rdt *= *\)\([0-9]*\)\(.*\)/\2/g' ;;
    nemo3.2|nemo) grep "^ *rn_rdt *=" $namlist | sed -e 's/\( *rn_rdt *= *\)\([0-9]*\)\(.*\)/\2/g' ;;
esac
}

change_var_in_namelist () {
###################

# changes the value of a variable in a namelist, deducing namelist syntax
# from model name
# To be improved : automatic identification of model after namelist content
namlist=$1
var=$2
val=$3
model=${4:-generic}

case $model in
    generic|gelato)  
       awk -v var=$var -v val=$val ' 
         { if ($0 ~ "^ *"var" *= *" ) printf( " %s=%s\n",var,val); else print }
     ' $namlist > $$.namlist 
       mv $$.namlist $namlist ;;
    arpege|trip|surfex) 
       change_var_in_namelist $namlist $var $val"," generic ;;
    nemo)   
       change_string_ocenam $namlist $var ${val} ;;
    oasis)   # assumes that the variable keyword appears single on a line with $ prefix
    # and that the value stand on the next (non-comment) line
       awk -v var=$var -v val=$val ' BEGIN  {ok=0  ; pr=0} 
       { if (ok == 1 && pr == 0 && $1 != "#" ) {pr=1 ; printf("   %s\n",val)}
        else { 
           printf("%s\n",$0) ; 
           if ($1 == "$"var ) {ok=1} } ; } 
        ' $namlist > $$.namlist 
       mv $$.namlist $namlist ;;
esac
}


set_lag_in_namcouple () {
#########################

# Modifies the lag value for a given model in the namcouple file,

# For all line pairs with a given restart file name RFN (such as
# "atm.nc") at a given location on first line and the "LAG=" keyword
# at another given location on any following line, this following line
# is replaced by its two first fields followed by "LAG=+$LAG".

NAMCOUPLE=$1
LAG=$2 # value of LAG to insert (without sign) e.g 1800 (seconds)
RFN=$3 # Restart file name on first line e.g "atm.nc"
DUMMY=$4
RFNPOS=6 # Restart file name field number
LAGKW="LAG=" #Keyword for the lag field
LAGKWPOS=3  # lag keyword field number

awk -v lag=$LAG -v rfn=$RFN -v rfnpos=$RFNPOS -v lagkw=$LAGKW -v lagkwpos=$LAGKWPOS '
  BEGIN {match_found = 0; len=length(lagkw) }
  {
    if ( $rfnpos == rfn ) { match_found=1 ; print $0 }
    else if (match_found == 1) # A match has not yet lead to a subsitution
            if (substr($lagkwpos,1,len) != lagkw) 
                print $0 # The current line doesn t show the keyword
            else { #substitution has to occur 
               printf "%s %s %s%s", $1, $2, "LAG=+", lag ;
               i=4 ;
               while(i<=NF) { printf " %s", $i ; i+=1 }
               printf "\n" ;
               match_found=0; # re-init 
               }
         else # No match is pending
              print $0 # Print other lines without changes
  }
' $NAMCOUPLE > $$.tmpnamc
mv $$.tmpnamc $NAMCOUPLE 
}

set_lag_in_namcouple_2 () {
#########################

# Modifies the lag value for a given model in the namcouple file,
# assuming that it shows strings like e.g. "LAG=atmosphere"

NAMCOUPLE=$1
LAG=$2 # value of LAG to insert (without sign) e.g 1800 (seconds)
DUMMY=$3
ANCHOR=$4 # Which is the symboic value to replace (e.g. surface, ocean, seaice...)
LAGKW="LAG=" #Keyword for the lag field

sed -e "s/$LAGKW$ANCHOR/${LAGKW}+${LAG}/g" $NAMCOUPLE > $$.tmpnamc
mv $$.tmpnamc $NAMCOUPLE 
}


set_coupling_period_in_namcouple () {
######################################
namcouple=$1 ;shift
period=$1 ; shift
cplres=$*
for res in $cplres
do
  awk -v rfn=$res -v period=$period '
    {if ($6 == rfn) print $1,$2,$3,period,$5,$6,$7; else print $0}
    ' $namcouple > $$.tmpnam
  mv $$.tmpnam $namcouple
done
}

nemo_forcing_filename () {
#####################################################
# Finds in Nemo NAMELIST_FILE , and in its NAMELIST (usually namsbc), 
# the surface forcing data filename root for a given VARIABLE
# Actually : select column 3 on line matching sn_VARIABLE 
# Example : "nemo_forcing_filename namelist namsbc_core tair"
#   could return : "t2" , or "t2_core", depending on the namelist
namfile=$1
nam=$2
var=$3
echo -e "/&$nam/\n+1 ,/&/p" | ed $namfile 2>/dev/null | grep sn_$var \
    | awk '{print $3}' | tr -d "\'," 
}


YYYYMMDD_plus_MM () {
# Adds a number of months to a date YYYYMMD or YYYYMM. 
# Do not check for month length (i.e. can provide a result such as feb 31st)
set +x
typeset YYYYMMDD=$1
typeset YYYY
typeset  MM
typeset DD
ADD=$2
#YYYY=${YYYYMMDD:0:4} ; MM=${YYYYMMDD:4:2} ; DD=${YYYYMMDD:6:2} 
YYYY=$(echo $YYYYMMDD| cut -c 1-4)  MM=$(echo $YYYYMMDD|cut -c 5-6) ; DD=$(echo $YYYYMMDD| cut -c 7-8) 
MM=$(( 10#$MM + 10#$ADD ))
while [ $MM -gt 12 ] ; do MM=$(( 10#$MM - 12 )) && YYYY=$(( 10#$YYYY + 1 )) ; done
while [ $MM -lt 0  ] ; do MM=$(( 10#$MM + 12 )) && YYYY=$(( 10#$YYYY - 1 )) ; done
if [ "$DD" ] ; then printf "%04d%02d%02d\n" $YYYY $((10#$MM)) $((10#$DD))
else printf "%04d%02d\n" $YYYY $((10#$MM)) ; fi
set -x
}

YYYYMMDD_plus_DD () {
# Adds a number of days to a date YYYYMMD or YYYYMM. 
# This number should be less than next month's length
#set +x
typeset YYYYMMDD=$1
typeset YYYY
typeset  MM
typeset DD
ADD=$2
YYYY=$(echo $YYYYMMDD| cut -c 1-4)  MM=$(echo $YYYYMMDD|cut -c 5-6) ; DD=$(echo $YYYYMMDD| cut -c 7-8) 
REST=$(( $(NBDAY_MONTH $YYYY $MM $DD) - 1 ))
if [ $ADD -le $REST ] ; then
    DD=$(( 10#$DD + 10#$ADD ))
else
    DD=$(( 10#$ADD - 10#$REST ))
    MM=$(( 10#$MM + 1 ))
    if [ $MM -gt 12 ] ; then
	MM=01
	YYYY=$(( 10#$YYYY + 1 ))
    fi
fi
printf "%04d%02d%02d\n" $YYYY $((10#$MM)) $((10#$DD))
#set -x
}

check_forcing_file () {
# Checks that for FILE_PATTERN arg2, and DATE_SCENARIO arg3, a forcing file exists for DATE
# arg4 (YYYYMM or YYYYMMDD), and is compatible with GEOMetry
# arg5. Returns 0 if OK. Otherwise, returns 1 and print a message 
typeset NAM=$1
typeset PAT=$2
typeset SCEN=$3
typeset DATE=$4
typeset GEOM=$5
typeset file
typeset YYYY=$(echo $DATE | cut -c 1-4)
typeset MM=$(echo $DATE | cut -c 5-6)
file=$(FORCING $PAT $YYYY $MM $SCEN)
if [ ! -r $file ] ; then 
    echo "Issue accessing forcing file $file for pattern $PAT, scenario $SCEN and date $DATE" 
    return 1
else
    [[ $NAM = GHG ]] && return 0  # No check for size on GHG files
    if [[ $NAM = BCOND ]] ; then
	pb=0
	case $GEOM in
	    *tl359* ) if [[ $file = *tl359* ]] ; then return 0 ; else 
	         wc -c $file > $$.tmp.size ; read siz bid < $$.tmp.size ; rm $$.tmp.size
		 if [ $siz == 22831104 ] ; then return 0 ; else pb=1 ; fi  ; fi ;;
	    *tl127* ) if [[ $file = *tl127* ]] ; then return 0 ; else 
	         wc -c $file > $$.tmp.size ; read siz bid < $$.tmp.size ; rm $$.tmp.size
		 if [ $siz == 3170304 -o $size -eq $((3170304 * 29)) -o $size -eq $((3170304 * 30)) -o $size -eq $((3170304 * 31)) ] ; 
		 then return 0 ; else pb=1 ; fi  ; fi ;;
	    *tl63*  ) if [[ $file = *tl63* ]] ; then return 0 ; else pb=1 ; fi ;;
	    MAD*|EUC50  ) if [[ $file = *$GEOM* ]] ; then 
		   # echo "BCOND filename does make sense; size not checked">&2; 
		   return 0 ; 
		else 
		   pb=1 ; fi ;;
            * ) echo "Cannot yet check BCOND filename ($file) nor size for geometry $GEOM; please report " >&2; return 0 ;;
	esac
	if [ $pb -eq 1 ] ; then 
	    echo -e "BCOND filename should match Geometry :\n\tBCOND=$file\n\tGEOM=$GEOM" ; 
	    return 1 ; 
	fi
    fi
    [[ $NAM = ATM ]] && return 0 # No check for size on atmospheric forcing files
    # For other cases, check file size vs geometry (assuming ieee format and TL truncation)
    wc -c $file > $$.tmp.size
    read siz bid < $$.tmp.size ; rm $$.tmp.size
    case $GEOM in
	*127* ) refsize=98296  ;;
	*63*  ) refsize=24936  ;;
	*MAD12*  ) refsize=497672  ;;
        * ) echo "Cannot check size for file $file and geometry $GEOM " ; return 0 ;;
    esac
    if [ $NAM == VOL ] ; then 
	case $GEOM in
	    *127* ) refsize=520  ; altsize=98296 ;;
	    *63*  ) refsize=264  ;;
            * ) echo "Cannot check size for file $file and geometry $GEOM " ; return 1 ;;
	esac
    fi
    if [ $NAM == OZO ] ; then 
	case $GEOM in
	    *l31*  ) levels=31  ;;
	    *l60*  ) levels=60  ;;
	    *l91*  ) levels=91  ;;
            * ) echo "Cannot check size for file OZO $file and geometry $GEOM : cannot guess level numbers" ; return 0 ;;
	esac
	refsize=$(( 10#$refsize * levels ))
    fi
    if [ $NAM == AER ] ; then 
	case $GEOM in
	    *127* ) refsize=98296  ;;
            * ) echo "Cannot check size for $NAM file $file and geometry $GEOM " ; return 1 ;;
	esac
    fi
    if [ $siz -ne $refsize ] ; then
	if [ ! -z "$altsize" ] ; then 
	    if [ $siz -ne $altsize ] ; then 
		echo "$NAM file $file has wrong size ($siz) for geometry $GEOM (should be $refsize or $altsize)" 
		return 1
	    else return 0 ; 
	    fi
	else
	    echo "$NAM file $file has wrong size ($siz) for geometry $GEOM (should be $refsize)" 
	fi
    else
	return 0
    fi
    fi
}

get_sets () { 
# Memorisation de la valeur des set -x et set -v dans deux variables
[[ $- = *v* ]] && vset="-v" || vset=+v
[[ $- = *x* ]] && xset="-x" || xset=+x 
[[ $- = *e* ]] && eset="-e" || eset=+e 
}

restore_sets () { 
# En pratique, ca ne change rien dans l'env de l'appellant. Donc, faire la meme chose directement
set $vset $xset $eset
}

# 
restart_name () {
typeset pattern=$1
typeset substring=$2
typeset filename=$3
typeset numregexp=$4
# Instantiate value of SUBSTRING in PATTERN with the number extracted from $FILENAME 
# using $NUMREGEXP. As a special case, if NUMREGEXP do not 
# match $FILENAME, replaces _SUBSTRING with empty string. This applies to Nemo 
# conventions on the name of input restarts (either piecewise of a single one)
typeset rep
rep=$(echo $filename | sed -r "s/$numregexp/\1/")
if [ "$rep" = $filename ] ; then 
    # No match
    echo $(SUBS $pattern _$substring "")
else
    echo $(SUBS $pattern $substring $rep )
fi
}


# ===============================================================
# -- Either check that Surfex forcing files do exist or erase them
do_forcing_fields () {
# =============
action=$1
internal_loop=$2 ; shift
fields=$* # e.g. SST, SSS ...
for field in $fields
do
    var=\$FOR$field
    eval val=$var
    if [ $val ] ; then 
	files=""
	# Build input files 4-plet and test existence
        files=""
        [ $internal_loop -eq 1 ] && files="${field}_PREC ${field} ${field}_SUIV  ${field}_SUIV2"
        i=0
        while [ $i -lt 14 ] ; do
            files=$files" "${field}_$( printf "%02d" $i)
            i=$(( i + 1 ))
        done
	for f in $files ; do 
	    if [ $action = check ] ; then 
		if [ ! -f $f ] ; then 
		    echo "For forcing $field : file $f is missing - abort" 
		    exit 1
		fi
	    elif [ $action = erase ] ; then 
		rm -f $f
	    else 
		echo "Unknown action $check" ; exit 1
	    fi
	done
    fi
done
}
# ===============================================================
# -- Tell if, during a run of duration NMONTH which started at
# RESDATE, at least one of the months is a mutliple of  
# SAVE_PERIOD (expressed in months, and counting from INIDATE)
#
# Used for deciding if an XIos incremental file should be backuped
# at frequency save_period
#
  LIOXSAVE () {
# ===== LIOXSAVE inidate resdate nmonth save_period_in_month

      inidate=$1 ; resdate=$2 ; nmonth=$3 ; period=$4

      [ $period == 0 ] && echo 0 && return
      
      iniyear=${inidate:0:4}
      inimonth=${inidate:4:2}
      resyear=${resdate:0:4}
      resmonth=${resdate:4:2}
      dur1=$(( 12*(10#$resyear-10#$iniyear)+10#$resmonth-10#$inimonth ))
      dur2=$(( 10#$dur1 + 10#$nmonth ))
      mdur1=$(( 10#$dur1 / 10#$period ))
      mdur2=$(( 10#$dur2 / 10#$period ))
      if [ $mdur1 != $mdur2 ] 
      then echo 1
      else echo 0
      fi
}      

# Transforms 19800100 in 19791231
  
  normalize_date () {
      date=$1
      year=${date:0:4}
      month=${date:4:2}
      day=${date:6:2}
      [ $day==00 ] && day=31 && month=$((10#$month - 1))
      [ $month -eq 0 ] && month=12 && year=$(( 10#$year - 1))
      printf "%4d%02d%02d" $year $month $day
  }

# count the number of 29 february between two dates; the 2nd date is excluded
  nb_leap () {
    startdate=$1
    enddate=$2
    date=$startdate
    [ $(date -d "$startdate" '+%m%d') -eq 0229 ] && date=$(date -d "$startdate - 1day" '+%Y%m%d') 
    NLEAP=0
    while [ $date -lt $enddate ] ; do
       YY=$(date -d "$date" '+%Y' )
       MM=$(date -d "$date" '+%m' )
       [ ${MM} -ge 3 ] && YY=$(( YY + 1 )) 
       nbfeb=$(date -d "${YY}0301 - 1day" '+%d')
       endfeb=$(date -d "${YY}0301 - 1day" '+%Y%m%d')
       [ $nbfeb -eq 29 ] && [ $date -le $endfeb ] && [ $endfeb -lt $enddate ] && NLEAP=$(( NLEAP + 1 ))
       date=$(  date -d "$date + 1year" '+%Y%m%d' )
    done
    echo $NLEAP
  }
