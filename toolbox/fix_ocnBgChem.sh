#!/usr/bin/env bash

set -ex

for file in $*
do
  realm=$(ncdump -h $file | grep ":realm =" )
  if [[ "${realm}" == *ocnBgChem* ]] ; then 
      ncatted -Oh \
	      -a realm,global,o,c,"ocnBgchem" \
	      -a tracking_id,global,m,c,"hdl:21.14100/$(uuidgen)" $file 
  fi
done
