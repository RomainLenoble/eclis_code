#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Functions to get data from the archive server
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import copy
import json
import os
import glob
import shutil
import subprocess
import re
import time
import getpass
import argparse
from collections import defaultdict

from toolbox.assemble_and_QC.archive_tools import do_transfer as do_transfer_inner, call_transfer, list_files, \
    add_content_to_transfer, add_to_transfer, extract_file_from_tar
from toolbox.assemble_and_QC.tools import AssembleAndQCError
from toolbox.assemble_and_QC.multiprocessing_interface import launch_several_processes
from toolbox.assemble_and_QC.logger import get_logger, change_log_level, change_log_file
from toolbox.assemble_and_QC.parser_utilities import check_bool, check_none_or_other
from toolbox.assemble_and_QC.utilities import glob_re_regexp
from toolbox.assemble_and_QC.date_utilities import Date


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("files_list", type=json.loads, help="File containing the list of files to be transfered")
    parser.add_argument("--action_command", default="get", choices=["get",], help="Action command to be performed")
    parser.add_argument("--archive_user", default=os.environ["USER"], help="Username on the archive server")
    parser.add_argument("--ftuser", "--protocol_user", dest="ftuser", default=os.environ["USER"], help="Username for ftserv")
    parser.add_argument("--ftarchive", "--archive_server", dest="ftarchive", default="hendrix.meteo.fr", help="Name of the archive server")
    parser.add_argument("--protocol_archive_server", default="ftserv",
                        choices=["ftserv", "scp", "rsync", "copy", "move"],
                        help="Protocol to be used to access to archive server")
    parser.add_argument("--expid", default="unknown", help="Experiment id")
    parser.add_argument("--max_trials", type=int, default=5, help="Max number of trials")
    parser.add_argument("--max_procs", type=int, default=10, help="Max concurrent ftput")
    parser.add_argument("--mail", type=check_none_or_other, help="Mail to which the notification should be sent")
    parser.add_argument("--step", default="unknown", help="Step of the files to be sent")
    parser.add_argument("-t", "--testing", type=check_bool, default=False, help="Testing mode")
    parser.add_argument("-v", "--verbose", type=check_bool, default=False, help="Verbose mode")
    return parser.parse_args()


def do_transfer(files_list, mail=None, max_trials=5, ftuser=getpass.getuser(), archive_user=getpass.getuser(),
                ftarchive="hendrix.meteo.fr", expid="unknown", step="unknown", verbose=False, max_procs=1,
                testing=False, protocol_archive_server="ftserv", action_command="get"):
    return do_transfer_inner(files_list=files_list, action_command=action_command, mail=mail, max_trials=max_trials,
                             protocol_user=ftuser, archive_server=ftarchive, archive_user=archive_user, expid=expid,
                             step=step, verbose=verbose, max_procs=max_procs, testing=testing,
                             protocol_archive_server=protocol_archive_server)


def get_datafiles_from_archive(datadir, ioxoutarch, archive_server, ftuser=getpass.getuser(),
                               archive_user=getpass.getuser(), protocol_archive_server="ftserv", patterns=[".*.nc", ],
                               raz_datadir=False, verbose=False, max_trials=5, max_procs=1):
    logger = get_logger()
    if verbose:
        change_log_level("debug")
    if not os.path.exists(datadir):
        os.makedirs(datadir)
    os.chdir(datadir)
    # if this dir has already been used for a transfer, test if for same patterns
    logger.debug("Check if this directory have already been used for a transfer")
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
        logger.debug("Remove the following files:")
        for f in files_to_delete:
            logger.debug(f)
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
        logger.debug("Content found on the archive server")
        for line in content:
            logger.debug(line)
        content = [line.split()[8] for line in content if len(line.split()) > 8]
        logger.debug("Files found on the archive server")
        for line in content:
            logger.debug(line)
        logger.info("Filtering silently using %s" % patterns)
        content = [line for line in content
                   if any([re.compile(pattern).match(line) is not None for pattern in patterns])]
        logger.debug("Files found on the archive server and filtered by pattern")
        for line in content:
            logger.debug(line)
        list_of_files_to_get.extend(content)
    else:
        logger.debug("Files containing files to get found:", files_to_get)
        with open(files_to_get, "r") as files_to_get_fic:
            list_of_files_to_get.extend(files_to_get_fic.readlines())
        os.remove(files_to_get)
    # Filter existing files out of list in files_to_get
    logger.info("Silently filtering existing files")
    list_of_files_to_get = [f for f in list_of_files_to_get if not(os.path.isfile(f))]
    logger.debug("Files found on the archive server and filtered by pattern and existing files")
    for line in list_of_files_to_get:
        logger.debug(line)
    with open(files_to_get, "w") as files_to_get_fic:
        files_to_get_fic.write("\n".join(list_of_files_to_get))
    time_init = time.time()

    # Get the files found
    list_of_files_to_get = [(os.sep.join([ioxoutarch, f]), os.sep.join([os.getcwd(), f])) for f in list_of_files_to_get]
    trial = 0

    while len(list_of_files_to_get) > 0 and trial < max_trials:
        trial += 1
        logger.debug("Trial's number %d" % trial)
        list_of_files_to_get = launch_several_processes(call_transfer, list_values=list_of_files_to_get,
                                                        max_procs=max_procs,
                                                        fixed_options=dict(protocol_user=ftuser,
                                                                           archive_server=archive_server,
                                                                           archive_user=archive_user,
                                                                           action_command="get",
                                                                           protocol_command=protocol_archive_server))
        list_of_files_to_get = [f for f in list_of_files_to_get if f is not None]

    logger.info("Running time (in seconds): %s" % (time.time() - time_init))
    if len(list_of_files_to_get) > 0:
        logger.error("Issue getting datafiles")
        raise AssembleAndQCError("Issue getting datafiles")
    else:
        os.remove(files_to_get)


