#!/bin/bash
#
export year=$1 ; export month=$2 ; export day=$3 ; export hour=$4
export file=${5:-"TRIP_RESTART.nc"}
#
(
    module purge
    module load intel/13.1.4.183
    module load netcdf/4.3.3
    module load python/2.7.5
    python <<-EOF
	from Scientific.IO.NetCDF import NetCDFFile as ncf
	f=ncf("$file",'r+')
	f.variables['date'].assignValue([${year}., ${month}., ${day}., ${hour}. ])
	f.close()
	print("Trip_change_date : date set to %s %s %s %s"%('${year}','${month}','${day}','${hour}'))
EOF
)
