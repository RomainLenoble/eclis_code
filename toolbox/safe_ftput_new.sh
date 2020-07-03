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
list_files=$1
ftuser=$2 ; [ "$ftuser" ] && ftargs="-u $ftuser"
maxtrials=${3:-5}
#
log=safe.log.$$
logok=safe.logOK.$$
> $log || (echo "Cannot write ancilliary file $log here; exiting now !" && exit 1)
#

# Create the current list of files to be put on archive server
tmp_list_files=safe.list_files.$$
cp $list_files $tmp_list_files

# Initialize variable for retry loop
trials=1
nb=$(cat $tmp_list_files | wc -l)
nbOk=0

while [ $nb -gt 0 -a $trials -le $maxtrials ] ; do
    cat $tmp_list_files | ftput $ftargs -o mkdir 2>&1 | tee -a $log
    grep FT_OK $log | awk '{print $11}' | awk --field-separator "/" '{print $NF}' >> $logok
    while read line ; do  sed "/$line/d" -i $tmp_list_files ; done < $logok
    nbOk=$(cat $logok | wc -l)
    nb=$(cat $tmp_list_files | wc -l)
    trials=$(( trials + 1 ))
done

trials=$(( trials - 1 ))

#
if [ $nb -gt 0 ] ; then
    msg=$(echo "After $maxtrials transfer trials, transfer failure for the following files:\n+$(cat $tmp_list_files)")
    echo $msg >&2
    if [ $QCMAIL ] ; then
        subject=${subject:-"Experiment ${EXPID:-unknown} - ftput fail"}
        echo -e $msg | mail -s "$subject" $QCMAIL
    fi
else
    echo "Transfer successful for $nbOK files [ after $trials trial(s) ] " >&2
fi
rm -f $log $tmp_list_files $logok
echo $nbOk
exit $nb