def filter_listings_dir_by_date(listings, begin_date=None, end_date=None, discarded=None):
    listings_dirs = sorted([os.path.basename(l).replace("listing_", "").replace(".txt", "")
                            for l in listings])
    listings_date = [Date.from_string(d) for d in listings_dirs]
    to_remove = list()
    if begin_date is not None:
        to_remove.extend([i for (i, d) in enumerate(listings_date) if d < begin_date])
    if end_date is not None:
        to_remove.extend([i for (i, d) in enumerate(listings_date) if d > end_date])
    if discarded is not None and discarded in listings_dirs:
        to_remove.append(listings_dirs.index(discarded))
    if len(to_remove) > 0:
        to_remove = sorted(list(set(to_remove)))
        listings = [elt for (i, elt) in enumerate(listings) if i not in to_remove]
        listings_dirs = [elt for (i, elt) in enumerate(listings_dirs) if i not in to_remove]
    return listings, listings_dirs


def check_data_on_run_server_and_archive(input_dir, datadir, raw_input_dir, raw_list_dir, raw_list_archdir,
                                         archive_server, patterns=[".*", ], ftuser=getpass.getuser(),
                                         archive_user=getpass.getuser(), max_trials=5, max_procs=1,
                                         protocol_archive_server="ftserv", mail=None, expid="unknown",
                                         verbose=False, step="unknown", test=False, on_fly=False, begin_date=None,
                                         end_date=None):
    directory_regexp = r"\d{8}"
    listing_regexp = re.compile("listing_(?P<directory>{}).txt".format(directory_regexp))
    logger = get_logger()
    # Find out input directories
    if os.path.exists(datadir):
        shutil.rmtree(datadir)
    os.makedirs(datadir)
    os.chdir(datadir)
    dirs = glob_re_regexp(pattern=directory_regexp, input_dir=input_dir)
    dirs = sorted(dirs)
    if on_fly:
        discarded = os.path.basename(dirs.pop())
    else:
        discarded = None
    if begin_date is not None:
        begin_date = Date.from_string(begin_date)
        dirs = [d for d in dirs if begin_date <= Date.from_string(os.path.basename(d))]
    if end_date is not None:
        end_date = Date.from_string(end_date)
        dirs = [d for d in dirs if end_date >= Date.from_string(os.path.basename(d))]
    for d in dirs:
        os.mkdir(os.sep.join([datadir, os.path.basename(d)]))
        files = [set(glob_re_regexp(pattern, input_dir=d)) for pattern in patterns]
        files = sorted(list(files[0].union(*files)))
        for f in files:
            os.symlink(f, os.sep.join([datadir, os.path.basename(d), os.path.basename(f)]))
    # Get listings from either local server or archive server
    check_archive_listings = False
    listings = list()
    if raw_list_dir is not None and os.path.isdir(raw_list_dir):
        listings = list_files(raw_list_dir, patterns=[".*.txt", ], target_server="local")
        if len(listings) == 0:
            check_archive_listings = True
        else:
            listings, listings_dirs = filter_listings_dir_by_date(listings, begin_date, end_date, discarded)
            if listings_dirs != sorted([os.path.basename(d) for d in dirs]):
                check_archive_listings = True
    elif raw_list_archdir is not None:
        check_archive_listings = True
    if not os.path.isdir(raw_list_dir):
        os.makedirs(raw_list_dir)
    if check_archive_listings:
        if archive_user != os.environ["USER"]:
            raw_list_dir = os.sep.join([datadir, "ioslistings"])
        archive_listings = list_files(raw_list_archdir, patterns=[".*.txt", ], target_server=archive_server,
                                      target_protocol=protocol_archive_server, target_user=ftuser)
        archive_listings, _ = filter_listings_dir_by_date(archive_listings, begin_date, end_date, discarded)
        if sorted(archive_listings) != sorted(listings):
            to_get_listings = sorted(list(set(archive_listings) - set(listings)))
            to_get_listings = [os.path.basename(elt) for elt in to_get_listings]
            listings = add_content_to_transfer(raw_list_archdir, raw_list_dir, patterns=to_get_listings,
                                               target_protocol=protocol_archive_server, target_server=archive_server,
                                               target_user=ftuser)
            do_transfer(listings, mail=mail, max_trials=max_trials, max_procs=max_procs, ftuser=ftuser,
                        archive_user=archive_user, ftarchive=archive_server, expid=expid, step=step, verbose=verbose,
                        protocol_archive_server=protocol_archive_server)
        listings = list_files(raw_list_dir, patterns=[".*.txt", ], target_server="local")
        listings, listings_dir = filter_listings_dir_by_date(listings, begin_date, end_date, discarded)
    if len(listings) > 0:
        for file_list in listings:
            file_match = listing_regexp.match(os.path.basename(file_list))
            if file_match is not None:
                directory = file_match.group("directory")
                with open(file_list, "r") as fic_list:
                    expected_files = fic_list.read()
                    expected_files = expected_files.split(os.linesep)
                    expected_files = [elt.split(" ") for elt in expected_files]
                    expected_files = [(elt_local, elt_target.split(":")) for (elt_local, elt_target) in expected_files
                                      if any(re.compile(patt).match(elt_local) is not None for patt in patterns)]

                if len(expected_files) > 0:
                    current_input_dir = os.sep.join([datadir, directory])
                    os.makedirs(current_input_dir, exist_ok=True)
                    list_files_current = list_files(current_input_dir, patterns=patterns)
                    missing_files = list()
                    if not os.path.isdir(current_input_dir) or len(list_files_current) == 0:
                        logger.info("All files from {} are missing: get them from archive.".format(current_input_dir))
                        missing_files = copy.deepcopy(expected_files)
                    elif len(list_files_current) == len(expected_files):
                        logger.info("All expected files are present")
                    else:
                        logger.info("Some files from {} are missing: find out which one and get them from archive.".format(current_input_dir))
                        missing_files = [elt for elt in expected_files if elt[0] not in list_files_current]
                    if len(missing_files) > 0:
                        untar_files = list()
                        tar_files = defaultdict(list)
                        for (elt_local, elt_target) in missing_files:
                            if len(elt_target) == 1:
                                untar_files.append(elt_local)
                            else:
                                (tar_file, elt_target) = elt_target
                                tar_files[tar_file].append((elt_local, elt_target))
                        tar_files_list = [add_to_transfer(os.sep.join([raw_input_dir, directory, tar_file]), current_input_dir) for tar_file in sorted(list(tar_files))]
                        untar_files_list = [add_to_transfer(os.sep.join([raw_input_dir, directory, elt]), current_input_dir) for elt in untar_files]
                        if test:
                            logger.info("Get the following tar files from archive:\n{}".format(", ".join(tar_files_list)))
                            for tar_file in sorted(list(tar_files)):
                                logger.info("Extract the following files from tar file {} in {}:\n{}".format(tar_file, current_input_dir, ", ".join(tar_files[tar_file])))
                        else:
                            do_transfer(untar_files_list, mail=mail, max_trials=max_trials, max_procs=max_procs,
                                        ftuser=ftuser, archive_user=archive_user, ftarchive=archive_server, expid=expid,
                                        step=step, verbose=verbose, protocol_archive_server=protocol_archive_server)
                            do_transfer(tar_files_list, mail=mail, max_trials=max_trials, max_procs=max_procs,
                                        ftuser=ftuser, archive_user=archive_user, ftarchive=archive_server, expid=expid,
                                        step=step, verbose=verbose, protocol_archive_server=protocol_archive_server)
                            for tar_file in sorted(list(tar_files)):
                                extract_file_from_tar(os.sep.join([current_input_dir, tar_file]), tar_files[tar_file], current_input_dir, remove_if_ok=True)
                else:
                    logger.info("No file found to be checked or get from archive.")
            else:
                logger.error("Listing {} does not match listings regexp.".format(file_list))
                raise ValueError("Listing {} does not match listings regexp.".format(file_list))
    else:
        logger.warning("Can not check content, content listing files are, not available")


if __name__ == "__main__":
    args = parse_args()
    change_log_file(default=True)
    do_transfer(**args.__dict__)
