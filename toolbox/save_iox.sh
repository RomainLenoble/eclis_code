#!/bin/bash
# Use postxios_inc.sh to save Xios incremental outputs before scratch cleaning

# The outputs are renamed as if the simulation was finished at date
# reached (according to DAFC in current his file)

EXPID=$1

dir=$(cd $(dirname $0);pwd)
script=$dir/postxios_inc.sh
. $dir/run_functions.sh

# Analyze which is the finished date
RELDIR=$(grep -m 1 ^$EXPID= ~/.relances/relanrc | awk ' BEGIN {FS="="} {print $2} ' )
HIS=$RELDIR/$EXPID"_his"
DAFC=$(grep -E "^DAFC" $RELDIR/$EXPID"_his" | cut -d " " -f 2)
DATEF=${DAFC:0:6}
YEARF=${DATEF:0:4}
MONTHF=${DATEF:5:2}

# Compute dir to save and target dir
IOXDIR=$(grep ^IOXDIR= $RELDIR/$EXPID.conf | awk ' BEGIN {FS="="} {print $2} ' )
IOXOUTARCH=$(grep ^IOXOUTARCH= $RELDIR/$EXPID.conf | awk ' BEGIN {FS="="} {print $2} ' )

# Let the standard script rename and move files
$script $EXPID $YEARF $MONTHF "" $IOXDIR 1 $DATEF $IOXDIR/postsave$DATEF $IOXDIR/posterase.$DATEF
set -x
# Save files
for f in $(cat $IOXDIR/postsave.$DATEF 2>/dev/null )  ; do 
    TOPUT noop $f "" ${IOXOUTARCH} $IOXDIR/ftputout.$DATEF  
done
EFPUT $IOXDIR/ftputout.$DATEF

# Erase it
rm -fR $(cat $IOXDIR/posterase.$DATEF)
