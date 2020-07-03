#!/usr/bin/env python
# -*- coding: utf-8 -*-

from __future__ import print_function, division, unicode_literals, absolute_import

import sys
import os
import netrc
import time
from ftplib import FTP

machine = sys.argv[1]
dir = sys.argv[2]
debug = False
if len(sys.argv) > 3:
    debug = sys.argv[3]
    if debug == "1":
        debug = True
    else:
        debug = False


def makedirs(ftp, path):
    dirs = path.split('/')
    current_path = ''

    for dirname in dirs:
        current_path = os.path.join(current_path, dirname)

        try:
            ftp.cwd(dirname)
            # print('CWD %s'%dirname)
        except:
            ftp.mkd(dirname)
            # print('MKD %s'%dirname)
            ftp.cwd(dirname)
            # print('CWD %s'%dirname)


secrets = netrc.netrc()
login, account, password = secrets.authenticators(machine)

# Hendrix sometimes has hard failures in authentication
ntrials = 1
connected = False
while ntrials <= 5 and not connected:
    try:
        if debug:
            print("Trying to connect"),
        connection = FTP(machine, login, password)
        if debug:
            print(" OK")
        connected = True
    except:
        # TBD : make a sleep
        ntrials += 1
        if debug:
            print(" failed - waiting for 10s ")
        time.sleep(10)

if connected:
    makedirs(connection, dir)
else:
    print("Cannot connect after max trial number")
