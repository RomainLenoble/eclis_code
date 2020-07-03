#!/usr/bin/env bash

# Update a Gelato naemlist regarding the flag which drives the construction of an inital state

# Assumes that the namelist is it first arg and that flag is arg #6 , 
# as e.g. in :
#    $0 ${ICENAM} $YEAR $MONTH $DAY $NDAY $ICE_RESTART


mk=0 ; 
[[ $6 == *false* ]] && mk=1
[[ $6 = 0 ]]        && mk=1
sed -r -i $1 -e "s/^ *nmkinit *=.*$/nmkinit = $mk/"
