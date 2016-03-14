#!/bin/bash
#
year=$1 ; month=$2 ; day=$3 ; hour=$4
file=${5:-"TRIP_RESTART.nc"}
#
module load python/2.7.5 
python <<-EOF
	from Scientific.IO.NetCDF import NetCDFFile as ncf
	f=ncf("$file",'r+')
	f.variables['date'].assignValue([${year}., ${month}., ${day}., ${hour}. ])
	f.close()
	print("Trip_change_date : date set to %s %s %s %s"%('${year}','${month}','${day}','${hour}'))
EOF
