#!/usr/bin/env bash
set -ex
for ofile in $* ; do
    # fix values only if not already done
    ncdump -h $ofile | grep -q fixed_for_tsland && continue
    # Change values of some attributes for tsland
    if ! ( ncdump -h $ofile | grep -q "mip_era *= *CMIP6") ; then
        if ! ( ncdump -h $ofile | grep -q "mip_era *=.*") ; then
            ncatted -O -h -a mip_era,global,a,c,CMIP6 $ofile
        else
            ncatted -O -h -a mip_era,global,m,c,CMIP6 $ofile
        fi
    fi
    if ! ( ncdump -h $ofile | grep -q 'further_info_url *= *https://furtherinfo.es-doc.org/CMIP6') ; then
        mipera=`ncdump -h $ofile | grep ": *mip_era *=" | grep -o '".*"'| sed s/\"//g`
        institutionid=`ncdump -h $ofile | grep ": *institution_id *=" | grep -o '".*"'| sed s/\"//g`
        sourceid=`ncdump -h $ofile | grep ": *source_id *=" | grep -o '".*"'| sed s/\"//g`
        expid=`ncdump -h $ofile | grep ": *experiment_id *=" | grep -o '".*"'| sed s/\"//g`
        subexpid=`ncdump -h $ofile | grep ": *sub_experiment_id *=" | grep -o '".*"'| sed s/\"//g`
        variantlabel=`ncdump -h $ofile | grep ": *variant_label *=" | grep -o '".*"'| sed s/\"//g`
        furtherinfourl="https://furtherinfo.es-doc.org/$mipera.$institutionid.$sourceid.$expid.$subexpid.$variantlabel"
        if ! ( ncdump -h $ofile | grep -q "further_info_url *=.*") ; then
            ncatted -O -h -a further_info_url,global,a,c,$furtherinfourl $ofile
        else
            ncatted -O -h -a further_info_url,global,m,c,$furtherinfourl $ofile
        fi
    fi
    ncatted -O -h \
	    -a fixed_for_tsland,global,o,i,1 \
	    -a tracking_id,global,m,c,"hdl:21.14100/$(uuidgen)" $ofile
done
