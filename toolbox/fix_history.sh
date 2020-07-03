#!/usr/bin/env bash
set -ex

cd $1
script=~/tmp/fix_history_internal.$$.sh
cat <<'EOF' > $script
	for file in $*
	do
	      ncatted -Oh \
		      -a history,global,o,c,"none" \
		      -a name,global,d,c,  \
		      -a tracking_id,global,m,c,"hdl:21.14100/$(uuidgen)" $file || \
                echo "Issue with $file"
	done
EOF
chmod +x $script

ls *.nc | xargs -n 1 -P${maxproc:-40} $script

rm $script
