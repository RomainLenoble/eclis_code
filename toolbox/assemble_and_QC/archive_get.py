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
import getpass
import argparse
import sys

from toolbox.assemble_and_QC.mail_sender import send_mail
from toolbox.assemble_and_QC.tools import AssembleAndQCError
from toolbox.assemble_and_QC.multiprocessing_interface import launch_several_processes
from toolbox.assemble_and_QC.logger import get_logger, change_log_level, change_log_file
from toolbox.assemble_and_QC.parser_utilities import check_bool, check_none_or_other


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--files_list", help="File containing the list of files to be transfered")
    parser.add_argument("--archive_user", default=os.environ["USER"], help="Username on the archive server")
    parser.add_argument("--ftuser", default=os.environ["USER"], help="Username for ftserv")
    parser.add_argument("--ftarchive", default="hendrix.meteo.fr", help="Name of the archive server")
    parser.add_argument("--expid", default="unknown", help="Experiment id")
    parser.add_argument("--max_trials", type=int, default=5, help="Max number of trials")
    parser.add_argument("--max_procs", type=int, default=10, help="Max concurrent ftput")
    parser.add_argument("--mail", type=check_none_or_other, help="Mail to which the notification should be sent")
    parser.add_argument("--step", default="unknown", help="Step of the files to be sent")
    parser.add_argument("-t", "--testing", type=check_bool, default=False, help="Testing mode")
    parser.add_argument("-v", "--verbose", type=check_bool, default=False, help="Verbose mode")
    return parser.parse_args()


def change_node(function):

    def changed_function(*args, **kwargs):
        current_script = os.path.abspath(__file__)
        eclis_path = os.path.dirname(os.path.dirname(os.path.dirname(current_script)))
        command = 'ssh {} \'export ECLIS_DEFAULT_SENDER="{}" ECLIS_SMTP="{}" ECLIS_SEND_MAIL="{}" ; ' \
                  'module load {} > /dev/null 2>&1 ; export PYTHONPATH=$PYTHONPATH:{} ;' \
                  'python {} {} {}\''.format(target, os.environ.get("ECLIS_DEFAULT_SENDER", ""),
                                             os.environ.get("ECLIS_SMTP", ""), os.environ.get("ECLIS_SEND_MAIL", ""),
                                             python_version, eclis_path, current_script,
                                             " ".join(args),
                                             " ".join(['--{}="{}"'.format(key, value)
                                                       for (key, value) in kwargs.items()]))
        output=subprocess.call(command, shell=True)
        if output == 1 : sys.exit(output)

    logger = get_logger()
    sys_name = os.uname()[1]
    if sys_name.startswith("beaufix") and not(sys_name.startswith("beaufixtransfert")):
        target = os.environ.get("ECLIS_PING_NODE", "beaufixtransfert7")
        python_version = "python/2.7.17"
    elif sys_name.startswith("prolix") and not(sys_name.startswith("prolixtransfert")):
        target = os.environ.get("ECLIS_PING_NODE", "prolixtransfert7")
        python_version = "python/2.7.17"
    if sys_name.startswith("belenos") and not(sys_name.startswith("belenostransfert")):
        target = os.environ.get("ECLIS_PING_NODE", "belenostransfert2")
        python_version = "python/3.7.6nomkl"
    elif sys_name.startswith("taranis") and not(sys_name.startswith("taranistransfert")):
        target = os.environ.get("ECLIS_PING_NODE", "taranistransfert2")
        python_version = "python/3.7.6nomkl"
    else:
        target = None
        python_version = "python"
    if target is None:
        logger.debug("Get files on current node %s" % sys_name)
        return function
    else:
        logger.debug("Get files on target node %s" % target)
        return changed_function


def get_datafiles_from_archive(datadir, ioxoutarch, archive_server, ftuser=getpass.getuser(),
                               archive_user=getpass.getuser(), patterns=[".*.nc", ],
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
                                                        fixed_options=dict(ftuser=ftuser, ftarchive=archive_server,
                                                                           archive_user=archive_user))
        list_of_files_to_get = [f for f in list_of_files_to_get if f is not None]

    logger.info("Running time (in seconds): %s" % (time.time() - time_init))
    if len(list_of_files_to_get) > 0:
        logger.error("Issue getting datafiles")
        raise AssembleAndQCError("Issue getting datafiles")
    else:
        os.remove(files_to_get)


