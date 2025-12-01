#!/bin/ksh
#
# Update the IOserver namelist  according 
# to the number of launched IO server processes 
# Handle both (old) xmlio_server.def and (new) XML syntax
#
set -x
namios=$1
nproc=$2
lcpl=$3
loce=$4
lsfxios=$5
lrivxios=$6
lnisios=$7
latmios=$8
#
value=false ; 
[ $nproc -gt 0 ] && value=true
sed -i -r -e "s/(.*)using_server([^2]*)([\.>]) *AUTO *([\.<])(.*)/\1using_server\2\3${value}\4\5/" $namios 
#
value=false; [ $lcpl -ne 0 ] && value=true
sed -i -r -e "s/(.*)using_oasis(.*)([\.>]) *AUTO *([\.<])(.*)/\1using_oasis\2\3${value}\4\5/" $namios 
#
if [ $lrivxios -eq 0 ] ; then 
    if [ $loce -ne 0 ] ; then
	if [ $lsfxios -eq 0 -a $latmios -eq 0 ] ; then value="oceanx"
	else value="surfex,oceanx" ; fi
    else
	if [ $lsfxios -eq 0  -a $latmios -eq 0 ] ; then value="dummy"
	else value="surfex" ; fi
    fi
else
    if [ $loce -ne 0 ] ; then
	if [ $lsfxios -ne 0 -o $latmios -ne 0 ] ; then value="trip,surfex,oceanx"
	else value="trip,oceanx" ; fi
    else
	if [ $lsfxios -ne 0  -o $latmios -ne 0 ] ; then value="trip,surfex"
	else value="trip" ; fi
    fi
fi
# For XIOS2
sed -i -r -e "s/(.*)oasis_codes_id(.*)([\.>]) *AUTO *([\.<])(.*)/\1oasis_codes_id\2\3${value}\4\5/" $namios
# FOR XIOS3
sed -i -r -e "s/(.*)clients_code_id(.*)([\.>]) *AUTO *([\.<])(.*)/\1clients_code_id\2\3${value}\4\5/" $namios
#
# When lnisios=1, NIS may play multiple roles
# Otherwise, let us clean Xios namelist from useless entries
if [ $lnisios   -eq 0 ] ; then 
    [ $lrivxios -eq 0 ] && sed -r -i -e '/trip.*\.xml/d' $namios
    [ $lsfxios  -eq 0 -a $latmios -eq 0 ] && sed -r -i -e '/arpsfx.*\.xml/d' $namios
    [ $lsfxios  -eq 0 -a $latmios -eq 0 ] && sed -r -i -e '/surfex.*\.xml/d' $namios
    [ $loce     -eq 0 ] && sed -r -i -e '/nemo.*\.xml/d' $namios
fi
echo

