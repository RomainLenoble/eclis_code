#!/bin/bash
# Post-process Trip2 outputs and echoes the list of post-processed files to save

# Actually, with Trip2, nothing to do except tell which files are useful and rename them according to the date
mv TRIP_DIAG.nc $1_TRIP_DIAG_$2.nc
mv TRIP_DIAG_RUN.nc $1_TRIP_DIAG_RUN_$2.nc
tar cf $1_TRIP_DIAG_$2.tar $1_TRIP_DIAG_$2.nc $1_TRIP_DIAG_RUN_$2.nc
echo $1_TRIP_DIAG_$2.tar
rm -f $1_TRIP_DIAG_$2.nc $1_TRIP_DIAG_RUN_$2.nc
