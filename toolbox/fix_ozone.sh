#!/bin/bash
set -ex
for ofile in $* ; do
    # fix values only if not already done
    ncdump -h $ofile | grep fixed_for_unit && continue
    ncap2 -O -h -s 'o3=o3*28.9644/47.9942' $ofile $ofile
    ncatted -O -h \
	    -a fixed_for_unit,global,o,i,1 \
	    -a tracking_id,global,m,c,"hdl:21.14100/$(uuidgen)" $ofile
done
