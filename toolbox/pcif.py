#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""

pcif  : Put Complemented Incremental Files

For use in Eclis : for an experiment EXPID, send all files in local
dir SOURCEDIR to machine ARCHIVE, in directory ARCHDIR through ftp
which will there replace other files having the same name pattern and
the same begin date in this name.

The end_date in filename will be :
 - remote value if it is later that local_value and arg RERUN is True
 - otherwise : local_value
This allows that experiment partial re-run can complement files

Also : delete the local file

"""

from __future__ import print_function, division, unicode_literals, absolute_import

import os
import os.path
import sys
# import subprocess
import re
import time
from ftplib import FTP as ftp
import netrc


def makedirs(connect, path):
    dirs = path.split('/')
    if path[0] == '/':
        dirs[0] = "/" + dirs[0]
    current_path = ''
    #
    for dirname in dirs:
        current_path = os.path.join(current_path, dirname)
        #
        try:
            connect.cwd(dirname)
        except:
            connect.mkd(dirname)
            connect.cwd(dirname)


def putFiles(SOURCEDIR, ARCHDIR, ARCHIVE, debug=False, rerun=False):
    #
    # First check that there is some file to transfer
    file_list = os.listdir(SOURCEDIR)
    if len(file_list) == 0:
        return True
    #
    # Connect to ARCHIVE
    #
    secrets = netrc.netrc()
    login, account, password = secrets.authenticators(ARCHIVE)

    # Hendrix sometimes has hard failures in authentication
    ntrials = 1
    connected = False
    while ntrials <= 5 and not connected:
        try:
            if debug:
                print("Trying to connect",)
            connection = ftp(ARCHIVE, login, password)
            if debug:
                print(" OK")
            connected = True
        except:
            # TBD : make a sleep
            ntrials += 1
            if debug:
                print(" failed - waiting for 10s ")
            time.sleep(10)
    if not connected:
        if debug:
            print("Cannot connect after max trial number")
        return None
    #
    # Create remote dir if needed, and read remote dir content
    #
    makedirs(connection, ARCHDIR)
    files = connection.nlst()
    #
    # Build a dict of remote filenames which keys are filenames without
    # end dates (nwoed)
    #
    names_with_date = dict()
    regexp0 = r"(.*)_([0-9]{4,14})-([0-9]{4,14})(.*)"
    pattern_without_date = r'\1_\2-end_date\4'
    for f in files:
        start = re.sub(regexp0, r'\2', f)
        end = re.sub(regexp0, r'\3', f)
        if start != f and end != f:
            nwoed = re.sub(regexp0, pattern_without_date, f)
            if nwoed in names_with_date:
                names_with_date[nwoed].append(f)
            else:
                names_with_date[nwoed] = [f]
    #
    # For each file to transfer, first send using tmp name, second delete
    # similar file(s), last rename to target name
    #
    for filename in file_list:
        f = os.path.basename(filename)
        # Don't want to send some ancilliary files
        if f == 'complete_files':
            continue
        #
        if debug:
            print("sending %s" % f,)
        with open(SOURCEDIR + "/" + filename, "rb") as locfile:
            connection.storbinary("STOR " + f + ".tmp", locfile)
        #
        target_name = f  # First guess is that local_name is OK
        start = re.sub(regexp0, r'\2', f)
        end = re.sub(regexp0, r'\3', f)
        if start != f and end != f:  # i.e. : there are dates in filename f
            nwoed = re.sub(regexp0, pattern_without_date, f)
            if nwoed in names_with_date:
                # For each remote file with same begin date
                for fic in names_with_date[nwoed]:
                    if not rerun:  # For backward comaptibility
                        if fic != f:
                            if debug:
                                print("deleting remote %s" % fic)
                            connection.delete(fic)
                    else:
                        connection.delete(fic)
                        remote_end = re.sub(regexp0, r'\3', fic)
                        # If rerun, use the latest end_date from local_file and all remote_files
                        # This allows to complement files by an exepriment re-run
                        if remote_end > end:
                            target_name = fic
                            end = remote_end
                # Sometimes, we try to send two similar files ->
                # need to remember last sent file name
                names_with_date[nwoed] = target_name
        #
        if debug:
            print(" - renaming to %s" % target_name,)
        connection.rename(f + ".tmp", target_name)
        # Don't clean local file sent, because some postpro may need it.
        # os.remove(SOURCEDIR+"/"+filename)
        if debug:
            print("- OK")
    return True


SOURCEDIR = sys.argv[1]
ARCHDIR = sys.argv[2]
ARCHIVE = sys.argv[3]
printout = False
if int(sys.argv[4]) == 1:
    printout = True
rerun = False
if len(sys.argv) > 5 and int(sys.argv[5]) == 1:
    rerun = True
# printout=True

if putFiles(SOURCEDIR, ARCHDIR, ARCHIVE, printout, rerun) is not None:
    sys.exit(0)
else:
    sys.exit(1)
