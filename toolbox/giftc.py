"""

giftc  : Get Incremental Files To Complement

For use in Eclis : for an experiment EXPID, check on machine ARCHIVE
(hendrix), using ftp, if there are files which period (according to
their name) includes the start date RESDATE (year+month) for the
current experiment run, and copy them to directory IOXDIR if
they are not already there (no date comparison : assume
that files on IOXDIR cannot be out-dated vs those on ARCHIVE)

Flag forced_retrieve will forece the retrieve even if a local file exists

An aliasing scheme between remote and local filenames is read 
from file IOXINX

It also deletes on ARCHIVE the files which have been synced (i.e. 
that were retrieved or already existed locally), because they can be 
inconsistent (filename period vs actual file content) and will be 
turned consistent by further simulation runs 

"""

import os, os.path, sys, subprocess, re
from ftplib import FTP as ftp
import getpass
import netrc

def getIncrementalFilesToComplement(RESDATE,IOXDIR,ARCHDIR,IOXINX,ARCHIVE='hendrix',forced_retrieve=False,debug=False):
    #
    # Read alias table
    alias=dict()
    with open(IOXINX,'r') as f:
        for l in f.readlines() :
            ln=l.split(' ')
            alias[ln[0]]=ln[1]
    #
    date=int(RESDATE)
    # Connect to ARCHIVE
    secrets = netrc.netrc()
    login, account, password = secrets.authenticators(ARCHIVE)
    c=ftp(ARCHIVE,login,password)
    #
    try:
        c.cwd(ARCHDIR)
    except:
        print "Directory %s does not exist -> nothing to sync"%ARCHDIR
        return False
    # List directory
    files=c.nlst()
    # Select files which include date RESDATE
    for f in files :
        if f not in alias :
            print "unknown file %s"%f
            continue
        if (debug) : print "checking "+f,
        regexp0=r".*_([0-9]{4,12})-([0-9]{4,12}).*"
        start=re.sub(regexp0,r'\1',f)
        end=re.sub(regexp0,r'\2',f)
        #if (debug) : print "start=%s, end=%s "%(start,end),
        if start != f and end != f :
            # There are dates in filename. Convert it to integers and check vs RESDATE
            if len(start)<5 : start=start+"01"
            start6=int(start[0:6])
            if len(end)<5 : end=end+"12"
            end6=int(end[0:6])
            #if (debug) : print "start6=%d, end6=%d "%(start6,end6),
            if start6<= date and date<=end6 :
                # Copy the file if it does not exist locally
                targetr=IOXDIR+"/"+f # Local filename for actual remote filename
                targetx=IOXDIR+"/"+alias[f] # Xios-wished local filename 
                if forced_retrieve:
                    c.retrbinary('RETR '+f,open(targetx,'wb').write)
                    if (debug) : print "--> forced retrieve as %s"%os.path.basename(targetx),
                    if os.path.exists(targetr) : os.remove(targetr)
                else :
                    # Check if the file exists with XIos-scheme name
                    if not os.path.exists(targetx) :
                        if not os.path.exists(targetr)  :
                            c.retrbinary('RETR '+f,open(targetx,'wb').write)
                            if (debug) : print "--> retrieved as %s"%os.path.basename(targetx),
                        else:
                            os.rename(targetr,targetx)
                            if (debug) :
                                print "--> local copy renamed as %s"%(os.path.basename(targetx)),
                    else :
                        if (debug) : print "--> already available as %s"%os.path.basename(targetx),
                # The file should have been well transfered, yet 
                # One could opt for erasing it on ARCHIVE. We prefer to let it,
                # and use a smart script when uploading updated files (see pcif.py)
                #if os.path.exists(targetx) :
                #    c.delete(f)
                #    if (debug) : print "--> deleting on ARCHIVE ",
        if (debug) : print
    return True
    

test=False
if test :
    ARCHIVE='hendrix'
    EXPID='REF626GCMY'
    GROUP='TEST'
    RESDATE='197901'
    
    # local dir
    scratch='/scratch/utmp/ftdir/senesi/eclis/transfers'
    IOXDIR=scratch+'/'+EXPID
    
    # archive dir
    ArchIncSubDir='iox'
    ARCHDIR='~/'+GROUP+'/'+EXPID+'/'+ArchIncSubDir+'/output'
else:

    RESDATE=sys.argv[1]
    IOXDIR=sys.argv[2]
    ARCHDIR=sys.argv[3]
    ARCHIVE=sys.argv[4]
    printout=False
    if int(sys.argv[5])==1 : printout=True
    printout=True
    IOXINX=sys.argv[6]
    FORCED=sys.argv[7]
    if FORCED==1 :
        FORCED=True
    else:
        FORCED=False

if getIncrementalFilesToComplement(RESDATE,IOXDIR,ARCHDIR,IOXINX,ARCHIVE,FORCED,printout) is not None :
    sys.exit(0)
else:
    sys.exit(1)
