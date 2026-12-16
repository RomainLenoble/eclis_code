#!/bin/bash
# Run-ahead download of ERA5 LBC (raw) and daily SST for a multi-month ECLIS experiment.
# MUST be run from the Belenos LOGIN node (only node with internet access), e.g. in tmux/screen:
#     nohup ./get_era5_ahead.sh 20120901 20130831 > get_era5_ahead.log 2>&1 &
# Nothing is downloaded by ECLIS (the job stops if the files are missing): this script must stay ahead of the jobs.
# It writes $LBCROOT/YYYY/MM/raw/.raw_ready (by era5_month.sh), the job (plugin atm_lbc_nudging with ATM_INTERPOL_GL=1)
# then interpolates raw -> $LBCROOT/YYYY/MM/$DOMAIN/lbc and writes $LBCROOT/YYYY/MM/$DOMAIN/.lbc_ready.
# The daily SST files  $SSTROOT/YYYY/MM/era5_sst_YYYYMMDD.grib  are read by sst_restart.
#
# Usage: get_era5_ahead.sh INIDATE ENDDATE [NMONTHS_AHEAD_MAX]
#   NMONTHS_AHEAD_MAX (default 3): stop downloading when that many months have a .raw_ready that is
#   not yet interpolated for $DOMAIN (no YYYY/MM/$DOMAIN/.lbc_ready), to limit disk use.
# Environment (defaults): LBCROOT=/scratch/work/lenobler/DATA/FORCING, DOMAIN=ALPX3 (domain folder watched by the throttle),
#   SSTROOT=$LBCROOT,
#   ERA5_MONTH (path of toolbox/get_era5/era5_month.sh), SST_PY (cds python), SST_SCRIPT.
# Re-running only retries what is missing.
set -u
INI=${1:?INIDATE YYYYMMDD}; END=${2:?ENDDATE YYYYMMDD}; AHEAD=${3:-3}
LBCROOT=${LBCROOT:-/scratch/work/lenobler/DATA/FORCING}
DOMAIN=${DOMAIN:-ALPX3}
SSTROOT=${SSTROOT:-$LBCROOT}
ERA5_MONTH=${ERA5_MONTH:-$HOME/code/toolbox/get_era5/era5_month.sh}
SST_PY=${SST_PY:-/home/gmgec/mrgo/lenobler/miniforge3/envs/cds/bin/python}
SST_SCRIPT=${SST_SCRIPT:-$(dirname $0)/get_era5_sst_days.py}
NSST=${NSST:-32}
export LBCROOT

CA=${REQUESTS_CA_BUNDLE:-/etc/pki/ca-trust/extracted/openssl/ca-bundle.trust.crt}
export REQUESTS_CA_BUNDLE=$CA SSL_CERT_FILE=${SSL_CERT_FILE:-$CA} CURL_CA_BUNDLE=${CURL_CA_BUNDLE:-$CA}
export SSL_CERT_DIR=${SSL_CERT_DIR:-/etc/pki/ca-trust/extracted/pem/}
export PATH=$(dirname $SST_PY):$PATH

m=$(date -d "${INI:0:6}01" +%Y%m%d)
while [ ${m:0:6} -le ${END:0:6} ] ; do
  y=${m:0:4}; mm=${m:4:2}
  # throttle: months downloaded but not yet interpolated by ECLIS
  while [ $(ls $LBCROOT/*/*/raw/.raw_ready 2>/dev/null | while read f ; do d=$(dirname $(dirname $f)); [ -f $d/$DOMAIN/.lbc_ready ] || echo x ; done | wc -l) -ge $AHEAD ] ; do
    echo "$(date) $AHEAD months waiting for interpolation, sleeping"; sleep 600
  done
  echo "$(date) === $y-$mm : LBC raw"
  bash $ERA5_MONTH $y $((10#$mm)) || { echo "ERA5 month $y-$mm failed, stopping" ; exit 1 ; }
  echo "$(date) === $y-$mm : daily SST (month + $((NSST-31))+ days of the next one)"
  # SST window of a job starting on day 1 of this month: NSST days
  start=$m
  [ "${INI:0:6}" = "${m:0:6}" ] && start=$INI
  $SST_PY $SST_SCRIPT $start $NSST $SSTROOT || { echo "SST $y-$mm failed, stopping" ; exit 1 ; }
  m=$(date -d "$m + 1 month" +%Y%m%d)
done
echo "$(date) done"
