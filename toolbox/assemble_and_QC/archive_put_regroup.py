#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Functions to put data on the archive server
"""


from __future__ import unicode_literals, print_function, absolute_import, division

import argparse
import copy
import os
import getpass
from pathlib import Path

from toolbox.assemble_and_QC.archive_tools import do_transfer, add_content_to_transfer, add_to_transfer
from toolbox.assemble_and_QC.logger import change_log_file, get_logger, change_log_level
from toolbox.assemble_and_QC.mail_sender import send_mail
from toolbox.assemble_and_QC.parser_utilities import check_bool, check_none_or_other


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--local_directory", required=True, help="List of directories to be transfered")
    parser.add_argument("--archive_directory", required=True, help="Directory where files should be putted on archive")
    parser.add_argument("--files_listing", required=True, help="File which will contain the list of files found")
    parser.add_argument("--archive_listing", default=False, help="If not False, path where listing should be saved on archive")
    parser.add_argument("--archive_user", default=os.environ["USER"], help="Username on the archive server")
    parser.add_argument("--ftuser", default=os.environ["USER"], help="Username for ftserv")
    parser.add_argument("--ftarchive", default="hendrix.meteo.fr", help="Name of the archive server")
    parser.add_argument("--protocol_archive_server", default="ftserv",
                        choices=["ftserv", "scp", "rsync", "copy", "move"],
                        help="Protocol to be used to access to archive server")
    parser.add_argument("--expid", default="unknown", help="Experiment id")
    parser.add_argument("--max_trials", type=int, default=5, help="Max number of trials")
    parser.add_argument("--max_procs", type=int, default=10, help="Max concurrent put")
    parser.add_argument("--regroup_max_size", type=int, default=1000, help="Maximum size of regroup directory before compression (in Mo)")
    parser.add_argument("--min_file_size", type=int, default=200, help="Minimum size of files which won't be regrouped (in Mo)")
    parser.add_argument("--mail", type=check_none_or_other, help="Mail to which the notification should be sent")
    parser.add_argument("--step", default="unknown", help="Step of the files to be sent")
    parser.add_argument("-t", "--testing", action="store_true", help="Testing mode")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose mode")
    parser.add_argument("--patterns", nargs="+", help="Patterns to be considered")
    parser.add_argument("--remove_files", type=check_bool, default=False, help="Remove files once transfered?")
    parser.add_argument("--keep_compressed", type=check_bool, default=False, help="Keep compressed files, if relevant, once transfered?")

    args = parser.parse_args()
    if args.patterns is None or (isinstance(args.patterns, list) and len(args.patterns) == 0):
        args.patterns = [".*", ]
    return args


def regroup_files(list_files, regroup_max_size=1000, min_file_size=200):
    logger = get_logger()
    regroup_max_size = regroup_max_size * 1000 * 1000
    min_file_size = min_file_size * 1000 * 1000
    # Find out file size and files to be regrouped
    files_list = copy.deepcopy(list_files)
    files_list = [((f_local, f_archive), os.path.getsize(f_local)) for (f_local, f_archive) in files_list]
    files_to_regroup = [((f_local, f_archive), f_size) for ((f_local, f_archive), f_size) in files_list if f_size < min_file_size]
    files_to_regroup = sorted(files_to_regroup, key=lambda f: f[1])
    files_list = set(files_list) - set(files_to_regroup)
    files_list = [f for (f, s) in files_list]
    logger.debug("Found %d files which have a sufficient size" % len(list(files_list)))
    # Regroup files that should be put together
    group_name_template = "regrouped_{}.tar"
    groups = dict()
    nb = 0
    current_group = list()
    current_size = 0
    for (f, s) in files_to_regroup:
        current_group.append(f)
        current_size += s
        if current_size >= regroup_max_size:
            logger.debug("New group %s of %d files of size %d Mo" % (group_name_template.format(nb), len(current_group), current_size / (1000*1000)))
            groups[group_name_template.format(nb)] = current_group
            current_group = list()
            current_size = 0
            nb += 1
    if len(current_group) > 0:
        logger.debug("New group %s of %d files of size %d Mo" % (group_name_template.format(nb), len(current_group), current_size / (1000*1000)))
        groups[group_name_template.format(nb)] = current_group
    return files_list, groups


def regroup_and_transfer(local_directory, archive_directory, files_listing, mail=None, max_trials=5,
                         ftuser=getpass.getuser(), ftarchive="hendrix.meteo.fr", protocol_archive_server="ftserv",
                         expid="unknown", step="unknown", log=None, verbose=False, max_procs=1,
                         archive_user=getpass.getuser(), testing=False, patterns=[".*", ],
                         regroup_max_size=1000, min_file_size=200, remove_files=False, archive_listing=False,
                         keep_compressed=False):
    if verbose:
        change_log_level("debug")
    logger = get_logger()
    # List files to be transfered
    files_list = add_content_to_transfer(local_directory, archive_directory, patterns)
    # Determined files to be regrouped and files that should not be
    files_not_regrouped, files_regrouped = regroup_files(files_list, regroup_max_size, min_file_size)
    # Create file to list files transfered
    content = list()
    for (f_local, f_target) in files_not_regrouped:
        content.append(" ".join([os.path.basename(f_local), os.path.basename(f_target)]))
    for name in files_regrouped:
        for (f_local, f_target) in files_regrouped[name]:
            content.append(" ".join([os.path.basename(f_local), ":".join([name, os.path.basename(f_target)])]))
    files_dir = os.path.dirname(files_listing)
    Path(files_dir).mkdir(parents=True, exist_ok=True)
    with open(files_listing, "w") as fic:
        fic.write(os.linesep.join(content))
    # Transfer files
    transfer_failure = list()
    try:
        # If needed, transfer listing on archive
        if archive_listing:
            listing_content = [add_to_transfer(files_listing, archive_listing)]
            tmp_transfer_failure = do_transfer(files_list=listing_content, mail=mail, action_command="put",
                                               max_trials=max_trials, protocol_user=ftuser, archive_server=ftarchive,
                                               archive_user=archive_user, expid=expid, step=step, verbose=verbose,
                                               max_procs=max_procs, testing=testing, compressed=False,
                                               protocol_archive_server=protocol_archive_server, remove_files=False,
                                               fails_on_error=False)
            transfer_failure.extend(tmp_transfer_failure)
        # Transfer files that should not be regrouped
        tmp_transfer_failure = do_transfer(files_list=files_not_regrouped, action_command="put", mail=mail,
                                           max_trials=max_trials, protocol_user=ftuser, archive_server=ftarchive,
                                           archive_user=archive_user, expid=expid, step=step, verbose=verbose,
                                           max_procs=max_procs, testing=testing, compressed=False, fails_on_error=False,
                                           protocol_archive_server=protocol_archive_server, remove_files=False)
        transfer_failure.extend(tmp_transfer_failure)
        # Transfer files that should be regrouped
        for (group_name, group_content) in files_regrouped.items():
            tmp_transfer_failure = do_transfer(files_list=group_content, action_command="put", mail=mail,
                                               max_trials=max_trials, protocol_user=ftuser, archive_server=ftarchive,
                                               archive_user=archive_user, expid=expid, step=step, verbose=verbose,
                                               max_procs=max_procs, testing=testing, compressed=group_name,
                                               protocol_archive_server=protocol_archive_server, remove_files=False,
                                               fails_on_error=False, keep_compressed=keep_compressed)
            transfer_failure.extend(tmp_transfer_failure)
    except BaseException as e:
        transfer_failure = files_list
        logger.error(e)
    finally:
        # Check transfer
        transfer_ok = len(transfer_failure) == 0
        if transfer_ok:
            if remove_files:
                for (f, _) in files_list:
                    os.remove(f)
            msg_content = "All files have been transfered sucessfully."
            logger.info(msg_content)
        else:
            for f in list(files_regrouped):
                if os.path.exists(f):
                    os.remove(f)
            msg_content = "The content of {} has not been transfered:".format(local_directory)
            msg_content = os.linesep.join([msg_content, ] + transfer_failure)
            subject = "Experiment {} - fail saving content of {}".format(expid, os.path.basename(local_directory))
            send_mail(dest=mail, subject=subject, text=msg_content)
            raise ValueError(msg_content)


if __name__ == "__main__":
    args = parse_args()
    change_log_file(default=True)
    regroup_and_transfer(**args.__dict__)
