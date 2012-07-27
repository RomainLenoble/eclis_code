#!/bin/bash
#
# Update the IOserver namelist (usually named xmlio_server.def) according 
# to the number of launched IO server processes 
#
namios=$1
nproc=$2
if [ $nproc -gt 0 ] ; then 
    sed -e 's/using_server *=.*/using_server = .true./' $namios > $$.namtmp
else
    sed -e 's/using_server *=.*/using_server = .false./' $namios > $$.namtmp
fi
mv $$.namtmp $namios
