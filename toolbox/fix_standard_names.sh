#!/usr/bin/env bash
# Change the standard name in NetCDF file contained in dir arg#1 and
# which name starts with a variable name found in first column of file
# standard_names_27 colocated with current script
# New standard name is found in 2nd column of same file
#
set -ex 
cd $1
here=$(dirname $0)
list=$here/standard_names_27
#
script=~/tmp/$$_fix_stdname 
cat > $script <<-'EOF'
	#!/usr/bin/env bash
	file=$1
	new_standard_name=$2
	var=$(echo $file | cut -d "_" -f 1)
	ncatted -Oh \
		-a standard_name,$var,o,c,"$new_standard_name" \
		-a tracking_id,global,m,c,"hdl:21.14100/$(uuidgen)" $file 
	EOF
chmod +x $script
#
to_process=""
while read var stdname27 rest ; do
    for file in $(ls ${var}_*.nc 2>/dev/null); do
	to_process+=" $file $stdname27"
    done
done < $list
# Cannot write it simply because to-process may be too long a list for []
#[ ! -z $to_process ] && echo $to_process | xargs -n2 -P$maxproc $script
if [[ ${#to_process} -gt 1 ]]
then
    tmpf=/tmp/fix_standard_name.sh.$$
    echo $to_process > $tmpf
    [ -s $tmpf ] && cat $tmpf | xargs -r -n2 -P${maxproc:-20} $script
fi

rm $script $tmpf
