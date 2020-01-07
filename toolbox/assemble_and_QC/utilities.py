#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Tools used in assembling and quality control check
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import os
import smtplib
import shutil
import subprocess
import glob


class AssembleAndQCError(Exception):

    def __init__(self, *args, **kwargs):
        expid = kwargs.get("expid", "EXPID")
        listings = kwargs.get("listings", "Unknown")
        dest = kwargs.get("dest", None)
        send = kwargs.get("send", os.environ["USER"])
        subject = "Issue during final steps of {}".format(expid)
        self.value = "\n".join(args)
        self.text = "Some steps performed by script assemble_and_QC_rewrite.sh did not succeed. You must cure that.\n" \
                    "Investigate the issue by looking at the two last listings in directory {}.".format(listings)
        if len(args) > 0:
            self.text = "\n".join([self.text, self.value])
        send_mail(send=send, dest=dest, subject=subject, text=self.text)

    def __str__(self):
        return repr(self.value)


def send_mail(send=os.environ["USER"], dest=None, subject=None, text=None):
    if dest is not None:
        msg = "From: {}\nSubject: {}\n\n{}".format(send, subject, text)
        smtp = smtplib.SMTP("localhost")
        smtp.sendmail(send, dest, msg)
        smtp.close()


def add_to_transfer_file(current_file, archive_dir, transfert_file):
    archive_file = os.sep.join([archive_dir, os.path.basename(current_file)])
    with open(transfert_file, "a") as transfert_fic:
        transfert_fic.write("{} {}\n".format(current_file, archive_file))


def add_content_to_transfer_file(directory, archive_dir, transfert_file, patterns):
    for pattern in patterns:
        files_list = glob.glob(os.sep.join([directory, pattern]))
        files_list = [f for f in files_list if os.path.isfile(f)]
        for f in files_list:
            add_to_transfer_file(current_file=f, archive_dir=archive_dir, transfert_file=transfert_file)


def move_file_and_add_to_transfer_file(current_file, archive_dir, tmp_dir, transfert_file, copy_method="move"):
    file_basename = os.path.basename(current_file)
    if copy_method == "move":
        shutil.move(current_file, tmp_dir)
        local_filename = os.sep.join([tmp_dir, file_basename])
    elif copy_method == "copy":
        shutil.copy2(current_file, tmp_dir)
        local_filename = os.sep.join([tmp_dir, file_basename])
    else:
        local_filename = os.path.abspath(current_file)
    add_to_transfer_file(local_filename, archive_dir, transfert_file)


def add_to_log(*args, **kwargs):
    """
    Add string to the logfile if verbose level is set accordingly.
    :param args: string to be writen
    :param kwargs: must contain logfile (name of the log file) and verbose (boolean used to set the verbose level)
    """
    logfile = kwargs.get("logfile", None)
    verbose = kwargs.get("verbose", False)
    if verbose:
        if logfile is None:
            print(*args)
        else:
            with open(logfile, "a") as f:
                f.write(" ".join([str(arg) for arg in args]))
                f.write("\n")


def create_log_file(output_dir, args, verbose=False):
    """
    Create the log file
    :param six.string_types output_dir: directory in which outputs are produced
    :param list of six.string_types args: arguments to be used in logfile name
    :param bool verbose: verbose level
    :return: the log file name
    """
    log_dir = os.path.sep.join([output_dir, "log"])
    log = os.path.sep.join([log_dir, "_".join(args) + ".txt"])
    if os.path.exists(log):
        os.remove(log)
    try:
        os.makedirs(log_dir)
    except OSError:
        pass
    finally:
        if not os.path.isdir(log_dir):
            raise OSError("Could not create log directory %s" % log_dir)
        add_to_log("Create the log directory %s" % os.path.sep.join([output_dir, "log"]), logfile=log, verbose=verbose)
    return log


