#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Functions to deal with archive.
"""
from __future__ import unicode_literals, print_function, absolute_import, division

import copy
import getpass
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import six

from toolbox.assemble_and_QC.logger import get_logger, change_log_level
from toolbox.assemble_and_QC.mail_sender import send_mail
from toolbox.assemble_and_QC.multiprocessing_interface import launch_several_processes
from toolbox.assemble_and_QC.utilities import glob_re_regexp


def add_to_transfer(current_file, archive_dir):
    archive_file = os.sep.join([archive_dir, os.path.basename(current_file)])
    return current_file, archive_file


def add_content_to_transfer(current_dir, archive_dir, patterns, target_protocol=None, target_server=None, target_user=None):
    logger = get_logger()
    rep = list()
    files_list = list_files(current_dir, patterns, target_protocol=target_protocol, target_server=target_server,
                            target_user=target_user)
    for f in files_list:
        logger.debug("Add file to %s to transfer list" % f)
        rep.append(add_to_transfer(current_file=f, archive_dir=archive_dir))
    return rep


def filter_files_list(files_list, patterns):
    filtered_files_list = [f for f in files_list if any([re.compile(pattern).match(os.path.basename(f)) is not None
                                                         for pattern in patterns])]
    return sorted(filtered_files_list)


def list_files_local(target_directory, patterns):
    files_list = os.listdir(target_directory)
    return filter_files_list(files_list, patterns)


def list_files_ssh(target_server, target_user, target_directory, patterns):
    files_list = subprocess.check_output("ssh {}@{} 'cd {}; ls'".format(target_user, target_server, target_directory), shell=True)
    files_list = files_list.decode("utf-8").strip(os.linesep).split(os.linesep)
    return filter_files_list(files_list, patterns)


def list_files_ftp(target_server, target_user, target_directory, patterns):
    files_list = subprocess.check_output("echo 'cd {} \n ls *' | ftp {}".format(target_directory, target_server), shell=True)
    files_list = files_list.decode("utf-8").strip(os.linesep).split(os.linesep)[1:]
    files_list = [elt.split(" ")[-1] for elt in files_list]
    return filter_files_list(files_list, patterns)


def list_files_hshell(target_directory, patterns):
    tmp_desc, tmp_output_file = tempfile.mkstemp()
    os.close(tmp_desc)
    rep = subprocess.check_output("module load hpss; echo 'cd {} \n flist {}' | hshell".format(target_directory,
                                                                                               tmp_output_file))
    with open(tmp_output_file, "r", encoding="utf-8") as f:
        files_list = f.read()
        files_list = files_list.strip(os.linesep).split(os.linesep)
    os.remove(tmp_output_file)
    return filter_files_list(files_list, patterns)


def prestage_file_hshell(filename):
    sys_name = os.uname()[1]
    command = "module load hpss; hstage {}".format(filename)
    if "belenos" not in sys_name and "taranis" not in sys_name:
        command = 'ssh belenos \'{}\''.format(command)
    rep = subprocess.check_call(command)
    return rep


def list_files(target_directory, patterns, target_protocol=None, target_server=None, target_user=None):
    if target_protocol in ["ftp", "ftserv"]:
        files_list = list_files_ftp(target_server, target_user, target_directory, patterns)
    elif target_protocol in ["ssh", "scp", "rsync"]:
        files_list = list_files_ssh(target_server, target_user, target_directory, patterns)
    elif target_protocol in ["hshell", ]:
        files_list = list_files_hshell(target_directory, patterns)
    elif target_protocol in ["copy", "move", "link"] or target_server in ["local", None]:
        files_list = list_files_local(target_directory, patterns)
    else:
        logger = get_logger()
        logger.error("Unkwown protocol {}".format(target_protocol))
        raise ValueError("Unkwown protocol {}".format(target_protocol))
    return [os.sep.join([target_directory, f]) for f in files_list]



def are_files_in_tar(tar_file, files_to_check):
    logger = get_logger()
    if not os.path.isfile(tar_file):
        logger.error("File {} does not exist".format(tar_file))
        raise FileExistsError("File {} does not exist".format(tar_file))
    elif not(tar_file.endswith(".tar")):
        logger.error("Try to extract a file from a non archive file {}".format(tar_file))
        raise ValueError("Try to extract a file from a non archive file {}".format(tar_file))
    else:
        tar_list = subprocess.check_output("tar -tvf {}".format(tar_file), shell=True)
        tar_list = tar_list.decode("utf-8").strip(os.linesep).split(os.linesep)
        tar_list = [elt.split(" ")[-1] for elt in tar_list]
        return [file_to_check in tar_list for file_to_check in files_to_check]


def extract_file_from_tar(tar_file, files_to_extract, target_directory, remove_if_ok=False):
    logger = get_logger()
    files_to_extract_dict = {tar: local for (local, tar) in files_to_extract}
    files_to_extract_tar = list(files_to_extract_dict)
    files_in = are_files_in_tar(tar_file, files_to_extract_tar)
    if all(files_in):
        with tempfile.TemporaryDirectory(dir=target_directory, prefix="tmp") as tmp_dir:
            subprocess.check_call("tar -xvf {} -C {} {}".format(tar_file, tmp_dir, " ".join(files_to_extract_tar)), shell=True)

            if all(os.path.exists(os.sep.join([tmp_dir, f])) for f in list(files_to_extract_dict)):
                logger.debug("All files have been successfully extracted.")
                if remove_if_ok:
                    os.remove(tar_file)
                for f in sorted(list(files_to_extract_dict)):
                    shutil.move(os.sep.join([tmp_dir, f]), os.sep.join([target_directory, files_to_extract_dict[f]]))
            else:
                logger.error("Not all files can be extracted from tar {}".format(tar_file))
                raise OSError("Not all files can be extracted from tar {}".format(tar_file))
    else:
        logger.error("Not all files can be retrieved from tar: missing \n{}.".format(os.linesep.join([f for (f, ok) in zip(files_to_extract_tar, files_in) if not ok])))
        raise ValueError("Not all files can be retrieved from tar: missing \n{}.".format(os.linesep.join([f for (f, ok) in zip(files_to_extract_tar, files_in) if not ok])))


def update_transfert_file(content, transfer_file):
    with open(transfer_file, "a") as transfer_fic:
        transfer_fic.write(os.linesep.join([""] + [" ".join(elt) for elt in content]))


def add_to_transfer_file(current_file, archive_dir, transfert_file):
    update_transfert_file(content=[add_to_transfer(current_file, archive_dir), ], transfer_file=transfert_file)


def add_content_to_transfer_file(directory, archive_dir, transfert_file, patterns):
    content = add_content_to_transfer(current_dir=directory, archive_dir=archive_dir, patterns=patterns)
    update_transfert_file(content=content, transfer_file=transfert_file)


def call_transfer_ftserv(local_file, archive_file, action_command, protocol_user=getpass.getuser(),
                         archive_server="hendrix.meteo.fr"):
    logger = get_logger()
    if (action_command in ["put", ] and os.path.getsize(local_file) != 0) or action_command not in ["put", ]:
        if action_command in ["get", ]:
            protocol_command_line = "ft{} -u {} -h {} '{}' '{}'".format(action_command, protocol_user, archive_server,
                                                                        archive_file, local_file)
        elif action_command in ["put", ]:
            protocol_command_line = "ft{} -o mkdir -u {} -h {} '{}' '{}'".format(action_command, protocol_user, archive_server,
                                                                        local_file, archive_file)
        else:
            logger.error("Unknown action %s" % action_command)
            raise ValueError("Unknown action %s" % action_command)
        logger.debug("{} command launched {}".format(action_command.upper(), protocol_command_line))
        try:
            out = subprocess.check_output(protocol_command_line, shell=True)
            logger.debug(out)
            # This test should be useless (an error is raised in case of not existing file)
            if "FT_OK" in str(out) or "Transfer complete" in str(out):
                logger.debug("File transfer OK for %s" % local_file)
            else:
                logger.debug("File transfer nOK for %s" % local_file)
                return archive_file, local_file
        except subprocess.CalledProcessError:
            logger.debug("File transfer nOK for %s" % local_file)
            return archive_file, local_file
    else:
        logger.warning("File %s is empty, %s transfer skipped" % (action_command.upper(), local_file))
        return None


def call_transfer_ssh(local_file, archive_file, action_command, protocol_user=getpass.getuser(),
                      archive_server="dummy", protocol_command="scp"):
    logger = get_logger()
    if action_command in ["get", ]:
        protocol_command_line = "{} {}@{}:{} {}".format(protocol_command, protocol_user, archive_server, archive_file,
                                                        local_file)
    elif action_command in ["put", ]:
        protocol_command_line = "ssh {}@{} 'mkdir -p {}';".format(protocol_user, archive_server, os.path.dirname(archive_file))
        protocol_command_line += " {} {} {}@{}:{}".format(protocol_command, local_file, protocol_user, archive_server,
                                                        archive_file)
    else:
        logger.error("Unknown action %s" % action_command)
        raise ValueError("Unknown action %s" % action_command)
    logger.debug("{} command launched {}".format(action_command.upper(), protocol_command_line))
    try:
        out = subprocess.check_output(protocol_command_line, shell=True)
        logger.debug(out)
        # This test should be useless (an error is raised in case of not existing file)
        logger.debug("File transfer OK for %s" % local_file)
        return None
    except subprocess.CalledProcessError:
        logger.debug("File transfer nOK for %s" % local_file)
        return archive_file, local_file


def call_transfer_copy(local_file, archive_file, action_command, protocol_command="copy"):
    logger = get_logger()
    if action_command in ["get", ]:
        files_order = (archive_file, local_file)
    elif action_command in ["put", ]:
        files_order = (local_file, archive_file)
    else:
        logger.error("Unknown action %s" % action_command)
        raise ValueError("Unknown action %s" % action_command)
    try:
        target_dir = os.path.dirname(files_order[1])
        os.makedirs(target_dir, exist_ok=True)
        if protocol_command in ["copy", ]:
            shutil.copyfile(*files_order)
        elif protocol_command in ["move", ]:
            shutil.move(*files_order)
        elif protocol_command in ["link", ]:
            os.symlink(*files_order)
        else:
            logger.error("Unknown protocol %s" % protocol_command)
            raise ValueError("Unknown protocol %s" % protocol_command)
        logger.debug("File transfer OK for %s" % local_file)
        return None
    except subprocess.CalledProcessError:
        logger.debug("File transfer nOK for %s" % local_file)
        return archive_file, local_file


def call_transfer(files_transfert, action_command, protocol_user=getpass.getuser(),
                  archive_user=getpass.getuser(), archive_server="dummy", protocol_command="scp",
                  remove_files=False, transfer_time=False, call_prestaging=False):
    logger = get_logger()
    if action_command in ["get", ]:
        archive_file, local_file = files_transfert
        Path(os.path.dirname(local_file)).mkdir(parents=True, exist_ok=True)
    elif action_command in ["put", ]:
        local_file, archive_file = files_transfert
    else:
        logger.error("Unknown action %s" % action_command)
        raise ValueError("Unknown action %s" % action_command)
    if archive_file.startswith("~/"):
        archive_file = archive_file.replace("~/", "~{}/".format(archive_user), 1)
    if call_prestaging and action_command in ["get", ] and protocol_command in ["ftserv, "]:
        rep = prestage_file_hshell(archive_file)
    if transfer_time:
        time_start = time.time()
    if protocol_command in ["ftserv", ]:
        rep = call_transfer_ftserv(local_file=local_file, archive_file=archive_file, action_command=action_command,
                                   protocol_user=protocol_user, archive_server=archive_server)
    elif protocol_command.startswith("ssh") or protocol_command.startswith("rsync") or protocol_command in ["scp", ]:
        if protocol_command.startswith("ssh"):
            protocol_command = "scp"
        rep = call_transfer_ssh(local_file=local_file, archive_file=archive_file, action_command=action_command,
                                protocol_user=protocol_user, archive_server=archive_server,
                                protocol_command=protocol_command)
    elif protocol_command in ["copy", "move", "link"]:
        rep = call_transfer_copy(local_file=local_file, archive_file=archive_file, action_command=action_command,
                                 protocol_command=protocol_command)
    else:
        logger.error("Unknown protocol %s" % protocol_command)
        raise ValueError("Unknown protocol %s" % protocol_command)
    if transfer_time:
        time_end = time.time()
        if action_command in ["get", ]:
            logger.debug("Transfer of %s to %s in %s" % (archive_file, local_file, time_end - time_start))
        elif action_command in ["put", ]:
            logger.debug("Transfer of %s to %s in %s" % (local_file, archive_file, time_end - time_start))
    if rep is None and remove_files:
        os.remove(local_file)
    return rep


def change_node(function):

    def changed_function(*args, **kwargs):
        current_script = os.path.abspath(__file__)
        current_script = current_script.replace("archive_tools.py", "archive_{}.py".format(kwargs["action_command"]))
        eclis_path = os.path.dirname(os.path.dirname(os.path.dirname(current_script)))
        if "files_list" in kwargs:
            list_files = kwargs.pop("files_list")
            args = ["\\\"\"%s\"\\\"" % list_files, *args]
        command = 'ssh {} \'export ECLIS_DEFAULT_SENDER="{}" ECLIS_SMTP="{}" ECLIS_SEND_MAIL="{}" ; ' \
                  'module load {} > /dev/null 2>&1 ; export PYTHONPATH=$PYTHONPATH:{} ;' \
                  'python {} {} {}\''.format(target, os.environ.get("ECLIS_DEFAULT_SENDER", ""),
                                             os.environ.get("ECLIS_SMTP", ""), os.environ.get("ECLIS_SEND_MAIL", ""),
                                             python_version, eclis_path, current_script,
                                             " ".join(args),
                                             " ".join(['--{}="{}"'.format(key, value)
                                                       for (key, value) in kwargs.items()]))
        output = subprocess.call(command, shell=True)
        if output != 0:
            sys.exit(output)

    logger = get_logger()
    sys_name = os.uname()[1]
    if "transfert" not in sys_name and not sys_name.startswith("px") and not sys_name.startswith("sx"):
        target = os.environ.get("ECLIS_PING_NODE", None)
        python_version = os.environ.get("ECLIS_PING_NODE_PYTHON", "python")
        logger.debug("Get files on target node %s" % target)
        return changed_function
    else:
        logger.debug("Get files on current node %s" % sys_name)
        return function


@change_node
def do_transfer(files_list, action_command, mail=None, max_trials=5, protocol_user=getpass.getuser(),
                archive_user=getpass.getuser(), archive_server="hendrix.meteo.fr", protocol_archive_server="ftserv",
                expid="unknown", step="unknown", verbose=False, max_procs=1, testing=False, compressed=False,
                remove_files=False, fails_on_error=True, keep_compressed=False, transfer_time=False,
                call_prestaging=False):
    # TODO : utiliser les listes de fichiers plutôt que des fichiers unitaires pour le transfert
    logger = get_logger()
    if verbose:
        change_log_level("debug")
    if mail is not None and len(mail) == 0:
        mail = None
    # Read the files to be transferred
    if isinstance(files_list, six.string_types) and os.path.isfile(files_list):
        with open(files_list) as fic:
            to_transfer = [line.rstrip(os.linesep).split(" ") for line in fic.readlines()
                           if len(line.rstrip(os.linesep).strip()) > 0]
        os.remove(files_list)
    elif isinstance(files_list, list):
        to_transfer = copy.deepcopy(files_list)
    else:
        to_transfer = list()
    nb_files = len(to_transfer)
    # Check that at least one file must be transferred
    if nb_files > 0:
        logger.debug("Files to transfer: %s" % to_transfer)
        if compressed is not False:
            target_dir = os.path.dirname(to_transfer[0][1])
            source_dir = os.path.dirname(to_transfer[0][0])
            compressed_filepath = os.sep.join([source_dir, compressed])
            cwd = os.getcwd()
            os.chdir(source_dir)
            command_line_tar = " ".join(["tar -cvf", compressed_filepath] + [os.path.basename(f[0]) for f in to_transfer])
            subprocess.check_call(command_line_tar, shell=True)
            os.chdir(cwd)
            if remove_files:
                for f in to_transfer:
                    os.remove(f[0])
            to_transfer = [(compressed_filepath, os.sep.join([target_dir, compressed])), ]
            logger.debug("Compressed files to transfer: %s" % to_transfer)

        trial = 0

        while len(to_transfer) > 0 and trial < max_trials:
            trial += 1
            logger.debug("Trial's number %d" % trial)
            tmp_to_transfer = launch_several_processes(call_transfer, list_values=to_transfer, max_procs=max_procs,
                                                       fixed_options=dict(protocol_user=protocol_user,
                                                                          archive_server=archive_server,
                                                                          remove_files=(compressed is not False and
                                                                                        not keep_compressed) or
                                                                                       (compressed is False and
                                                                                        remove_files),
                                                                          archive_user=archive_user,
                                                                          action_command=action_command,
                                                                          protocol_command=protocol_archive_server,
                                                                          transfer_time=transfer_time,
                                                                          call_prestaging=call_prestaging))
            to_transfer = [f for f in tmp_to_transfer if f is not None]

        if len(to_transfer) > 0:
            msg_content = "After {} transfer trials, transfer failure for the following files {} {}\n{}".format(
                trial,
                "from" if action_command in ["get", ] else "to",
                archive_server,
                "\n".join([" ".join(files_name) for files_name in to_transfer])
            )
            subject = "Experiment {} - {} fail - step {}".format(expid, action_command.upper(), step)
            send_mail(dest=mail, subject=subject, text=msg_content)
        else:
            msg_content = "Transfer successful for {} files [ after {} trial(s) ]".format(nb_files, trial)
        logger.info(msg_content)

    if fails_on_error:
        if len(to_transfer) > 0:
            raise ValueError("Could not %s all files..." % action_command.upper())
            sys.exit(1)
    else:
        return to_transfer
