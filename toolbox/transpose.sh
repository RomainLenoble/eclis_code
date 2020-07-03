#!/usr/bin/env bash

# Used by transpose_and_ncrcat.sh. See doc there
# Launched by xargs
#
#set -x
prefix=$1
out=$2
outliers=$3
pattern=${4:-"*nc"}
dir=$5
#
[ -z $dir ] && exit 0
cd $dir
#for file in $(ls *nc | head -n 1) ; do
for file in $(ls $pattern) ; do
    if [ ${UPOSTPRO:-no} = no ] || [[ $UPOSTPRO != *cordex* ]] ; then
        if [ ${PROJECT:-"default"} = "ALADIN" ] ; then
            var=$(echo $file | cut -d "_" -f 1)
            freq=$(echo $file | cut -d "_" -f 7)
            vartab=$var"_"$freq
            grid=$(echo $file | cut -d "_" -f 2)
        else
	        vartab=$(echo $file | cut -d "_" -f 1-2)
	        grid=$(echo $file | cut -d "_" -f 6)
	    fi
    else
	    # Cordex filename patterns
	    var=$(echo $file | cut -d "_" -f 8)
	    freq=$(echo $file | cut -d "_" -f 7)
	    vartab=$var"_"$freq
	    grid=
    fi
    if [[ $file == *_fx.nc || $file == *_fix.nc ]] &&  [ ${UPOSTPRO:-no} != no ] ; then
	    cp $file $out # Could do a 'mv', but this causes a crash in case of re-launch
    else
	    [ $vartab == $file ] && echo "Issue with $file" && mv $file $outliers && continue
	    id=${prefix}_${vartab}_${grid}
	    mkdir -p $out/$id
	    [ ! -e $out/$id/$file ] && ln -sf $(pwd)/$file $out/${id}
    fi
done
echo "processed dir $dir"

