#!/bin/ksh
# CNRM-CM5
# Tuning of scripts and functions to the site running the model
# This file must be sourced before run_functions.sh
# SS - Oct 2010


meteo_france_tuning() {
    export ARCHIVE=cougar
    export FTP=ftp 
    export FTGET=ftget
    export FTPUT=ftput
    export JOBACCT="/usr/local/bin/ja | jafilter.pl"
    export SITEMPIPROGINF=no
    }

ncftget () {
    # Emulates Meteo-France's ftget using ncftpget (www.ncftp.com):
    # Receives lines on stdin, which each quotes a path on remote
    # machine (file to fetch) and a path on the local machine (target)
    # Uses a loop of ncftpget with login info from file ~/.ncftp/$ARCHIVE.cfg
    tmpd=$$.ncftp.tmpdir ; rm -fR $tmpd ; mkdir -p $tmpd ; 
    while read remote local foo ; do
        ncftpget -V -f ~/.ncftp/$ARCHIVE".cfg" $tmpd $remote
        got=$tmpd/$(basename $remote) 
        [ ! -f $got ] && echo "Issue copying to $local" && exit 1
        mv $got $local 
    done
    rm -fR $tmpd
}

ncftput () {
    # Send files using ncftpput (www.ncftp.com) 
    # With arguments : copy local file arg1 to file arg2 on $ARCHIVE
    # Without argument : uses each file of stdin as for arg1 and arg2 above
    if [ $# -eq 0 ] ; then ncftput_file 
    else echo $1 $2 | ncftput_file ; fi
}

ncftput_file () {
    # Emulates Meteo-France's ftput using ncftpput (www.ncftp.com) :
    # Receives lines on stdin, which each quotes a path on local
    # machine (file to put) and a path on the remote machine (target)
    # Uses a loop of ncftpput with login info from file ~/.ncftp/$ARCHIVE.cfg
    tmpd=$$.ncftp.tmpdir ; rm -fR $tmpd ; mkdir -p $tmpd 
    while read local remote foo ; do
        put=$tmpd/$(basename $remote)
	[ ${local:0:1} != "/" ] && local=`pwd`/$local
        ln -s $local $put
        ncftpput -V -f ~/.ncftp/$ARCHIVE".cfg" -S tmp $(dirname $remote) $put
        rep=$?
        rm $put
        [ ! $rep ] && return $rep
    done
    rm -fR $tmpd
}

    
chmi_tuning () {
    export ARCHIVE=archiv
    export FTP=ncftp 
    export FTGET=ncftget
    export FTPUT=ncftput
    export JOBACCT=""
    export RELVERS=/home/mmc/mmc104/relan/procs.v03d
}

machine=$(hostname)
if   [[ $machine = tori* ]] ; then meteo_france_tuning  
elif [[ $machine = yuki* ]] ; then meteo_france_tuning  
elif [[ $machine = sumo* ]] ; then meteo_france_tuning  

elif [[ $machine = baba* ]] ; then chmi_tuning  
elif [[ $machine = yaga* ]] ; then chmi_tuning  
elif [[ $machine = sx9* ]]  ; then chmi_tuning  
else echo "CNRM-CM5 is not yet tuned for machine $machine"; exit
fi





