#!/usr/bin/env bash
# The set of post-processing that were used for most CMIP6 simulation with CNRM-CM
set -x

here=${scripts_dir:-$(cd $(dirname $0) ; pwd)}

module purge >/dev/null 2>&1
if [[ $(uname -n) == beaufix* ]] || [[ $(uname -n) == prolix* ]]; then
    module load intel netcdf/4.4.0 nco/4.5.5 python/3 >/dev/null 2>&1
else # assume belenos and taranis
    module load intel/2018.5.274 netcdf-c/4.7.1_V2 nco/4.6.2 python/3 >/dev/null  2>&1
fi

echo "ldd ncrcat"
ldd $(which ncrcat)

echo "ldd ncap2"
ldd $(which ncap2)

# Remove a variable that is erroneously produced by CNRM-CM6
rm -f $DATADIR/nep_*_CNRM-CM6-1_*.nc 2>/dev/null

echo -e "\nFixing ua7h & Co.\n"
time $here/fix_ua7h_and_co.sh  > $LISTINGS/fix_ua7h_and_co.out.$sji 2>&1

echo -e "\nFixing  ozone\n"
time cd $DATADIR ; echo $(ls o3_*_{CNRM-CM6-1,CNRM-CM6-1-HR}_*nc 2>/dev/null)| \
    xargs -P$maxproc $here/fix_ozone.sh  > $LISTINGS/fix_ozone.out.$sji 2>&1

echo -e "\nFixing  co23D\n"
time cd $DATADIR ; echo $(ls co23D_*_CNRM-ESM2-1_*nc 2>/dev/null)| \
    xargs -P$maxproc $here/fix_co23D.sh  > $LISTINGS/fix_co23D.out.$sji 2>&1

echo -e "\nFixing  co2s\n"
time cd $DATADIR ; echo $(ls co2s_*_CNRM-ESM2-1_*nc 2>/dev/null)| \
    xargs -P$maxproc $here/fix_co2s.sh  > $LISTINGS/fix_co2s.out.$sji 2>&1

echo -e "\nFixing  ocnBgChem -> oncBgchem\n"
time (cd $DATADIR ; echo $(ls *_O???_CNRM-ESM2-1*.nc *_E*_CNRM-ESM2-1*.nc *_HOMO???_CNRM-ESM2-1*.nc 2>/dev/null) | \
	  xargs -P$maxproc $here/fix_ocnBgChem.sh) >\
     $LISTINGS/fix_ocnBgChem_names.out.$sji 2>&1

echo -e "\nFixing  standard names"
time $here/fix_standard_names.sh $DATADIR > $LISTINGS/fix_standard_names.out.$sji 2>&1

# Fix branch_times for some experiments that were launched with wrong parameters
if [[ $EXPID =~ CNRM-ESM2-1_ssp.* ]] || [[ $EXPID =~ CNRM-ESM2-1_hist.*-1950HC.* ]] ; then
    echo -e "\nFixing  branch times"
    time $here/fix_branch_times.sh $DATADIR > $LISTINGS/fix_branch_time.out.$sji 2>&1
fi

# Fix parent_variant_label
if [[ $EXPID == *hist* || $EXPID == *abrupt* ]] ; then
    echo -e "\nFixing  parent variant label"
    time $here/fix_parent_label.sh $DATADIR > $LISTINGS/fix_parent_label.out.$sji 2>&1
fi
#
echo -e "\nAdding some attributes with value 'no parent' when they are missing"
time $here/fix_parent_none.sh $DATADIR  > $LISTINGS/fix_parent_none.out.$sji 2>&1
#
echo -e "\nDeleting  history\n"
time $here/fix_history.sh $DATADIR  > $LISTINGS/fix_history.out.$sji 2>&1
#
if [[ $EXPID == *OMIP* ]] ; then
    echo -e "\nDeleting  area variable in oce files \n"
    # This is used only for a limited number of CMIP6 experiments done
    # with a wrong Nemo binary
    cd $DATADIR ;
    time { ls *.nc | xargs -P 10 -n 1 bash -c \
          " for f ; do ncdump -h \$f | grep -q 'float area(y, x) ;' && ncks -a -O -x -v area \$f \$f ; done ; " \
          bash > $LISTINGS/fix_area_in_oce.out.$sji 2>&1 ;
		       > $LISTINGS/fix_area_in_oce.out.$sji 2>&1 ; }
fi

echo -e "\nFixing HR files\n"
time $here/postpros_CMIP6_HR.sh

if [[ $FIX_TSLAND ]] ; then
    echo -e "\nFixing  tsland\n"
    time cd $DATADIR ; echo $(ls tsland*nc 2>/dev/null)| \
        xargs -P$maxproc $here/fix_tsland.sh  > $LISTINGS/fix_co2s.out.$sji 2>&1
fi

echo -e "\nDeleting spaces in the values of some attributes"
time $here/fix_spaces_in_attrs.py -d $DATADIR -p "*.nc" -m $maxproc > $LISTINGS/fix_spaces_in_attrs.out.$sji 2>&1
