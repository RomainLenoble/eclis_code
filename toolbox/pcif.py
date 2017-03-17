"""

pcif  : Put Complemented Incremental Files 

For use in Eclis : for an experiment EXPID, send on machine ARCHIVE
in directory ARCHDIR through ftp a series of files liste in file 
FILESLIST, which may replace other files having the
same name pattern and the same begin date in this name

"""

import os, os.path, sys, subprocess, re
from ftplib import FTP as ftp
import netrc

def putFiles(FILESLIST,ARCHDIR,ARCHIVE='hendrix',debug=False):
    #
    # Connect to ARCHIVE
    #
    secrets = netrc.netrc()
    login, account, password = secrets.authenticators(ARCHIVE)
    c=ftp(ARCHIVE,login,password)
    #
    # Read remote dir content 
    #
    try:
        c.cwd(ARCHDIR)
    except:
        try:
            c.cwd(os.path.dirname(ARCHDIR))
        except:
            print "Trying creating %s "%os.path.dirname(ARCHDIR)
            c.mkd(os.path.dirname(ARCHDIR))
            #print "Directory %s created "%os.path.dirname(ARCHDIR))
        print "Trying creating %s "%ARCHDIR
        c.mkd(ARCHDIR)
        #print "Directory %s created"%ARCHDIR
        c.cwd(ARCHDIR)
    files=c.nlst()
    #
    # Build a dict of filenames which keys are filenames without end dates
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
    # For each file to transfer, delete first similar file(s)
    #
    with open(FILESLIST,'r') as fl:
        for line in fl.readlines() :
            fullpath=line.strip()
            if fullpath != '' :
                f=os.path.basename(fullpath)
                start=re.sub(regexp0,r'\2',f)
                end=re.sub(regexp0,r'\3',f)
                if start != f and end != f :
                    nwod=re.sub(regexp0,pattern_without_date,f)
                    if nwod in names_with_date :
                        for fic in names_with_date[nwod] :
                            if fic != f :
                                if (debug) : print "deleting %s"%fic
                                c.delete(fic)
                        names_with_date.pop(nwod)
                if (debug) : print "sending %s"%f
                with open(fullpath, "rb") as locfile :
                    c.storbinary("STOR " + f, locfile)
    return True
    
FILESLIST=sys.argv[1]
ARCHDIR=sys.argv[2]
ARCHIVE=sys.argv[3]
printout=False
if int(sys.argv[4])==1 : printout=True
#printout=True

if putFiles(FILESLIST,ARCHDIR,ARCHIVE,printout) is not None:
    sys.exit(0)
else:
    sys.exit(1)
