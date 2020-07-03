#!/usr/bin/env bash
set -ex
for ofile in $* ; do
    # fix values only if not already done
    ncdump -h $ofile | grep -q fixed_for_unit && continue
    # Change data scale excpet if time length is 0
    if ! ( ncdump -h $ofile | grep -q "time *=.*(0 currently)") ; then
	ncap2 -O -h -s 'co23D=co23D*44.0095/28.9644' $ofile $ofile
    fi
    ncatted -O -h \
	    -a fixed_for_unit,global,o,i,1 \
	    -a tracking_id,global,m,c,"hdl:21.14100/$(uuidgen)" $ofile
done
