#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
giftc  : Get Incremental Files To Complement

For use in Eclis : for an experiment EXPID, check on machine ARCHIVE
(e.g. hendrix), using ftp, if there are files which period (according
to their target name on local machine using the aliasing table from
IOXINX) has an intersection with the period beginning at start date
RESDATE (year+month+day) and of duration NMONTH for the current
experiment run, and copy them to directory IOXDIR under this target
name if they are not already there (no last write date comparison :
assume that files on IOXDIR cannot be out-dated vs those on ARCHIVE)

Flag forced_retrieve will force the retrieve even if a local file exists

The aliasing scheme between remote and local filenames is read
from file IOXINX

"""

from __future__ import print_function, division, absolute_import, unicode_literals

import os
import os.path
import sys
# import subprocess
import re
from ftplib import FTP as ftp
# import getpass
import netrc


def getIncrementalFilesToComplement(RESDATE, NMONTH, IOXDIR, ARCHDIR, IOXINX, ARCHIVE='hendrix.meteo.fr', forced_retrieve=False,
                                    debug=False):
    #
    # Read alias table
    alias = dict()
    with open(IOXINX, 'r') as f:
        for l in f.readlines():
            ln = l.split()
            alias[ln[0]] = ln[1]
    #
    date = int(RESDATE)
    NMONTH = int(NMONTH)
    # Convert RESDATE and NMONTH in integers for run start and run end
    runstart = int(RESDATE)
    #
    runstart_year = int(RESDATE[0:4])
    runstart_month = int(RESDATE[4:6])
    runstart_day = int(RESDATE[6:8])
    #
    runend_year = runstart_year
    runend_month = runstart_month + NMONTH
    runend_day = runstart_day
    if runend_month > 12:
        runend_month -= 12
        runstart_year += 1
    runend = runend_year * 10000 + runend_month * 100 + runend_day
    #
    # Connect to ARCHIVE
    secrets = netrc.netrc()
    login, account, password = secrets.authenticators(ARCHIVE)
    c = ftp(ARCHIVE, login, password)
    #
    try:
        c.cwd(ARCHDIR)
    except:
        print("Directory %s does not exist -> nothing to sync" % ARCHDIR)
        return False
    # List directory
    files = c.nlst()
    # Select files which include date RESDATE
    for f in files:
        if f not in alias:
            print("file %s is not known in file index %s; cannot carry on as Xios would generate a brand new file" % (
                f, IOXINX))
            return None
            # continue
        if debug:
            print("checking " + f,)
        regexp0 = r".*_([0-9]{4,14})-([0-9]{4,14}).*"
        ficstart = re.sub(regexp0, r'\1', alias[f])
        ficend = re.sub(regexp0, r'\2', alias[f])
        # if (debug) : print "ficstart=%s, ficend=%s "%(ficstart,ficend),
        if ficstart != alias[f] and ficend != alias[f]:
            # There are dates in filename. Convert it to integers and check vs RESDATE and RESDATE+NMONTH
            if len(ficstart) < 5:
                ficstart = ficstart + "01"
            if len(ficstart) < 7:
                ficstart = ficstart + "01"
            ficstart8 = int(ficstart[0:8])
            if len(ficend) < 5:
                ficend = ficend + "12"
            if len(ficend) < 7:
                ficend = ficend + "31"
            ficend8 = int(ficend[0:8])
            # if (debug) : print "ficstart6=%d, ficend6=%d "%(ficstart6,ficend6),
            #
            intersects = True
            if ficend8 < runstart or runend < ficstart8:
                intersects = False
            #
            if intersects:
                # Copy the file if it does not exist locally
                targetr = IOXDIR + "/" + f  # Local filename for actual remote filename
                targetx = IOXDIR + "/" + alias[f]  # Xios-wished local filename
                if forced_retrieve:
                    c.retrbinary('RETR ' + f, open(targetx, 'wb').write)
                    if debug:
                        print("--> forced retrieve as %s" % os.path.basename(targetx),)
                    if os.path.exists(targetr):
                        os.remove(targetr)
                else:
                    # Check if the file exists with XIos-scheme name
                    if not os.path.exists(targetx):
                        if not os.path.exists(targetr):
                            c.retrbinary('RETR ' + f, open(targetx, 'wb').write)
                            if debug:
                                print("--> retrieved as %s" % os.path.basename(targetx),)
                        else:
                            os.rename(targetr, targetx)
                            if debug:
                                print("--> local copy renamed as %s" % (os.path.basename(targetx)),)
                    else:
                        if debug:
                            print("--> already available as %s" % os.path.basename(targetx),)
            else:
                if debug:
                    print("--> not relevant given its period after renaming: %d-%d vs run %d-%d" % (ficstart8, ficend8,
                                                                                                    runstart, runend),)
        else:
            if debug:
                print("--> not relevant (no dates)")
        if debug:
            print()
    return True


test = False
if test:
    ARCHIVE = 'hendrix'
    EXPID = 'REF626GCMY'
    GROUP = 'TEST'
    RESDATE = '19790101'

    # local dir
    scratch = '/scratch/utmp/ftdir/senesi/eclis/transfers'
    IOXDIR = scratch + '/' + EXPID

    # archive dir
    ArchIncSubDir = 'iox'
    ARCHDIR = '~/' + GROUP + '/' + EXPID + '/' + ArchIncSubDir + '/output'
else:

    RESDATE = sys.argv[1]
    IOXDIR = sys.argv[2]
    ARCHDIR = sys.argv[3]
    ARCHIVE = sys.argv[4]
    printout = True
    if int(sys.argv[5]) == 1:
        printout = True
    IOXINX = sys.argv[6]
    FORCED = sys.argv[7]
    if FORCED == 1:
        FORCED = True
    else:
        FORCED = False
    NMONTH = sys.argv[8]

if getIncrementalFilesToComplement(RESDATE, NMONTH, IOXDIR, ARCHDIR, IOXINX, ARCHIVE, FORCED, printout) is not None:
    sys.exit(0)
else:
    sys.exit(1)
