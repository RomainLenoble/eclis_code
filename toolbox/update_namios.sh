#!/bin/ksh
#
# Update the IOserver namelist  according 
# to the number of launched IO server processes 
# Handle both (old) xmlio_server.def and (new) XML syntax
#
namios=$1
nproc=$2
lcpl=$3
#
value=false ; 
[ $nproc -gt 0 ] && value=true
##### Nasty dirty change for testing with ionemo + xios.x
#value=false
sed -i -r -e "s/(.*)using_server(.*)([\.>]).*([\.<])(.*)/\1using_server\2\3${value}\4\5/" $namios 
#
value=false; [ $lcpl -eq 1 ] && value=true
sed -i -r -e "s/(.*)using_oasis(.*)([\.>]).*([\.<])(.*)/\1using_oasis\2\3${value}\4\5/" $namios 
