#!/bin/bash
set -ex

# Get arguments
variable_in_1=$1
variable_in_2=$2
variable_out=$3
file_pattern=$4
output_log=$5


variables_in_1_list=$(cd $DATADIR ; echo $(ls "$variable_in_1*$file_pattern" 2>/dev/null))
nb_variables_in_1_list=$(cd $DATADIR ; echo $(ls "$variable_in_1*$file_pattern" | wc -l))
variables_in_2_list=$(cd $DATADIR ; echo $(ls "$variable_in_2*$file_pattern" 2>/dev/null))
nb_variables_in_2_list=$(cd $DATADIR ; echo $(ls "$variable_in_2*$file_pattern" | wc -l))

if [[ nb_variables_in_1_list!=nb_variables_in_2_list ]]; then
    echo "Cannot deal with a different number of files for var $variable_in_1 ($nb_variables_in_1_list) and $variable_in_2 ($nb_variables_in_2_list)."
else
    # Loop on files to be done
    file_variable_in_1="$variable_in_1"
    file_variable_in_2="$variable_in_2"
    file_variable_out="$variable_out"
    ncks $file_variable_in_1 $file_variable_out
    ncks -A $file_variable_in_2 $file_variable_out
    ncap2 -O -s "$variable_out=($variable_in_1/$variable_in_2)" $file_variable_out $file_variable_out
    ncks -C -O -x -v $variable_in_1,$variable_in_2 $file_variable_out
    ncrename -O -v $variable_out,$variable_in_1 $file_variable_out
        ncatted -O -h \
	    -a fixed_for_weight,global,o,i,1 \
	    -a tracking_id,global,m,c,"hdl:21.14100/$(uuidgen)" $file_variable_out
fi
