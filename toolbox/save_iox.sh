#!/usr/bin/env bash
# Use postxios_inc.sh to save Xios incremental outputs 

# The outputs are renamed as if the simulation was finished at date
# reached (according to DAFC in current his file)

# This means that this script cannot be used when the simulation is
# running (otherwise, the run will re-create output files rather than
# complementing the right ones)

EXPID=$1

# Use companion scripts in same dir 
dir=$(cd $(dirname $0);pwd)
script=$dir/postxios_inc.sh
pcif=$dir/pcif.py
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
python $pcif $IOXDIR/save.$DATEF ${IOXOUTARCH} ${ARCHIVE:-hendrix.meteo.fr} 1
rm $IOXDIR/save.$DATEF

