#!/bin/bash

# Used by transpose_and_ncrcat.sh. See doc there
# Launched by xargs
#
#set -x
prefix=$1
out=$2
outliers=$3
dir=$4
#
[ -z $dir ] && exit 0
cd $dir
#for file in $(ls *nc | head -n 1) ; do
for file in $(ls *nc) ; do
    vartab=$(echo $file | cut -d "_" -f 1-2)
    [ $vartab == $file ] && echo "Issue with $file" && mv $file $outliers && continue
    grid=$(echo $file | cut -d "_" -f 6)
    id=${prefix}_${vartab}_${grid}
    mkdir -p $out/$id
    [ ! -e $out/$id/$file ] && ln -sf $(pwd)/$file $out/${id}
done
echo "processed dir $dir"

