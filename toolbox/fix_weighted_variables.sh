#!/bin/bash
set -ex

# Get arguments
variable_in_1=$1
shift
table_in_1=$1
shift
variable_in_2=$1
shift
table_in_2=$1
shift
variable_out=$1
shift
table_out=$1
shift

for file_to_treat in $*; do
    # Build used names
    echo "Deal with $file_to_treat"

    weight_file_tmp=$(echo ${file_to_treat/${variable_in_1}/${variable_in_2}})
    weight_file=$(echo ${weight_file_tmp/${table_in_1}/${table_in_2}})
    weighted_file_tmp=$(echo ${file_to_treat/${variable_in_1}/${variable_out}})
    weighted_file=$(echo ${weighted_file_tmp/${table_in_1}/${table_out}})

    # boolean to indicate if the input and output files have the same name
    [[ "$file_to_treat" = "$weighted_file" ]]&& has_same_name=true||has_same_name=false

    # boolean to indicate if the input file has already been modified by this routine
    ncdump -h $file_to_treat | grep -q fixed_for_weight && no_change=true || no_change=false

    if $no_change; then
        # In this case, the file has already been modified by this routine.
        # The only thing that could be needed it rename it.
        if $has_same_name; then
            echo "File already modified by this routine in a previous run."
        else
            cp -f $file_to_treat $weighted_file
        fi
    else
        # In this case, the file must be weighted.
        if $has_same_name; then
            weighted_file_final=$weighted_file
            weighted_file="$weighted_file_final.tmp.nc"
        fi

        [[ -f "$weighted_file" ]]&& rm -f $weighted_file

        [[ "$variable_out"="$variable_in_1" ]]&& variable_out="tmp_$variable_in_1"

        nb_weight_files=$(echo $(ls "$weight_file" | wc -l))
        # Test that there is only one weight file
        if (nb_weight_files==1); then
            # Modify the file
            ncks $file_to_treat $weighted_file
            ncks -A $weight_file $weighted_file
            ncap2 -O -s "$variable_out=($variable_in_1/$variable_in_2)" $weighted_file $weighted_file
            ncks -C -O -x -v $variable_in_1,$variable_in_2 $weighted_file $weighted_file
            ncrename -O -v $variable_out,$variable_in_1 $weighted_file
            ncatted -O -h -a fixed_for_weight,global,o,i,1 \
                -a tracking_id,global,m,c,"hdl:21.14100/$(uuidgen)" $weighted_file
        fi

        if $has_same_name; then
            rm -f $weighted_file_final
            mv $weighted_file $weighted_file_final
        fi
    fi

done

