#!/usr/bin/env bash
# transfer all files of a dir matching a pattern (default= *.nc) to ARCHIVE,
# with a check on correct transfer report
#
#  - works only with ftput
#  - relies on report "FT_OK" for each correct transfer in ftput output
#  - does not (yet) check file size after transfer
#  - retry number is limited to value of arg #3 (defaults to 5)
#  - exit code is the number of non-transfered files

set -x
working_directory=$PWD
source=$(cd $1; pwd)
dest=$2
maxtrials=${3:-5}
pattern=${4:-"*.nc"}
ftuser=$5 ; [ "$ftuser" ] && ftargs="-u $ftuser"
#
list=$working_directory/safe.list.$$
log=$working_directory/safe.log.$$
logok=$working_directory/safe.logOK.$$
> $log || (echo "Cannot write ancilliary file $log here; exiting now !" && exit 1)
#
machine=beaufixtransfert7 ; [[ $(uname -n) == prolix* ]] && machine=prolixtransfert7
#
# Init loop on max trials
files=$(cd $source; ls $pattern) ; trials=1 ; nb=$(echo $files | wc -w )

# Create a unique text file containing the list of files to be put
ftput_text_files_name=$working_directory/safe.ftput_filenames.txt.$$
#
nbOK=0
trials=1
while [ $nb -gt 0 -a $trials -le $maxtrials ] ; do
    # Launch one put for all files
    for f in $files; do echo "$source/$f $dest/$f" | tee -a ${ftput_text_files_name}; done
    ssh ${machine} "cat ${ftput_text_files_name} | ftput $ftargs -o mkdir" | tee $log 2>&1
    # Check which succeed
    grep FT_OK $log | awk '{print $11}' | sed -r -e "s%.*:$dest/%%" > $logok
    rest=""
    for f in $files ; do
	if ! grep -q "^$f$" $logok
	then rest+=" $f";
	else nbOK=$((nbOK + 1))
	fi;
    done
    files=$rest ; trials=$(( trials + 1 )) ; nb=$(echo $files | wc -w )
    rm -f ${ftput_text_files_name}
done
#
if [ $nb -gt 0 ] ; then
    echo "After $maxtrials transfer trials, transfer failure for files $rest of directory $source" >&2
else
    echo "Transfer successful for $nbOK files from directory $source [ after $trials trial(s) ] " >&2
fi
rm -f $log $list $logok
echo $nbOK
exit $nb