def concatenate_files(list_files, list_begins, output_dir, hdl, uuidgen, log, total_size=0, testing=False,
                      verbose=False, no_delete=False):
    """
    Concatenate input files and setting meta-data
    :param list of six.string_types list_files: List of the files to be concatenate
    :param list of six.string_types list_begins: List of the begin date of the files
    :param six.string_types output_dir: Directory in which the output should be placed
    :param six.string_types hdl: HDL of the output file
    :param six.string_types uuidgen: uuid of the output file
    :param six.string_types log: log filename
    :param int total_size: expected total size of the output file
    :param bool testing: is this launch only a test?
    :param bool verbose: should the code be launched in verbose mode?
    :param bool no_delete: should the files be deleted once catting is done?
    """
    if testing:
        add_to_log("Cat-ing theses files %s" % list_files, logfile=log, verbose=verbose)
    if len(list_files) <= 0:
        add_to_log("Void list of files", logfile=log, verbose=verbose)
        raise ValueError("Void list of files")
    elif len(list_files) == 1:
        list_files = list_files[0]
        add_to_log("Deal with the concatenation of a single file", list_files, verbose=verbose, logfile=log)
        if testing:
            name = os.path.basename(list_files)
            name.replace(".nc", "_{}.nc".format(str(total_size)))
            open(os.path.sep.join([output_dir, name]), "a").close()
            add_to_log("Create %s" % name, logfile=log, verbose=verbose)
        else:
            shutil.copy(list_files, output_dir)
            add_to_log("Copy the file to", output_dir, verbose=verbose, logfile=log)
    else:
        actual_begin = list_begins[0]
        old_begin = list_begins[-1]
        name = list_files[-1].replace(old_begin, actual_begin, 1)
        name = os.sep.join([output_dir, os.path.basename(name)])
        add_to_log("The name of the newly concatenate file will be", name, verbose=verbose, logfile=log)
        if testing:
            name = name.replace(".nc", "_{}.nc".format(str(total_size)))
            open(name, "a").close()
            add_to_log("Create %s" % name, logfile=log, verbose=verbose)
        else:
            add_to_log("Launch ncrcat...", verbose=verbose, logfile=log)
            with open(log, "a") as logfic:
                subprocess.check_call("ncrcat --version", shell=True, stdout=logfic)
                command_line = 'ncrcat -h -H -O {} {}'.format(" ".join(list_files), name)
                add_to_log(command_line, verbose=verbose, logfile=log)
                subprocess.check_call(command_line, shell=True, stdout=logfic)
            add_to_log("Launch ncatted...", verbose=verbose, logfile=log)
            with open(log, "a") as logfic:
                subprocess.check_call("ncatted --version", shell=True, stdout=logfic)
                command_line = 'ncatted -h -O -a tracking_id,global,m,c,"hdl:{}/{}" {}'.format(hdl, uuidgen, name)
                add_to_log(command_line, verbose=verbose, logfile=log)
                subprocess.check_call(command_line, shell=True, stdout=logfic)
    if not testing and not no_delete:
        add_to_log("Make house keeping", verbose=verbose, logfile=log)
        for a_file in list_files:
            os.remove(a_file)


def find_fixed_size(a_file, var):
    """
    Find the fixed size of a NetCDF file (coordinates, dim... but not value of the main field)
    :param six.string_types a_file: file from which the fixed size will be computed
    :param six.string_types var: variable contained by the file
    :return int: the fixed size of the file
    """
    fixed_fic = "fixfield.nc"
    subprocess.check_call("ncks -O -x -v {} {} {}".format(var, a_file, fixed_fic), shell=True)
    fixedsize = os.path.getsize(fixed_fic)
    os.remove(fixed_fic)
    return fixedsize


def check_files_size(sizes, fixedsize, max_size):
    """
    Check that the size of the concatenate one would not be greater than max_size.
    :param list of int sizes: list of the size of the files to concatenate
    :param int fixedsize: fixed size of the files
    :param int max_size: maximum allowe size
    :return bool: boolean indicating whether the size of the concatenate file would not be greater than max_size
    """
    total_size = 0
    for size in sizes:
        total_size += size - fixedsize
    if total_size <= max_size:
        return True, total_size
    else:
        return False, None
