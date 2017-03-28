"""

pcif  : Put Complemented Incremental Files 

For use in Eclis : for an experiment EXPID, send on machine ARCHIVE
in directory ARCHDIR through ftp a series of files listed in file 
FILESLIST, which will there replace other files having the
same name pattern and the same begin date in this name

Also : if DONTERASE=0, delete the local file except if remote filename 
is not the same : this allows to adress two cases :
  - same names : file to send is actually locally useless (except if specified by DONTERASE)
  - distinct names : sent file is a bakcup copy, with a content 
      based name, and local file should be kept (with unchanged, Xios, name )

"""

import os, os.path, sys, subprocess, re
from ftplib import FTP as ftp
import netrc

def putFiles(FILESLIST,DONTERASE, ARCHDIR,ARCHIVE='hendrix',debug=False):
    #
    # Connect to ARCHIVE
    #
    secrets = netrc.netrc()
    login, account, password = secrets.authenticators(ARCHIVE)
    c=ftp(ARCHIVE,login,password)
    #
    # Create remote dir if needed, and read remote dir content 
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
            line=line.strip()
            if (line=='') : continue
            names=line.split(' ')
            local_name=names[0] # Is actually often the content_name
            remote_name=names[1]
            f=os.path.basename(remote_name)
            start=re.sub(regexp0,r'\2',f)
            end=re.sub(regexp0,r'\3',f)
            if start != f and end != f :
                nwod=re.sub(regexp0,pattern_without_date,f)
                if nwod in names_with_date :
                    for fic in names_with_date[nwod] :
                        if fic != f :
                            if (debug) : print "deleting remote %s"%fic,
                            c.delete(fic)
                    # Sometimes, we try to send two similar files ->
                    # need to remember last sent file name
                    names_with_date[nwod]=f
            if (debug) : print "sending %s"%f,
            with open(local_name, "rb") as locfile :
                c.storbinary("STOR " + f, locfile)
            if local_name == remote_name and DONTERASE == 0 :
                if (debug) : print "deleting local %s"%local_name,
                os.remove(local_name)
            if (debug) : print ""
    return True
    
FILESLIST=sys.argv[1]
DONTERASE=sys.argv[2]
ARCHDIR=sys.argv[3]
ARCHIVE=sys.argv[4]
printout=False
if int(sys.argv[5])==1 : printout=True
#printout=True

if putFiles(FILESLIST,DONTERASE,ARCHDIR,ARCHIVE,printout) is not None:
    sys.exit(0)
else:
    sys.exit(1)
