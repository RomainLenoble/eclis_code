#!/usr/bin/env bash
#
export year=$1 ; export month=$2 ; export day=$3 ; export hour=$4
export file=${5:-"TRIP_RESTART.nc"}
#
(
module purge
if [[ $(uname -n) == belenos* || $(uname -n) == taranis* ]] ; then
 module load intel/2018.5.274
 module load netcdf-c/4.7.1_V2
 module load python/2.7.17
else
 module load intel
 module load netcdf-c
 module load python
fi
 python <<-EOF
#from Scientific.IO.NetCDF import NetCDFFile as ncf
from netCDF4 import Dataset as ncf
f=ncf("$file",'r+')
f.variables['date'][:] = [${year}., ${month}., ${day}., ${hour}. ]
f.close()
print("Trip_change_date : date set to %s %s %s %s"%('${year}','${month}','${day}','${hour}'))
EOF
)
