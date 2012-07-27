#!/bin/sh
# Example of script computing the index number for ERA interim data 
# from year and month.
YEAR=$1
MONTH=$((10#$2))
IYDIFF=$(( $YEAR - 1958 ))
index=$(( $IYDIFF * 12 + $MONTH ))
if [ -z $3 ] ; then 
    echo $index
else
    # If a third argument is provided, it is supposed to include string NNN as 
    # a placeholder for this index number in a filename pattern, the 
    # replacement is done and provided on stdout
    # This is in line with plugin atm_nudging
    echo "${3/NNN/$index}"
fi

