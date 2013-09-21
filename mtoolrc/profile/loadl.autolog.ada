#@ job_name = mt[this:count]
#@ job_type = serial
#@ shell = /bin/ksh
#@ output = [this:output]
#@ error = [this:output]
#@ cpu_limit = 0:05:00
#@ wall_clock_limit = 0:10:00
#@ queue
