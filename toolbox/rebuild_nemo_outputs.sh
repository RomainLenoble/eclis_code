#!/usr/bin/env bash
# ==================================================================================
# -- Merges Nemo outputs of the designated directory, making a smart analysis 
# of filenames (and removes files taking part in the merge )
# Make use of the scalar version of rebuild executable, or of $REBUILD if set
# Does nothing if only one file per filename pattern
# ==================================================================================

# Files to merge have name such as :
#     VALIDP_1d_18720101_18720131_grid_T_table2.2_nnnn.nc, 
# where nnnn is the proc number
# We use minimal assumptions : proc number stands between "_" and ".nc" and has 4 digits
cd ${1:-./}
shopt -s extglob
filenames=$(ls *_[0-9][0-9][0-9][0-9].nc) 
format="%04d"  # How to format proc numbers when re-numbering files from 0

if [ "$filenames" ] ; then 
    # compute file name patterns which differ only by string "_nnnn" just before ".nc"
    patterns=$(echo $filenames | awk '{gsub("_[0-9]*.nc",""); print $0}' | tr " " "\n" | sort -u )
    for pat in $patterns ; do 
	# For each pattern , build the filenames list
	tomerge=$(ls ${pat/.nc/}_*.nc)
	nproc=$(echo $tomerge | wc -w)
	if [ $nproc -gt 1 ] ; then 
	    # Launch rebuild on files list, test result, and clean input files
	    module load intel > /dev/null 2>&1
	    # $REBUILD -f -o ${pat}.nc $tomerge > /dev/null
	    # $REBUILD ${pat} $nproc
	    # if [ -z "$REBUILD" ] # REBUILD must be set for 'new' rebuild script
	    # then
      echo "&nam_rebuild" > nam_rebuild
      echo "filebase='"${pat}"'" >> nam_rebuild
      echo "ndomain="$nproc >> nam_rebuild
      echo "/" >> nam_rebuild
      #         module load intel > /dev/null 2>&1
      $REBUILD -f -o ${pat}.nc $tomerge > /dev/null
      # $(dirname $0)/rebuild_nemo -f -o ${pat}.nc $tomerge > /dev/null
 	    # else $REBUILD ${pat} $nproc ; fi
	    if [ $? -eq 0 ] ; then 
		if [ -f ${pat}.nc ] ; then  rm -f $tomerge nam_rebuild
		else echo "Issue while rebuilding $pat" >&2 ; exit 1 ; fi
	    else echo "Cannot rebuild on $pat" >&2 ; exit 1 ; fi
	fi
    done
fi
exit 0

