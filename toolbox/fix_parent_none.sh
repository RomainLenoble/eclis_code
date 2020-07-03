#!/usr/bin/env bash

# Set a number of parent-related attributes to 'no parent', because
# PrePARE delivered with CMOR3.3 does not conform to the CMIP6 requirements,
# and requires that they are present, with value=no_parent

# We rely on ncatted behaviour for toggle 'c' or 'create' :
#    Create variable var_nm attribute att_nm with att_val if att_nm does not yet exist.
#    If  var_nm  already has an attribute att_nm, there is no effect.
# This allow to avoid testing if these attributes are already set : no risk to overwrite them

set -x
atts="branch_method parent_activity_id parent_experiment_id parent_mip_era 
      parent_source_id parent_time_units parent_variant_label"
dir=$1
cd ${dir:-./}

command=""
for att in $atts ; do command+=" -a $att,global,c,c,\"no parent\" " ; done

set +e
echo $(ls *.nc) | xargs -n1 -P${maxproc:-40} bash -c " for f ; do ncatted -O -h $command -a tracking_id,global,m,c,\"hdl:21.14100/\$(uuidgen)\" \$f || echo issue with \$f; done ; " bash
rep=$?
echo "xargs returns $rep"

