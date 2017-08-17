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
#
value=false ; 
[ $nproc -gt 0 ] && value=true
sed -i -r -e "s/(.*)using_server([^2]*)([\.>]) *AUTO *([\.<])(.*)/\1using_server\2\3${value}\4\5/" $namios 
#
value=false; [ $lcpl -eq 1 ] && value=true
sed -i -r -e "s/(.*)using_oasis(.*)([\.>]) *AUTO *([\.<])(.*)/\1using_oasis\2\3${value}\4\5/" $namios 
#
if [ $lrivxios -eq 0 ] ; then 
    if [ $loce -eq 1 ] ; then
	if [ $lsfxios -eq 0 ] ; then value="oceanx"
	else value="surfex,oceanx" ; fi
    else
	if [ $lsfxios -eq 0 ] ; then value=""
	else value="surfex" ; fi
    fi
else
    if [ $loce -eq 1 ] ; then
	if [ $lsfxios -eq 1 ] ; then value="trip,surfex,oceanx"
	else value="trip,oceanx" ; fi
    else
	if [ $lsfxios -eq 1 ] ; then value="trip,surfex"
	else value="trip" ; fi
    fi
fi
sed -i -r -e "s/(.*)oasis_codes_id(.*)([\.>]) *AUTO *([\.<])(.*)/\1oasis_codes_id\2\3${value}\4\5/" $namios 
#
[ $lrivxios -ne 1 ] && sed -r -i -e '/trip.*\.xml/d' $namios
[ $lsfxios -ne 1 ] && sed -r -i -e '/arpsfx.*\.xml/d' $namios
[ $loce     -ne 1 ] && sed -r -i -e '/nemo.*\.xml/d' $namios
echo

