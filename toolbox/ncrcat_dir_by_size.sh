#!/bin/bash
# See transpose_and_ncrcat.sh in same dir for comments
#
# (Must have a separate script in order to use xargs there for easy parallel execution)

#set -x
set -e
pattern=${pattern:-'*.nc'}
out=$1 
max_size=$2 # in Mbytes
max_size=$(( max_size * 1000 )) #convert to kbytes
testing=$3
hdl=${4:-"21.14100"}
dir=$5 ; dir=$(cd $dir ; pwd)
log=$out/log/$(basename $dir) ; mkdir -p $out/log ; > $log

# A regular expression to match various parts of filenames
regexp="(.*)_([0-9]{4,14})([-_])([0-9]{4,14})(.*).nc"

var=$(echo $dir | cut -d "_" -f 2)
table=$(echo $dir | cut -d "_" -f 3)
grid=$(echo $dir | cut -d "_" -f 4)
cd $dir

# 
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

month_length () {
    local year=$1
    local month=$2
    month=$(printf "%02d" $month)
    case $month in
	01|03|05|07|08|10|12) echo 31 ;;
	04|06|09|11) echo 30 ;;
	02) echo 28;;
    esac
}

duration_OK (){
    # returns 0 iff the duration between both date args is near to a round value,
    # i.e. among 100y,50y,25y,10y,5y,2y,1y,6mo,2mo,1mo,1d,12h,6h,3h
    local begin=$1
    local end=$2

    l=${#begin}
    ybegin=${begin:0:4} ; yend=${end:0:4}
    dbegin="01" ; dend="01"
    hbegin="00" ; hend="00"
    nbegin="00" ; nend="00"
    [ $l -ge 6 ]  && mbegin=${begin:4:2}  && mend=${end:4:2}
    [ $l -ge 8 ]  && dbegin=${begin:6:2}  && dend=${end:6:2} 
    [ $l -ge 10 ] && hbegin=${begin:8:2}  && hend=${end:8:2} 
    [ $l -ge 12 ] && nbegin=${begin:10:2} && nend=${end:10:2}  # minutes

    # Let us round up dates when they are just shifted by the sampling frequency
    # or the date accuracy (we assume all files are at least ~ 1 month long)
    add_day=0
    add_month=0
    # Freq = mon
    [ $l -eq 6 ] && [ $mend = "12" ] && add_month=1
    # Freq = day
    [ $l -eq 8 ] && [ $dend -ge 28 ] && add_day=1
    # Freq=6h 
    [ $hbegin = "03" ] && [ $nbegin = "00" ] && hbegin=0 && nbegin=0
    [ $hbegin = "06" ] && [ $nbegin = "00" ] && hbegin=0 && nbegin=0
    [ $hend   = "21" ] && [ $nend   = "00" ] && hend=0   && nend=0 && add_day=1
    # Freq=3h 
    [ $hbegin = "01" ] && [ $nbegin = "30" ] && hbegin=0 && nbegin=0 && 
    [ $hbegin = "03" ] && [ $nbegin = "00" ] && hbegin=0 && nbegin=0
    [ $hend   = "21" ] && [ $nend   = "30" ] && hend=0   && nend=0 && add_day=1
    # Freq=1h or less
    [ $hbegin = "00" ] && nbegin="00" 
    [ $hbegin = "01" ] && hbegin="00" && nbegin="00" 
    [ $hend   = "23" ] && hend="00"   && nend="00" && add_day=1
    #
    if 	[ $add_day -eq 1 ] ; then
	if [ $dend -ge 28 ] ; then add_month=1 ; dend="01"
	else dend=$((10#$dend + 1 )) ; fi
    fi
    if 	[ $add_month -eq 1 ] ; then
	if [ $mend -eq 12 ] ; then yend=$((10#$yend + 1 )) ; mend="01"
	else mend=$((10#$mend + 1 )) ; fi
    fi
    #
    nyears=$(( yend - ybegin)) ;       nmonths=$((10#$mend - 10#$mbegin ))
    ndays=$((10#$dend - 10#$dbegin ))
    nhours=$((10#$hend - 10#$hbegin)); nminutes=$((10#$nend - 10#$nbegin ))
    #
    if [ $nyears -ne 0 ]; then
	if [ $nmonths -ne 0 ] || [ $ndays -ne 0 ] || [ $nhours -ne 0 ] || [ $nminutes -ne 0 ] ; then return 1
	else
    	    case $nyears in 
		1|2|5|10|25|50|100) return 0 ;;
		*) return 1 ;;
	    esac
	fi
	set +x
    else
	if [ $nmonths -ne 0 ] ; then
	    if [ $ndays -ne 0 ] || [ $nhours -ne 0 ] || [ $nminutes -ne 0 ]; then return 1
	    else
    		case $nmonths in 
		    1|2|3|6) return 0 ;;
		    *) return 1 ;;
		esac
	    fi
	else
	    if [ $ndays -ne 0 ] ; then
		if [ $nhours -ne 0 ] || [ $nminutes -ne 0 ]; then return 1
		else
    		    case $ndays in 
		    1) return 0 ;;
		    *) return 1 ;;
		    esac
		fi
	    else
		if [ $nhours -ne 0 ] ; then
		    if [ $nminutes -ne 0 ]; then return 1
		    else
    			case $nhours in 
			    3|6|12) return 0 ;;
			    *) return 1 ;;
			esac
		    fi
		else
		    return 1
		fi
	    fi
	fi
    fi
}

  
# tocat = last files list OK re. size and duration
# toadd = more files OK re. size, but don't know yet if OK re. duration
init_cat() {
    tocat="" ; size=0 ; tocat_begin=""
}
#
do_cat () {
    # Do the ncrcat of filelist 'tocat'
    if [ "$tocat" ] ; then 
	nb=$(echo $tocat | awk '{print NF}')
	if [ $nb -gt 1 ] ; then
	    actual_begin=$(echo $tocat | cut -d " " -f 1 | sed -r -e "s%$regexp%\2%")
	    lastfilename=$(echo $tocat | awk '{print $NF}')
	    name=$(echo $lastfilename | sed -r -e "s/$regexp/\1_${actual_begin}\3\4\5/")
	    if [ $testing -eq 0 ] ; then 
		ncrcat -h -H -O $tocat $out/${name}.nc 
		ncatted -h -O -a tracking_id,global,m,c,"hdl:$hdl/$(uuidgen)" $out/${name}.nc
	    else
		touch $out/$name"_"$tocatsize.nc
	    fi
	else
	    if [ $testing -eq 0 ] ; then 
		cp $tocat $out
	    else
		echo -e "Cat-ing these files of $(pwd) :\n\t $tocat "
		name=$(basename $tocat)
		name=${name/.nc/}"_"$tocatsize.nc
		touch $out/$name
	    fi
	fi
	rm $tocat # They should be symbolic links !
	# Reset list tocat
	init_cat
    fi
}


do_cat_add () {
    echo Call docat on list toadd=$toadd #and empty that list
    tocat=$toadd ;
    do_cat  >> $log 2>&1
    toadd=""
}


#
allfiles=" "$(ls $pattern | tr "\n" " ") # Overall list of file to be assembled
files=$allfiles # Evolving list of files which are still to be assembled
init_cat 
while [ $(echo $files | wc -w ) -gt 0 ] ; do 
    for file in $files ; do
	[ $testing -eq 1 ] && echo file=$(echo $file | cut -d "_" -f 1-2) "..." $(echo $file | cut -d "_" -f 7)
	begin=$(echo $file | sed -r -e "s%$regexp%\2%")
	end=$(echo $file | sed -r -e "s%$regexp%\4%")
	csize=$(ls -Hs $file | cut -d " " -f 1) # in kbytes
	#
	if [ $size -eq 0 ] ; then
            # evaluate the fixed size of the field (not to be added)
            ncks -O -x -v ${file%%_*} $file fixfield.nc
            fixedsize=$(ls -Hs fixfield.nc | cut -d " " -f 1)
            rm fixfield.nc
	    # First file processed for list $files -> some inits
	    tocat=" $file"; files="${files/$file/}"; size=$csize ;
	    previous_end=$end ; tocat_begin=$begin
	    tocatsize=$size
	    continue
        else
	    size=$(( size - fixedsize ))
	fi
	# Accumulate files to cat (in tocat or toadd) only if total size is not   
	# exceeded and there is some time continuity between files
	next_size=$(( size + csize ))
	[ $testing -eq 1 ] && echo next_size=$next_size
	#
	if [ $next_size -gt $max_size ] || ! proche $previous_end $begin 
	then do_cat ; toadd="" ; break ;
	else
	    toadd+=" $file" ; size=$next_size; previous_end=$end
	    if duration_OK "$tocat_begin" "$end" ; then
		echo "Move toadd list ($toadd) to tocat list ($tocat)"
		# Move toadd list to tocat list
		tocat=$tocat" "$toadd;
		tocatsize=$next_size
		# remove files OK from list to process
		for f in $toadd; do files="${files/ $f/}"; done
		toadd="";
	    else
		[ $testing -eq 1 ] && echo duration NOK "$tocat_begin" "$end" 
	    fi
	fi
	previous_end=$end
    done
done
if [ $next_size -le $max_size ] ; then 
   echo "Move residual toadd list ($toadd) to tocat list ($tocat)"
   # Move toadd list to tocat list
   tocat=$tocat" "$toadd;
   tocatsize=$next_size
   toadd=""
fi
do_cat  >> $log 2>&1
do_cat_add

if [ $(echo $(ls) | wc -w) -gt 0 ] && [ $testing -eq 0 ] ; then
    echo "Issue with $var $table $grid, see $log"
    exit 1
else
    rm $log
    cd .. ; rmdir $dir
    echo "processed var/table/grid : $var $table $grid"
    exit 0
fi


