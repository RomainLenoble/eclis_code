#!/bin/bash
set -ex

# Get arguments
variable_1=$1
shift
variable_2=$1
shift
weight_file=$1
shift


for file_to_treat in $*; do
    # Build used names
    echo "Deal with $file_to_treat"

    # boolean to indicate if the input file has already been modified by this routine
    ncdump -h $file_to_treat | grep -q fixed_for_weight && no_change=true || no_change=false

    if $no_change; then
        # In this case, the file has already been modified by this routine.
        # The only thing that could be needed it rename it.
        echo "File already modified by this routine in a previous run."
    else
      tmp_file=${file_to_treat}.tmp.nc
      if [ "${variable_2}" = "" ]; then
        ncks $file_to_treat $tmp_file
        ncks -A $weight_file $tmp_file
        ncap2 -O -s "tmp=($variable_1*coefsfcWind)" $tmp_file $tmp_file
        ncks -C -O -x -v $variable_1,coefu,coefv,coefsfcWind $tmp_file $tmp_file
        ncrename -O -v tmp,$variable_1 $tmp_file
        ncatted -O -h -a fixed_for_weight,global,o,i,1 \
                -a tracking_id,global,m,c,"hdl:${HDL}/$(uuidgen)" $tmp_file
        rm -f $file_to_treat
        mv $tmp_file $file_to_treat
      else
        file_to_treat2=${file_to_treat/$variable_1/$variable_2}
        tmp_file2=${file_to_treat2}.tmp.nc
        ncks $file_to_treat $tmp_file
        ncks -A $file_to_treat2 $tmp_file
        ncks -A $weight_file $tmp_file
        ncap2 -O -s "tmp1=($variable_1*coefu+$variable_2*coefv)" $tmp_file $tmp_file
        ncap2 -O -s "tmp2=(-$variable_1*coefv+$variable_2*coefu)" $tmp_file $tmp_file
        ncks -C -O -x -v $variable_1,$variable_2,coefu,coefv,coefsfcWind $tmp_file $tmp_file
        cp $tmp_file $tmp_file2
        ncrename -O -v tmp1,$variable_1 $tmp_file
        ncatted -O -h -a fixed_for_weight,global,o,i,1 \
                -a tracking_id,global,m,c,"hdl:${HDL}/$(uuidgen)" $tmp_file
        ncrename -O -v tmp2,$variable_2 $tmp_file2
        ncatted -O -h -a fixed_for_weight,global,o,i,1 \
                -a tracking_id,global,m,c,"hdl:${HDL}/$(uuidgen)" $tmp_file2

        rm -f $file_to_treat
        mv $tmp_file $file_to_treat
        rm -f $file_to_treat2
        mv $tmp_file2 $file_to_treat2
      fi
    fi
done

