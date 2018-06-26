#!/bin/bash
# See transpose_and_ncrcat.sh in same dir for comments
#
# (Must have a separate script in order to use xargs there for easy parallel execution)

set -x
out=$1
processed=$2
sizes=$3
dir=$4

# A regular expression to match various parts of filenames
regexp="(.*)_([0-9]{4,14})([-_])([0-9]{4,14})(.*).nc"

# 
size_ok () {
    # Test if duration between BEGIN and END is less than MAXDURATION (in months)
    local begin=$1
    local end=$2
    l=${#begin}
    if [ $l == 4 ] ; then duration=$(( (end-begin+1) *12 )) ;
    else
	ybegin=${begin:0:4} ; yend=${end:0:4} ;
	mbegin=${begin:4:2} ; mend=${end:4:2}
	if [ $l == 6 ] ; then
	    duration=$(( (yend-ybegin) *12 + mend - mbegin+1)) 
	else
	    dbegin=${begin:6:2}; dend=${end:6:2}
	    duration=$(( (yend-ybegin) *12 + mend - mbegin))
	fi
    fi
    [ $duration -le $maxduration ]
}

proche () {
    # Test if a file ending at $END and another beginning at $BEGIN
    # probably represent time continuity, either for instant or time-averaged data
    # Logic is quite heuristic !
    # Does not handle breaks inside days !
    
    local end=$1
    local begin=$2
    l=${#begin}
    if [ $l == 4 ] ; then [ $begin = $((end+1)) ]
    else
	ybegin=10#${begin:0:4} ; yend=10#${end:0:4} ;
	mbegin=10#${begin:4:2} ; mend=10#${end:4:2}
	if [ $l == 6 ] ; then
	    if [ $((ybegin)) -eq $((yend)) ]; then
		[ $((mbegin)) -eq $((mend+1)) ]
	    else
		[ $((ybegin)) -eq $((yend+1)) -a $((mend)) -eq 12 -a $((mbegin)) -eq 1 ]
	    fi
	else
	    dbegin=10#${begin:6:2}; dend=10#${end:6:2}
	    if [ $((ybegin)) -eq $((yend)) ]; then
		if [ $((mbegin)) -eq $((mend)) ]; then 
		    [  $((dbegin)) -eq $((dend)) -o $((dbegin)) -eq $((dend+1)) ]
		else
		    [ $((mbegin)) -eq $((mend+1)) -a $((dbegin)) -eq 1 -a $((dend)) -ge 28 ]
		fi
	    fi
	fi
    fi
}
		
    

cd $dir
var=$(echo $dir | cut -d "_" -f 2)
table=$(echo $dir | cut -d "_" -f 3)
maxduration=$(grep -E "^$var *$table " $sizes | awk '
    {
       # returns duration in month when $3 =e.g. 6mo or 10y
       u=substr($3,length($3)-1) ;
       if ( u=="mo" ) print substr($3,1,length($3)-2) ; 
       else print substr($3,1,length($3)-1)*12 
    }' )
echo "for $var and $table, maxduration=$maxduration"
mkdir -p $processed/$dir

do_cat () {
    # A piece of code useful at two places, further below
    [ -z "$tocat" ] && return
    if [ $nb -gt 1 ] ; then 
	name=$(echo $lastfile | sed -r -e "s/$regexp/\1_${verybegin}\3\4\5.nc/")
	ncrcat -h -H -O $tocat $out/${name}.nc
    else cp $tocat $out; fi
    mv $tocat $processed/$dir
}


files=$(ls *nc) 
tocat="" # A list of files that should be cat-ed together

for file in $files ; do
    begin=$(echo $file | sed -r -e "s%$regexp%\2%")
    end=$(echo $file | sed -r -e "s%$regexp%\4%")
    if [ -z "$tocat" ] ; then
	# init new series of files
	tocat=" $file" ; verybegin=$begin ; nb=1
    else
	# Accumulate files to cat only if max duration is not exceeded and there 
	# is some time continuity between files
	if size_ok $verybegin $end $dir && proche $previousend $begin 
	then
	    nb=$((nb+1))
	    tocat+=" $file"
	else
	    # Must break the series==create cat file
	    do_cat
	    # init new series of files
	    tocat=" $file" ; verybegin=$begin ; nb=1
	fi
    fi
    previousend=$end
    lastfile=$file
done
do_cat

if [ $(echo $(ls) | wc -w) -gt 0 ] ; then
    echo -n "some files remaining in $dir ! : "
    ls
    exit 1
else
    cd .. ; rmdir $dir
    exit 0
fi


