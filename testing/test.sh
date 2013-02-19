#!/bin/bash
# See README in same dir.
doc="
test.sh do install and launch all the experiments defined by the param
files held by one machine-specific directory (the one which matches
\$(uname -n) )

test.sh print verbose results on its stderr : install phases output, and
relan output; it prints more synhtetic results on stdout

For now, experiments good termination is not tested.
"
#set -x
export prefix=$1
export suffix=$2
#export CM_HOME=$(cd .. ; pwd)
#export PATH=${CM_HOME}/Ext_tools/relan:$PATH
mach=$(uname -n)
#set -x
if [ -d $mach ] ; then 
    cd $mach ; mkdir logs
    test_cases=$(ls param_* | grep -v "~" | sed -e 's/param_//g')
    nb_issues=0
    for cas in $test_cases ; do
#    for cas in sfx_open_spinup cpl_med cordex ; do
	# [ $case == nemlim -o $case == cpl_glob ]  && continue
	log=logs/${cas}.log ;     > $log
	export EXPID=${prefix}${cas}${suffix}
	
	printf "Installing and launching % 30s ..." $EXPID 
	delexp $EXPID >> $log 2>&1
	./param_${cas} -noask -go >> $log 2>&1
	install_ret=$?
	[ $install_ret -ne 0 ] && \
	    nb_issues=$(( nb_issues + 1 )) && \
	    echo "problem : " && cat $log >&2 && continue
	echo " done and apparently OK"    
    done
    if [ $nb_issues -gt 0 ] ; then echo "Install or launch NOK for $nb_issues cases"
    else 
	echo "Install and relan apparently OK for all cases" ; 
    fi
    if [ $mach != vargas ] ; then qstat ; else llq ; fi
    exit $nb_issues
else
    echo "Unkown machine $mach "&& exit 1
fi
    