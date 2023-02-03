#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Functions to put data on the archive server
"""


from __future__ import unicode_literals, print_function, absolute_import, division

import argparse
import os
import subprocess
import getpass
import sys

from toolbox.assemble_and_QC.logger import get_logger, change_log_level, change_log_file
from toolbox.assemble_and_QC.multiprocessing_interface import launch_several_processes
from toolbox.assemble_and_QC.mail_sender import send_mail
from toolbox.assemble_and_QC.parser_utilities import check_bool, check_none_or_other


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("files_list", help="File containing the list of files to be transfered")
    parser.add_argument("--archive_user", default=os.environ["USER"], help="Username on the archive server")
    parser.add_argument("--ftuser", default=os.environ["USER"], help="Username for ftserv")
    parser.add_argument("--ftarchive", default="hendrix.meteo.fr", help="Name of the archive server")
    parser.add_argument("--expid", default="unknown", help="Experiment id")
    parser.add_argument("--max_trials", type=int, default=5, help="Max number of trials")
    parser.add_argument("--max_procs", type=int, default=10, help="Max concurrent ftput")
    parser.add_argument("--mail", type=check_none_or_other, help="Mail to which the notification should be sent")
    parser.add_argument("--step", default="unknown", help="Step of the files to be sent")
    parser.add_argument("-t", "--testing", action="store_true", help="Testing mode")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose mode")
    parser.add_argument("--remove_files", type=check_bool, default=False, help="Remove files once transfered?")
    return parser.parse_args()


def call_transfer(files_transfert, ftuser=getpass.getuser(), archive_user=getpass.getuser(),
                  ftarchive="hendrix.meteo.fr", remove_files=True):
    logger = get_logger()
    local_file, archive_file = files_transfert
    if os.path.getsize(local_file) != 0:
        if archive_file.startswith("~/"):
            archive_file = archive_file.replace("~/", "~{}/".format(archive_user), 1)
        ftput_command = "ftput -o mkdir -u {} -h {} '{}' '{}'".format(ftuser, ftarchive, local_file, archive_file)
        logger.debug("FTPUT command launched %s" % ftput_command)
        try:
            out = subprocess.check_output(ftput_command, shell=True)
            logger.debug(out)
            # This test should be useless (an error is raised in case of not existing file)
            if "FT_OK" in str(out):
                logger.debug("File transfer OK for %s" % local_file)
                if remove_files:
                    os.remove(local_file)
                    return None
            else:
                logger.warning("File transfer nOK for %s" % local_file)
                return (local_file, archive_file)
        except subprocess.CalledProcessError:
            logger.warning("File transfer nOK for %s" % local_file)
            return (local_file, archive_file)
    else:
        logger.warning("File %s is empty, transfer skipped" % local_file)
        return None


def do_transfer(files_list, mail=None, max_trials=5, ftuser=getpass.getuser(), ftarchive="hendrix.meteo.fr",
                expid="unknown", step="unknown", log=None, remove_files=True, verbose=False, max_procs=1,
                archive_user=getpass.getuser(), compressed=False, testing=False):
    logger = get_logger()
    if verbose:
        change_log_level("debug")
    if mail is not None and len(mail) == 0:
        mail = None
    # Read the files to be transferred
    if os.path.isfile(files_list):
        with open(files_list) as fic:
            to_transfer = [line.rstrip("\n").split(" ") for line in fic.readlines()
                           if len(line.rstrip("\n").strip()) > 0]
        os.remove(files_list)
    else:
        to_transfer = list()
    nb_files = len(to_transfer)

    if nb_files > 0:
        logger.debug("Files to transfer: %s" % to_transfer)

        trial = 0

        if compressed is not False:
            command_line_tar = " ".join(["tar -cvf", compressed] + to_transfer)
            subprocess.check_call(command_line_tar, shell=True)
            if remove_files:
                for f in to_transfer:
                    os.remove(f)
            to_transfer = [compressed, ]

        while len(to_transfer) > 0 and trial < max_trials:
            trial += 1
            logger.debug("Trial's number %d" % trial)
            tmp_to_transfer = launch_several_processes(call_transfer, list_values=to_transfer, max_procs=max_procs,
                                                       fixed_options=dict(ftuser=ftuser, ftarchive=ftarchive,
                                                                          remove_files=remove_files or compressed is not False,
                                                                          archive_user=archive_user))
            to_transfer = [f for f in tmp_to_transfer if f is not None]

        if len(to_transfer) > 0:
            msg_content = "After {} transfer trials, transfer failure for the following files from {}\n".format(trial, ftarchive) + \
                          "\n".join([" ".join(files_name) for files_name in to_transfer])
            subject = "Experiment {} - ftput fail - step {}".format(expid, step)
            send_mail(dest=mail, subject=subject, text=msg_content)
        else:
            msg_content = "Transfer successful for {} files [ after {} trial(s) ]".format(nb_files, trial)
        logger.info(msg_content)

        if len(to_transfer) > 0:
            sys.exit("Could not put all files...")


if __name__ == "__main__":
    args = parse_args()
    change_log_file(default=True)
    do_transfer(**args.__dict__)
