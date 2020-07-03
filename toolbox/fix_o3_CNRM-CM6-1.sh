#!/usr/bin/env bash

cd $DATADIR
time echo $(ls o3_*nc 2>/dev/null)| \
    xargs -P$maxproc $here/fix_ozone.sh  > $LISTINGS/fix_ozone.out.$sji 2>&1
