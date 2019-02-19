#!/bin/bash
# See transpose_and_ncrcat.sh in same dir for comments
#
# (Must have a separate script in order to use xargs there for easy parallel execution)

#set -x
set -e
out=$1
sizes=$2
testing==${3:-0}
hdl=${4:-"21.14100"}
dir=$5
log=$out/log/$dir ; mkdir -p $out/log ; > $log

# A regular expression to match various parts of filenames
regexp="(.*)_([0-9]{4,14})([-_])([0-9]{4,14})(.*).nc"

# 
size_ok () {
    # Test if duration between BEGIN and END is less than MAXDURATION (in months)
    local begin=$1
    local end=$2
    l=${#begin}
    if [ $l == 4 ] ; then duration=$(( (10#$end-10#$begin+1) *12 )) ;
    else
	ybegin=${begin:0:4} ; yend=${end:0:4} ;
	mbegin=${begin:4:2} ; mend=${end:4:2}
	if [ $l == 6 ] ; then
	    duration=$(( (10#$yend-10#$ybegin) *12 + 10#$mend - 10#$mbegin+1)) 
	else
	    dbegin=${begin:6:2}; dend=${end:6:2}
	    duration=$(( (10#$yend-10#$ybegin) *12 + 10#$mend - 10#$mbegin))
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
	ybegin=${begin:0:4} ; yend=${end:0:4} ;
	mbegin=${begin:4:2} ; mend=${end:4:2}
	if [ $l == 6 ] ; then
	    if [ $ybegin -eq $yend ]; then
		[ $mbegin -eq $((10#$mend+1)) ]
	    else
		[ $ybegin -eq $((10#$yend+1)) -a $mend -eq 12 -a $mbegin -eq 1 ]
	    fi
	else
	    dbegin=${begin:6:2}; dend=${end:6:2}
	    if [ $ybegin -eq $yend ]; then
		if [ $mbegin -eq $mend ]; then 
		    [  $dbegin -eq $dend -o $dbegin -eq $((10#$dend+1)) ]
		else
		    [ $mbegin -eq $((10#$mend+1)) -a $dbegin -eq 1 -a $dend -ge 28 ]
		fi
	    fi
	fi
    fi
}
		
    

cd $dir
var=$(echo $dir | cut -d "_" -f 2)
table=$(echo $dir | cut -d "_" -f 3)
grid=$(echo $dir | cut -d "_" -f 4)
#grid=$(echo $dir | sed -r -e "s/(.*)_(g.{1,2})_(.*)/\2/" )
maxduration=$(grep -E "^$var *$table " $sizes | awk '
    {
       # returns duration in month when $3 =e.g. 6mo or 10y
       u=substr($3,length($3)-1) ;
       if ( u=="mo" ) print substr($3,1,length($3)-2) ; 
       else print substr($3,1,length($3)-1)*12 
    }' )
[ -z $maxduration ] && echo "Issue : cannot get max duration for $var and $table in $sizes " >> $log && exit 1
#echo "for $var and $table, maxduration=$maxduration"

do_cat () {
    # A piece of code useful at two places, further below
    [ -z "$tocat" ] && return
    echo "Cat-ing these files of $(pwd) : $tocat "
    if [ $nb -gt 1 ] ; then 
	name=$(echo $lastfile | sed -r -e "s/$regexp/\1_${verybegin}\3\4\5/")
	ncrcat -h -H -O $tocat $out/${name}.nc 
	ncatted -h -O -a tracking_id,global,m,c,"hdl:$hdl/$(uuidgen)" $out/${name}.nc 
    else
	cp $tocat $out 
    fi
    rm $tocat 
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
	    do_cat >> $log 2>&1
	    # init new series of files
	    tocat=" $file" ; verybegin=$begin ; nb=1
	fi
    fi
    previousend=$end
    lastfile=$file
done
do_cat >> $log 2>&1

if [ $(echo $(ls) | wc -w) -gt 0 ] ; then
    echo "Issue with $var $table $grid, see $log"
    exit 1
else
    rm $log
    cd .. ; rmdir $dir
    echo "processed var/table/grid : $var $table $grid"
    exit 0
fi


