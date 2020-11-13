#!/usr/bin/env bash
set -ex
# Comments below use these argument names :
dummy1=$1  
ioxdir=$2
dummy2=$3
ftios=$4

# This script moves all incremental files contained
# in dir IOXDIR, to dir FTIOS, except those of zero duration
# This, for an aggregation step to  be done at simulation's end
# This correponds to ECLIS option LIOXYEARLY=1

# two arguments above are here for upward compatibility purpose

#
file_OK () {
    # Identify if a file doesn't have  a zero-sized time axis.
    [ $1 == dummy.nc ] && return 0
    time_length=$(ncdump -h $1 | grep "time =" | sed -r -e 's/.*\(([0-9]*).*/\1/')
    return $(test $time_length -ne 0 )
}

init_file_OK () {
    #
    # ncdump needs machine-dependant libraries
    module purge
    if [[ $(uname -n) == beaufix* ]] || [[ $(uname -n) == prolix* ]]; then
        module load intel/16.1.150 intelmpi/5.1.2.150
        if [[ $(uname -n) == *login* ]]; then  
            module load netcdf-c/4.4.0_par_giec hdf5/1.8.16_par_thrsaf szip/2.1  zlib/1.2.8
        else # assume it is beaufixtransfer or prolixtransfert
	    module load netcdf-c/4.4.0_transf hdf5/1.8.16_transf szip/2.1_transf  zlib/1.2.8_transf
        fi
    else
        module load intel/2018.5.274 intelmpi/2018.5.274 python/2.7.17 netcdf-c/4.7.1_V2 phdf5/1.8.18 szip/2.1.1 zlib/1.2.11
    fi
}

mkdir -p $ftios ; rm -f $ftios/*
cd $ioxdir ; files=$(ls) ; 
init_file_OK
for file in $files; do
    # delete empty file and carry on
    #if  ! file_OK $file ; then	rm $file; continue; fi
    mv $file $ftios
done


