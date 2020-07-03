#!/usr/bin/env bash

set -ex

correct_areacella=$1
shift

tmp_areacella="tmp_areacella.$sij.nc"
ncks $correct_areacella $tmp_areacella
ncrename -O areacella,areacellatmp $tmp_areacella

for ofile in $* ; do
    # Fix values only if not already done
    ncdump -h $ofile | grep -q fixed_for_areacella && continue
    # Change areacella values
    ncks -A $tmp_areacella $ofile
    ncap2 -O -s "areacella=areacellatmp" $ofile $ofile
    ncks -C -O -x -v areacellatmp $ofile $ofile
    ncatted -O -h \
	    -a fixed_for_areacella,global,o,i,1 \
	    -a tracking_id,global,m,c,"hdl:21.14100/$(uuidgen)" $ofile
done
