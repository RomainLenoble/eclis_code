#!/bin/bash
# See README in same dir.
doc="
test.sh do either 
  - install and launch all the experiments defined by the param
files held by one machine-specific directory (the one which matches
\$(uname -n) )
  - or test the good termination of theses cases (and re-launch the failed 
ones if requested). This case works only on NEC computers, yet

test.sh print verbose results on its stderr : install phases output, and
relan output; it prints more synhtetic results on stdout

For now, experiments good termination is not tested.
"
# One can add a suffix and/or prefix to case names
export prefix=$1
export suffix=$2

[ "$retry" ] && check=yes
[ "$check" = yes ] && install=no
[ "$delexp" = yes ] && install=no && retry=no && check=no 
# Should we install the experiments (empty means 'yes')
install=${install:-yes}
[ $install = yes ] && check=no
# Should we rather check their termination 
check=${check:-no}
# In case of check, should we re-launch failed cases , or may be reinstall
retry=${retry:-no} # can be 'yes', fro simple relan , or 'reinstall'
[ $check = no ] && retry=no
# Should we just delete the experiments 
delexp=${delexp:-no}

mach=$(uname -n)
[ $mach == login0 ] && mach=prefix

dirof () { 
    ENAM=$1 ;
    if [ $# -eq 2 ] ; then UHOME=$(eval echo ~$2); else UHOME=$HOME ; fi
    RELDIR=$(grep ^$ENAM= ${UHOME}/.relances/relanrc | awk ' BEGIN {FS="="} {print $2} ' ) ;
    RELDIR=${RELDIR:-${UHOME}/relances/$ENAM} ;
    if  [ -d $RELDIR ]  ; then echo $RELDIR ; return 0
    else echo "" ; return 1 ; fi
}


if [ -d $mach ] ; then 
    cd $mach ; 
    test_cases=$(ls param_* | grep -v "~" | sed -e 's/param_//g')
#    test_cases="nemlim"
    casesnb=$(echo $test_cases | wc -w)
    nb_issues=0
    mkdir -p logs
    if [ $install = yes -o $delexp = yes ] ; then 
	for cas in $test_cases ; do
	    log=logs/${prefix}${cas}${suffix}.log ;     > $log
	    export EXPID=${prefix}${cas}${suffix}
	    printf "Processing  % 30s ..." $EXPID 
	    delexp $EXPID >> $log 2>&1
	    if [ $install = yes ] ; then 
		./param_${cas} -noask -go >> $log 2>&1
		install_ret=$?
		[ $install_ret -ne 0 ] && \
		    nb_issues=$(( nb_issues + 1 )) && \
		    echo "problem : " && cat $log >&2 && continue
	    fi
	    echo " done "
	done
	if [ $nb_issues -gt 0 ] ; then echo "Install or launch NOK for $nb_issues / $casesnb cases"
	else 
	    echo "Install and relan apparently OK for all cases" ; 
	fi
	if [ $mach != vargas ] ; then [ $install = yes ] && qstat ; else llq ; fi
	exit $nb_issues
    fi

    if [ $check = yes ] ; then
	for cas in $test_cases ; do
	    caspur=$cas
	    cas=${prefix}$cas${suffix}
	    printf "%-30s " $cas
	    d=$(dirof $cas)
	    if [ "$d" -a -d $d ] ; then 
		if grep -q -i "traitement a jour" $d/${cas}_his 2>/dev/null ; then
		    echo "OK "
		else
		    if (/usr/bin/nqsII/qstat -F reqnm -l -n | grep -q ${cas}_ ) ; then
			echo "Still running"
		    else
			nb_issues=$(( nb_issues + 1 )) && echo -n "Run problem " 
			if [ "$retry" != no ] ; then 
			    log=logs/${cas}.log ; > $log
			    stop=no
			    if [ $retry = reinstall ] ; then 
				export EXPID=${cas} ; delexp $EXPID >> $log 2>&1
				./param_${caspur} -noask -nogo >> $log 2>&1
				[ $? -ne 0 ] && echo "problem : " && cat $log >&2 && stop=yes
			    fi
			    if [ $stop = no ] ; then 
				echo o | relan $cas >> $log 2>&1 
				if [ $? -eq 0 ] ; then echo -e "\tRe-launched "
				else echo -e "\tIssue when Re-launching : "&& cat $log ; fi
			    fi
			else echo ; fi
		    fi
		fi
	    else
		nb_issues=$(( nb_issues + 1 )) && echo "No RELDIR" 
	    fi
	done
	if [ $nb_issues -gt 0 ] ; then echo "Install, launch or run NOK for $nb_issues / $casesnb cases"
	else 
	    echo "Run apparently OK for all $casesnb cases" ; 
	fi
    fi
else
    echo "Unknown machine $mach "&& exit 1
fi
    