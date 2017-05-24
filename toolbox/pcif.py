"""

pcif  : Put Complemented Incremental Files 

For use in Eclis : for an experiment EXPID, send all files in local
dir SOURCEDIR to machine ARCHIVE, in directory ARCHDIR through ftp
which will there replace other files having the same name pattern and
the same begin date in this name

Also : delete the local file

"""

import os, os.path, sys, subprocess, re, time
from ftplib import FTP as ftp
import netrc

def putFiles(SOURCEDIR,ARCHDIR,ARCHIVE,debug=False):
    #
    # First check that there is some file to transfer
    file_list=os.listdir(SOURCEDIR)
    if len(file_list) == 0 : return True
    #
    # Connect to ARCHIVE
    #
    secrets = netrc.netrc()
    login, account, password = secrets.authenticators(ARCHIVE)

    # Hendrix sometimes has hard failures in authentication
    ntrials=1 ; connected=False
    while ntrials <= 5 and not connected :
        try:
            if debug : print "Trying to connect",
            connection=ftp(ARCHIVE,login,password)
            if debug : print " OK"
            connected=True
        except :
            # TBD : make a sleep
            ntrials +=1
            if debug : print " failed - waiting for 10s "
            time.sleep(10)
    if not connected :
        if debug : print "Cannot connect after max trial number"
        return False
    #
    # Create remote dir if needed, and read remote dir content 
    #
    try:
        connection.cwd(ARCHDIR)
    except:
        try:
            connection.cwd(os.path.dirname(ARCHDIR))
        except:
            print "Trying creating %s "%os.path.dirname(ARCHDIR)
            connection.mkd(os.path.dirname(ARCHDIR))
            #print "Directory %s created "%os.path.dirname(ARCHDIR))
        print "Trying creating %s "%ARCHDIR
        connection.mkd(ARCHDIR)
        #print "Directory %s created"%ARCHDIR
        connection.cwd(ARCHDIR)
    files=connection.nlst()
    #
    # Build a dict of remote filenames which keys are filenames without end dates
    #
    names_with_date=dict()
    regexp0=r"(.*)_([0-9]{4,12})-([0-9]{4,12})(.*)"
    pattern_without_date=r'\1_\2-end_date\4'
    for f in files :
        start=re.sub(regexp0,r'\2',f)
        end=re.sub(regexp0,r'\3',f)
        if start != f and end != f :
            nwod=re.sub(regexp0,pattern_without_date,f)
            if nwod in names_with_date:
                names_with_date[nwod].append(f)
            else:
                names_with_date[nwod]=[f]
    #
    # For each file to transfer, first delete similar file(s), then send
    #
    for filename in file_list :
        f=os.path.basename(filename)
        start=re.sub(regexp0,r'\2',f)
        end=re.sub(regexp0,r'\3',f)
        if start != f and end != f :
            nwod=re.sub(regexp0,pattern_without_date,f)
            if nwod in names_with_date :
                for fic in names_with_date[nwod] :
                    if fic != f :
                        if (debug) : print "deleting remote %s"%fic
                        connection.delete(fic)
                # Sometimes, we try to send two similar files ->
                # need to remember last sent file name
                names_with_date[nwod]=f
        if (debug) : print "sending %s"%f,
        with open(SOURCEDIR+"/"+filename, "rb") as locfile :
            connection.storbinary("STOR " + f, locfile)
        os.remove(SOURCEDIR+"/"+filename)
        if (debug) : print ""
    return True
    
SOURCEDIR=sys.argv[1]
ARCHDIR=sys.argv[2]
ARCHIVE=sys.argv[3]
printout=False
if int(sys.argv[4])==1 : printout=True
#printout=True

if putFiles(SOURCEDIR,ARCHDIR,ARCHIVE,printout) is not None:
    sys.exit(0)
else:
    sys.exit(1)
