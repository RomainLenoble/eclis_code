#!/usr/bin/env bash
doc=""" 
For all Netcdf files matching pattern arg $1, check if last
time_counter value is so large that it is probably a missing value,
and if this the case, suppress last records (using nces)
"""
pattern=${1:-"*.nc"} back=${2:-2}
if [[ $(uname -n) == belenos* || $(uname -n) == taranis* ]] ; then
  module load python/2 nco/4.6.2
else
  module load python nco >/dev/null 2>&1
fi

cat > test.py <<-EOF
	import sys
	#from netCDF4 import Dataset as ncf  : sur bfx, rend une fillValue qui donne timeOK
	from Scientific.IO.NetCDF import NetCDFFile as ncf
	f=ncf(sys.argv[1])
	#print sys.argv[1],
	if 'time_counter' in f.variables :
	    t=f.variables['time_counter']
	    if len(t) > 1 :
	      if t[-1] > 1.e+18 :
	          print 'timeNOK'
	          sys.exit(1)
	      else :
	          print 'timeOK'
	          sys.exit(0)
	    else :
	      print '0time'
	      sys.exit(0)
	else: 
	    print 'NOtime'
	    sys.exit(0)
	EOF
for f in $(ls $pattern) ; do
    #echo -n Checking $f : 
    if ! python test.py $f >/dev/null 
    then
	echo " Removing last record(s) of $f"
	mv -f $f tmp.nc
	ncea -O -F -d time_counter,1,-${back} tmp.nc $f
	rm -f tmp.nc
    fi
    #echo
done


