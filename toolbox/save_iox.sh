#!/bin/bash
# Use postxios_inc.sh to save Xios incremental outputs before scratch cleaning

# The outputs are renamed as if the simulation was finished at date
# reached (according to DAFC in current his file)

EXPID=$1

# Use companion scripts in same dir 
dir=$(cd $(dirname $0);pwd)
script=$dir/postxios_inc.sh
. $dir/run_functions.sh

# Analyze which is the finished date
RELDIR=$(grep -m 1 ^$EXPID= ~/.relances/relanrc | awk ' BEGIN {FS="="} {print $2} ' )
HIS=$RELDIR/$EXPID"_his"
DAFC=$(grep -E "^DAFC" $RELDIR/$EXPID"_his" | cut -d " " -f 2)

# Compute dir to save and target dir
IOXDIR=$(grep ^IOXDIR= $RELDIR/$EXPID.conf | awk ' BEGIN {FS="="} {print $2} ' )
IOXOUTARCH=$(grep ^IOXOUTARCH= $RELDIR/$EXPID.conf | awk ' BEGIN {FS="="} {print $2} ' )

# Let the standard script rename and move files
$script $EXPID $((DAFC + 1)) "" $IOXDIR $DAFC $IOXDIR/save.$DATEF 0
# Save files
files=$(cat $IOXDIR/save.$DATEF); rm $IOXDIR/save.$DATEF
for f in $files  ; do 
    TOPUT noop $f "" ${IOXOUTARCH} $IOXDIR/ftputout.$DATEF  
done
EFPUT $IOXDIR/ftputout.$DATEF

