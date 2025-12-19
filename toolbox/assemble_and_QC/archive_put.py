#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Functions to put data on the archive server
"""


from __future__ import unicode_literals, print_function, absolute_import, division

import argparse
import json
import os
import getpass

from toolbox.assemble_and_QC.archive_tools import do_transfer as do_transfer_inner
from toolbox.assemble_and_QC.logger import change_log_file
from toolbox.assemble_and_QC.parser_utilities import check_bool, check_none_or_other


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--action_command", default="put", choices=["put",], help="Action command to be performed")
    parser.add_argument("files_list", type=json.loads, help="File containing the list of files to be transfered")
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
    parser.add_argument("-t", "--testing", action="store_true", help="Testing mode")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose mode")
    parser.add_argument("--remove_files", type=check_bool, default=False, help="Remove files once transfered?")
    return parser.parse_args()


def do_transfer(files_list, mail=None, max_trials=5, ftuser=getpass.getuser(), ftarchive="hendrix.meteo.fr",
                expid="unknown", step="unknown", log=None, remove_files=True, verbose=False, max_procs=1,
                archive_user=getpass.getuser(), compressed=False, testing=False, protocol_archive_server="ftserv",
                keep_compressed=False, action_command="put"):
    return do_transfer_inner(files_list=files_list, action_command=action_command, mail=mail, max_trials=max_trials,
                             protocol_user=ftuser, archive_server=ftarchive, archive_user=archive_user, expid=expid,
                             step=step, verbose=verbose, max_procs=max_procs, testing=testing, compressed=compressed,
                             protocol_archive_server=protocol_archive_server,
                             remove_files=remove_files, keep_compressed=keep_compressed)


if __name__ == "__main__":
    args = parse_args()
    change_log_file(default=True)
    do_transfer(**args.__dict__)