def call_transfer(files_transfert, ftuser=getpass.getuser(), archive_user=getpass.getuser(),
                  ftarchive="hendrix.meteo.fr"):
    logger = get_logger()
    archive_file, local_file = files_transfert
    if archive_file.startswith("~/"):
        archive_file = archive_file.replace("~/", "~{}/".format(archive_user), 1)
    ftput_command = "ftget -u {} -h {} '{}' '{}'".format(ftuser, ftarchive, archive_file, local_file)
    logger.debug("FTGET command launched %s" % ftput_command)
    try:
        out = subprocess.check_output(ftput_command, shell=True)
        logger.debug(out)
        # This test should be useless (an error is raised in case of not existing file)
        if "FT_OK" in str(out):
            logger.debug("File transfer OK for %s" % local_file)
        else:
            logger.debug("File transfer nOK for %s" % local_file)
            return (archive_file, local_file)
    except subprocess.CalledProcessError:
        logger.debug("File transfer nOK for %s" % local_file)
        return (archive_file, local_file)


@change_node
def do_transfer(files_list, mail=None, max_trials=5, ftuser=getpass.getuser(), archive_user=getpass.getuser(),
                ftarchive="hendrix.meteo.fr", expid="unknown", step="unknown", verbose=False, max_procs=1,
                testing=False):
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

        while len(to_transfer) > 0 and trial < max_trials:
            trial += 1
            logger.debug("Trial's number %d" % trial)
            tmp_to_transfer = launch_several_processes(call_transfer, list_values=to_transfer, max_procs=max_procs,
                                                       fixed_options=dict(ftuser=ftuser, ftarchive=ftarchive,
                                                                          archive_user=archive_user))
            to_transfer = [f for f in tmp_to_transfer if f is not None]

        if len(to_transfer) > 0:
            msg_content = "After {} transfer trials, transfer failure for the following files from {}\n".format(trial, ftarchive) + \
                          "\n".join([" ".join(files_name) for files_name in to_transfer])
            subject = "Experiment {} - ftget fail - step {}".format(expid, step)
            send_mail(dest=mail, subject=subject, text=msg_content)
        else:
            msg_content = "Transfer successful for {} files [ after {} trial(s) ]".format(nb_files, trial)
        logger.info(msg_content)

        if len(to_transfer) > 0:
            sys.exit("Could not get all files...")


def check_data_on_run_server_and_archive(input_dir, backup_input_dir, archive_server, ftuser=getpass.getuser(),
                                         archive_user=getpass.getuser(), max_trials=5, max_procs=1):
    logger = get_logger()
    # Check files on current server
    os.chdir(input_dir)
    list_input_dirs = glob.glob("*")
    list_input_dirs_ok = list()
    for d in list_input_dirs:
        if len(glob.glob(os.sep.join([d, "*"]))) > 0:
            list_input_dirs_ok.append(d)
    # Check archive files on archive
    file_cmd = "tmp.cmd"
    file_result = "tmp.result"
    with open(file_cmd, "w") as fic_cmd:
        fic_cmd.write("ls %s\n" % backup_input_dir)
    out = subprocess.check_output("ftp %s < %s | grep -E -v -e 'Interactive'" % (archive_server, file_cmd), shell=True)
    out = str(out)
    out = [l for l in out.split("\n") if len(l) > 0]
    # Check that no input directory is empty
    list_dirs_to_get = list()
    for d in out:
        if not any([d2 in d for d2 in list_input_dirs_ok]):
            list_dirs_to_get.append((d, os.sep.join([input_dir, os.path.basename(d)])))
    # Get files from archive
    trial = 0
    while len(list_dirs_to_get) > 0 and trial < max_trials:
        trial += 1
        logger.debug("Trial's number %d" % trial)
        list_dirs_not_get = launch_several_processes(call_transfer, list_values=list_dirs_to_get, max_procs=max_procs,
                                                     fixed_options=dict(ftuser=ftuser, ftarchive=archive_server,
                                                                        archive_user=archive_user))
        list_dirs_not_get = [f for f in list_dirs_not_get if f is not None]
        list_dirs_get = [f[1] for f in list_dirs_to_get if f not in list_dirs_not_get]
        for f in list_dirs_get:
            os.rmdir(f.replace(".tar", ""))
            subprocess.check_call("tar -xvf %s" % f, shell=True)
        list_dirs_to_get = list_dirs_not_get
    if len(list_dirs_to_get) > 0:
        logger.error("Issue getting datafiles")
        raise AssembleAndQCError("Issue getting datafiles")


if __name__ == "__main__":
    args = parse_args()
    change_log_file(default=True)
    do_transfer(**args.__dict__)
