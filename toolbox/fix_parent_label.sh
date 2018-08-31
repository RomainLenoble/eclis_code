#!/bin/bash

# Change the value of parent_variant_label if experiment needs it :
# must be a hist* experiment, must have a parent, with wrong number

# Put then same variant_label as the experiment itself except for
# realization index, which is assumed to be 1 for 

dir=$1
cd $dir
files=$(ls *.nc)

firstfile=$(echo $files | cut -d " " -f 1)
set -ex

# Check that experiment is a member of a kind of historical simulation
exp=$(echo $firstfile | cut -d "_" -f 3-4 )
[[ $exp != *hist* ]] && exit 0

# Check if experiment has realization index > 1
r=$(echo $firstfile | cut -d "_" -f 5 | sed -r -e 's/r([0-9]*)i.*/\1/')
[ -z $r ] && exit 0  # no variant label identified
[ $r = 1 ] && exit 0 # variant label indicate that no change is needed (because
# the error is parent_variant_label we want to correct was to put the same value as child when child has r > 1)

# Check if experiment as a parent , and with a wrong realization index (> 1)
pvl=$(ncdump -h $firstfile | grep parent_variant_label | sed -r -e 's/.*"(r.*i.*p.*f.*)".*/\1/')
pr=$(echo $pvl | sed -r -e 's/r([0-9]*)i.*/\1/')
[ -z $pr ] && exit 0
[ $pr -eq 1 ] && exit 0

# New parent variant label
newpvl=$(echo $pvl | sed -r -e 's/r[0-9]*(.*)/r1\1/')


echo $files | xargs -P$maxproc bash -c " for f ; do ncatted -O -h -a parent_variant_label,global,m,c,${newpvl} -a tracking_id,global,m,c,\"hdl:21.14100/\$(uuidgen)\" $dir/\$f ; done ; " bash

# Fix all files : 4 minutes on one proc for 500 files
