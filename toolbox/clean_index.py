#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""

clean_index  : Remove iox_index entries with are duplicates
according to begin date

iox_index is a list of pairs of filenames (content_based_name, xios_name)

After a successful transfer stage, for each set of pairs which
content_based_name have the same begin_date, only the one with the latest
end_date has to be kept (because we assume that the successful transfer was
for this one, and has deleted the other ones)

"""

from __future__ import print_function, unicode_literals, division, absolute_import

import os
import re
import sys

IOXINX = sys.argv[1]
debug = False

# Read alias table, and record its last modification date
alias = dict()
mtime = os.path.getmtime(IOXINX)
with open(IOXINX, 'r') as inx:
    for l in inx.readlines():
        if len(l) > 0:
            ln = l.split(' ')
            if len(ln) == 1:
                print("issue:", l)
            else:
                alias[ln[0]] = ln[1].replace('\n', '')

# For extracting filename segments
regexp0 = r"(.*_)([0-9]{4,14})-([0-9]{4,14})(\.nc)"
pattern_without_date = r'\1\2-end_date\4'

# a dict with key= name without end date,
# and value=(content_based_name, Xios name)
bydate = dict()
for f in alias:
    if f == "":
        continue
    # nwoed means : (file)name without end date
    nwoed = re.sub(regexp0, pattern_without_date, f)
    if nwoed not in bydate:
        bydate[nwoed] = (f, alias[f])
    else:
        # Replace stored entry if end date for current pair is later
        # than end date for stored entry
        stored, dummy = bydate[nwoed]
        stored_end = re.sub(regexp0, r'\3', stored)
        end = re.sub(regexp0, r'\3', f)
        if debug:
            print(end, stored_end)
        if end > stored_end:
            if True or debug:
                print("replacing end date %s by %s for pattern %s" % (stored_end, end, nwoed))
            bydate[nwoed] = (f, alias[f])

    if debug:
        for e in bydate:
            print(e, "\n\t", bydate[e])
with open(IOXINX + ".tmp", 'w') as inx:
    for f, pair in sorted(bydate.items()):
        inx.write("%s %s \n" % (pair[0], pair[1]))

# os.system("touch %s"%IOXINX)
new_mtime = os.path.getmtime(IOXINX)
if new_mtime == mtime:
    os.rename(IOXINX + ".tmp", IOXINX)
    print("%s has bean cleaned up successfully" % IOXINX)
else:
    print("Cannot clean up %s : it has been modified since read" % IOXINX)
