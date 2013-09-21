#!/bin/bash
# ==================================================================================
# -- Merges Nemo outputs of the designated directory, making a smart analysis 
# of filenames (and removes files taking part in the merge )
# Make use of the scalar version of rebuild executable
# Does nothing if only one file per filename pattern
# ==================================================================================

# Files to merge have name such as :
#     VALIDP_1d_18720101_18720131_grid_T_table2.2_nnnn.nc, 
# where nnnn is the proc number
# We use a minimal assumption : proc number stands between "_" and ".nc"
cd ${1:-./}
shopt -s extglob
filenames=$(ls *_[0-9][0-9][0-9][0-9].nc) 
#filenames=$(ls *_+([0-9]).nc 2>/dev/null) 
if [ "$filenames" ] ; then 
    # compute file name patterns which differ only by string "_nnnn" just before ".nc"
    patterns=$(echo $filenames | awk '{gsub("_[0-9]*.nc",""); print $0}' | tr " " "\n" | sort -u )
    for pat in $patterns ; do 
	tomerge=$(ls ${pat/.nc/}_*.nc)
	if [ $(echo $tomerge | wc -w) -gt 1 ] ; then 
  	    if $(dirname $0)/rebuild_nemo -f -o ${pat}.nc $tomerge 
	    then 
		if [ -f ${pat}.nc ] 
		then  rm $tomerge 
		else echo "Issue while rebuilding $pat" >&2 ; exit 1 ; fi
	    else echo "Cannot rebuild on $pat" >&2 ; exit 1 ; fi
	fi
	#echo -n "Rebuilt: $pat" && ls -al $pat*
    done
fi
exit 0

