#!/bin/bash
# transfer all files of a dir matching a pattern (default= *.nc) to ARCHIVE,
# with a check on correct transfer report
#
#  - works only with ftput
#  - relies on report "FT_OK" for each correct transfer in ftput output
#  - does not (yet) check file size after transfer
#  - retry number is limited to value of arg #3 (defaults to 5)
#  - exit code is the number of non-transfered files

set -x
list_files=$1
maxtrials=${2:-5}
ftuser=$3 ; [ "$ftuser" ] && ftargs="-u $ftuser"
#
list=safe.list.$$
log=safe.log.$$
logok=safe.logOK.$$
> $log || (echo "Cannot write ancilliary file $log here; exiting now !" && exit 1)
#

# Create the current list of files to be put on archive server
tmp_list_files=safe.list_files.$$
cp $list_files $tmp_list_files

# Initialize variable for retry loop
trials=1
nb=$(wc -l $tmp_list_files)
nbOk=0

while [ $nbOK -ne $nb -a $trials -le $maxtrials ] ; do
    cat $tmp_list_files | grep ftput $ftargs -o mkdir | tee $log.$trials
    cat $log.$trials >> $log
    grep FT_OK $log | awk '{print $11}' > $logok.$trials
    cat $logok.$trials >> $logok
    while read line ; do sed "/$line/d" -i $tmp_list_files ; done < $logok.$trials
    nbOk=$(wc -l $logok)
done

#
if [ $nbOk -ne $nb ] ; then
    msg=$(echo "After $maxtrials transfer trials, transfer failure for the following files:\n+$(cat $tmp_list_files)")
    echo $msg >&2
    if [ $QCMAIL ] ; then
        subject=${subject:-"Experiment ${EXPID:-unknown} - ftput fail"}
        echo -e $msg | mail -s \"$subject\" $QCMAIL
    fi
else
    echo "Transfer successful for $nbOK files [ after $trials trial(s) ] " >&2
fi
rm -f $log $list $logok
echo $nbOK
exit $(wc -l $tmp_list_files)
