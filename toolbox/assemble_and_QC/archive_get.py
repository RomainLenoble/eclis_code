#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Functions to get data from the archive server
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import os
import glob
import subprocess
import re
import time

from .utilities import AssembleAndQCError, add_to_log


def get_datafiles_from_archive(datadir, ioxoutarch, archive_server, archive_user, log, patterns=["*.nc", ],
                               raz_datadir=False, verbose=False):
    if not os.path.exists(datadir):
        os.makedirs(datadir)
    os.chdir(datadir)
    # if this dir has already been used for a transfer, test if for same patterns
    add_to_log("Check if this directory have already been used for a transfer", verbose=verbose)
    pattern_file = "patterns"
    if os.path.isfile(pattern_file):
        with open(pattern_file, "r") as pattern_fic:
            last_patterns = pattern_fic.readlines()
        if len(set(last_patterns) - set(patterns)) > 0:
            raz_datadir = True
        os.remove(pattern_file)
    if raz_datadir:
        files_to_delete = list()
        files_to_delete.extend(glob.glob("*nc"))
        files_to_delete.extend(glob.glob(pattern_file))
        files_to_delete.extend(glob.glob("*files_to_get"))
        add_to_log("Remove the following files:", verbose=verbose)
        for f in files_to_delete:
            add_to_log(f, verbose=verbose)
            os.remove(f)
    with open(pattern_file, "w") as pattern_fic:
        pattern_fic.writelines(patterns)
    files_to_get = "files_to_get"
    list_of_files_to_get = list()
    if not (os.path.isfile(files_to_get)):
        # Compute list of files_to_get
        # List files on args.ioxoutarch , filter by args.patterns
        with open(files_to_get, "w") as files_to_get_fic:
            subprocess.call("echo 'cd {}\nls \*nc' | ftp {}".format(ioxoutarch, archive_server),
                            stdout=files_to_get_fic, shell=True)
        with open(files_to_get, "r") as files_to_get_fic:
            content = files_to_get_fic.readlines()
        os.remove(files_to_get)
        content = [" ".join([p for p in line.split() if len(p) > 0])
                   for line in content if not (line.startswith("GSSAPI"))]
        add_to_log("Content found on the archive server", verbose=verbose)
        for line in content:
            add_to_log(line, verbose=verbose)
        content = [line.split()[8] for line in content if len(line.split()) > 8]
        add_to_log("Files found on the archive server", verbose=verbose)
        for line in content:
            add_to_log(line, verbose=verbose)
        print("Filtering silently using", patterns)
        content = [line for line in content
                   if any([re.compile(pattern).match(line) is not None for pattern in patterns])]
        add_to_log("Files found on the archive server and filtered by pattern", verbose=verbose)
        for line in content:
            add_to_log(line, verbose=verbose)
        list_of_files_to_get.extend(content)
    else:
        add_to_log("Files containing files to get found:", files_to_get, verbose=verbose)
        with open(files_to_get, "r") as files_to_get_fic:
            list_of_files_to_get.extend(files_to_get_fic.readlines())
        os.remove(files_to_get)
    # Filter existing files out of list in files_to_get
    print("Silently filtering existing files")
    list_of_files_to_get = [f for f in list_of_files_to_get if not(os.path.isfile(f))]
    add_to_log("Files found on the archive server and filtered by pattern and existing files", verbose=verbose)
    for line in list_of_files_to_get:
        add_to_log(line, verbose=verbose)
    with open(files_to_get, "w") as files_to_get_fic:
        files_to_get_fic.write("\n".join(list_of_files_to_get))
    time_init = time.time()
    rep = 0
    for f in list_of_files_to_get:
        archive_file = os.sep.join([ioxoutarch, f])
        local_file = os.sep.join([os.getcwd(), f])
        with open(log, "w") as log_fic:
            rep += subprocess.call("ftget -h {} -u {} {} {}".format(archive_server, archive_user, archive_file, local_file),
                                   stdout=log_fic, stderr=log_fic, shell=True)
    print("Running time (in seconds):", time.time() - time_init)
    if rep != 0:
        raise AssembleAndQCError("Issue getting datafiles")
    else:
        os.remove(files_to_get)
