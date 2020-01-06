#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Functions to put data on the archive server
"""


from __future__ import unicode_literals, print_function, absolute_import, division

import argparse
import os
import subprocess
import smtplib
import sys


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("files_list", help="File containing the list of files to be transfered")
    parser.add_argument("--ftuser", default=os.environ["USER"], help="Username on the archive server")
    parser.add_argument("--ftarchive", default="hendrix.meteo.fr", help="Name of the archive server")
    parser.add_argument("--expid", default="unknown", help="Experiment id")
    parser.add_argument("--max_trials", type=int, default=5, help="Max number of trials")
    parser.add_argument("--max_concurrent", type=int, default=10, help="Max concurrent ftput")
    parser.add_argument("--mail", type=str, help="Mail to which the notification should be sent")
    parser.add_argument("--step", default="unknown", help="Step of the files to be sent")
    parser.add_argument("-t", "--testing", action="store_true", help="Testing mode")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose mode")
    return parser.parse_args()


def do_transfer(files_list, mail=None, max_trials=5, ftuser=os.environ["USER"], ftarchive="hendrix.meteo.fr",
                expid="unknown", step="unknown", log=None, remove_files=True):
    if log is not None:
        log_fic = open(log, "w")
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        sys.stdout = log_fic
        sys.stderr = log_fic
    if mail is not None and len(mail) == 0:
        mail = None
    # Read the files to be transfered
    to_transfer = list()
    with open(files_list) as fic:
        for line in fic:
            to_transfer.append(line.split(" "))
    nb_files = len(to_transfer)
    os.remove(files_list)

    trial = 0

    while len(to_transfer) > 0 and trial < max_trials:
        trial += 1
        tmp_to_transfer = list()
        for (local_file, archive_file) in to_transfer:
            try:
                out = subprocess.check_output("ftput -o mkdir -u {} -h {} {} {}".format(ftuser, ftarchive, local_file,
                                                                                        archive_file), shell=True)
                # This test should be useless (an error is raised in case of not existing file)
                if "FT_OK" in str(out):
                    if remove_files:
                        os.remove(local_file)
                else:
                    tmp_to_transfer.append([local_file, archive_file])
            except subprocess.CalledProcessError:
                tmp_to_transfer.append([local_file, archive_file])
        to_transfer = tmp_to_transfer

    if len(to_transfer) > 0:
        msg_content = "After {} transfer trials, transfer failure for the following files\n".format(trial) + \
                      "\n".join([" ".join(files_name) for files_name in to_transfer])
        if mail is not None:
            smtp = smtplib.SMTP("localhost")
            who_send = os.environ["USER"]
            subject = "Experiment {} - ftput fail - step {}".format(expid, step)
            msg = "From: {}\nSubject: {}\n\n{}".format(who_send, subject, msg_content)
            smtp.sendmail(who_send, mail, msg)
            smtp.close()
    else:
        msg_content = "Transfer successful for {} files [ after {} trial(s) ]".format(nb_files, trial)
    print(msg_content)

    if len(to_transfer) > 0:
        raise Exception("Could not put all files...")

    if log is not None:
        sys.stdout = old_stdout
        sys.stderr = old_stderr
        log_fic.close()


if __name__ == "__main__":
    args = parse_args()
    do_transfer(**args.__dict__)
