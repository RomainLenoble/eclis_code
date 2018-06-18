#!/bin/bash
set -x 
# Applies ncrcat across files scattered in all subdirs of a dir, taking on file per dir
# Files must have a regular naming pattern with begin and end date at filename end (see regexp)

# Assumes that ls can list these dirs in adequate order

# For now,
#  - does not handle holes in time sequences
#  - does not create new uuids for output files
#  - works sequentially

files=$(cd $1 ; ls */*nc)
mkdir -p $2 ; out=$(cd $2; pwd) ; 

patterns=ncrcat.patterns.tmp.$$
regexp=".*/(.*)_([0-9]{4,14})([-_])([0-9]{4,14}).nc"

for f in $files ; do
    pattern=$(echo $f | sed -r "s%$regexp%\1%")
    echo $pattern > $patterns
done
sort -u $patterns > $out/${patterns}.sorted
rm $patterns

module load nco

cd $1
while read pattern; do
    dirs=$(ls -d *)
    files=$(ls */${pattern}*.nc)
    first=$(echo $files | awk '{print $1}')
    begin=$(echo $first | sed -r "s%$regexp%\2%")
    last=$(echo $files | awk '{print $NF}')
    end=$(echo $last | sed -r "s%$regexp%\4%")
    ncrcat -h -H -O $files $out/${pattern}_${begin}-${end}.nc
done < $out/${patterns}.sorted

rm $out/${patterns}.sorted
