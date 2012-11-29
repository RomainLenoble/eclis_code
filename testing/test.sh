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
export suffix=$1
#export CM_HOME=$(cd .. ; pwd)
#export PATH=${CM_HOME}/Ext_tools/relan:$PATH
mach=$(uname -n)
#set -x
if [ -d $mach ] ; then 
    cd $mach 
    test_cases=$(ls param_* | grep -v "~" | sed -e 's/param_//g')
    for case in $test_cases ; do
	# [ $case == nemlim -o $case == cpl_glob ]  && continue
	log=${case}.log ;     > $log
	export EXPID=${case}${suffix}
	
	echo -n Installing $EXPID ...
	delexp $EXPID >> $log 2>&1
	./param_${case} -noask  >> $log 2>&1
	install_ret=$?
	[ $install_ret -ne 0 ] && \
	    nb_issues=$(( nb_issues + 1 )) && \
	    echo "problem : " && cat $log >&2 && continue
	
	echo -n " done and apparently OK; trying relan ..." 
	relan $EXPID >> $log 2>&1
	relan_ret=$?
	nb_issues=$(( nb_issues + relan_ret )) 
	[ $relan_ret -ne 0 ] && \
	    nb_issues=$(( nb_issues + 1 )) && \
	    echo "problem : " && cat $log >&2 && continue
	
	echo -e " done and apparently OK" 
    done
    if [ $nb_issues -gt 0 ] ; then echo "Install or relan NOK for $nb_issues cases"
    else 
	echo "Install and relan apparently OK for all cases" ; 
    fi
    if [ $mach != vargas ] ; then qstat ; else llq ; fi
    exit $nb_issues
else
    echo "Unkown machine $mach "&& exit 1
fi
    