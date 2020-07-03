#!/usr/bin/env bash
# An example script to be launched by relan and which performs 
# some post-processing of an ECLIS simulation

# It will be launched either: 
#  - by relanf, so only on a single date
#  - or by relan, for a range of dates
# and should ideally nicely handle both cases

# It should :
#  - decide if there is enough data to post-process
#  - if yes, launch a batch job to do so
#     that batch job could e.g. first erase the 
#     outputs it is going to re-generate (even on the
#     archive machine), if they pre-exist
#   The batch job should have its dedicated working dir, different 
#   from the one for another launch date (as post-pro may run simultaneously)

# If the relance has been created by script 'postrel', this script can
# access the simu ".conf" file in its relance dir, named as expe.conf 
# and it has access to [NMONTH], the number of months processed by each
# simulation run.

# This example does almost nothing, yet, except checking 
# the number of monthly outputs available from the launch date
# for Nemo case

# The test could be more stringent, and for instance consider only 
# the outputs which have been created by a single run

# As an alternate case, it could e.g. decide to process only every
# available full year which ends in [DATE, DATE+NMONTH]

cd [DIRREL]
# Source simulation conf file
set +x
. expe.conf
set -x
echo "We are in a relance of postpro post1"

# When launched by Eclis as a post-pro [DATE] will hold the start 
# date of the simulation run calling for post-processing. Store it as YYYYMM
YYYYMMDD=[DATE]
RUNSTART=${YYYYMMDD:0:6}
NMONTH=[NMONTH] # Just for checking

# Initialize the date for the last outputs which have been processed 
# as the one ending just before currently processed date
last_processed_outputs_date=$((YYYYMMDD -1)) # if DD=0, this means for relan : end of the month before

# Check Nemo output dir names in simulation file transfer directory
all_months_from_dirname=$(ls -d ${FTEXP}/ocedir.* | sed -r -e s/.*ocedir.//)
newmonths=""
for d in $all_months_from_dirname ; do
    if [ $d -ge $RUNSTART ] ; then 
	newmonths+=$d" "; 
	last_processed_outputs_date=$((d + 1))"00" # which means for relan : end of month d, 
    fi; 
    lastmonth=$d
done
echo $newmonths > dates.[DATE]

# process, if there is enough outputs 
if [ $newmonths ]; then 
    # Launch a batch postpro job with some duration, and which ends by calling lrelan
    ( 
	sbatch <<-EOF
		#!/bin/ksh
		#SBATCH --verbose
		#SBATCH --job-name=[MNEMO]_$RESDATE
		#SBATCH --nodes=1
		#SBATCH --ntasks=1
		#SBATCH --cpus-per-task=1 
		#SBATCH --time=5
		#SBATCH --mem=3gb
		#SBATCH --partition=normal32
		sleep 3 ; # Needed for relan house keeping
		lrelan [MNEMO] $last_processed_outputs_date
		EOF
    ) 
fi
