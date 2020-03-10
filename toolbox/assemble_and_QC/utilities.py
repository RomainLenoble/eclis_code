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
import sys
import inspect
import re

from .logger import get_logger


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
    logger = get_logger()
    for pattern in patterns:
        logger.debug("Deal with pattern: %s" % pattern)
        files_list = glob_re_regexp(pattern=pattern, input_dir=directory)
        logger.debug("Elements found: %s" % files_list)
        files_list = [f for f in files_list if os.path.isfile(f)]
        logger.debug("Files found: %s" % files_list)
        for f in files_list:
            logger.debug("Add file to %s to transfer list %s" % (f, transfert_file))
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
    logger = get_logger()
    if testing:
        logger.debug("Cat-ing theses files %s" % list_files)
    if len(list_files) <= 0:
        logger.error("Void list of files")
        raise ValueError("Void list of files")
    elif len(list_files) == 1:
        logger.debug("Deal with the concatenation of a single file %s" % list_files[0])
        if testing:
            name = os.path.basename(list_files[0])
            name.replace(".nc", "_{}.nc".format(str(total_size)))
            open(os.path.sep.join([output_dir, name]), "a").close()
            logger.debug("Create %s" % name)
        else:
            shutil.copy(list_files[0], output_dir)
            logger.debug("Copy the file to %s" % output_dir)
    else:
        actual_begin = list_begins[0]
        old_begin = list_begins[-1]
        name = list_files[-1].replace(old_begin, actual_begin, 1)
        name = os.sep.join([output_dir, os.path.basename(name)])
        logger.debug("The name of the newly concatenate file will be %s" % name)
        if testing:
            name = name.replace(".nc", "_{}.nc".format(str(total_size)))
            open(name, "a").close()
            logger.debug("Create %s" % name)
        else:
            logger.debug("Launch ncrcat...")
            logger.debug(subprocess.check_output("ncrcat --version", shell=True))
            command_line = 'ncrcat -h -H -O {} {}'.format(" ".join(list_files), name)
            logger.debug(command_line)
            logger.debug(subprocess.check_output(command_line, shell=True))
            logger.debug("Launch ncatted...")
            logger.debug(subprocess.check_output("ncatted --version", shell=True))
            command_line = 'ncatted -h -O -a tracking_id,global,m,c,"hdl:{}/{}" {}'.format(hdl, uuidgen, name)
            logger.debug(command_line)
            logger.debug(subprocess.check_output(command_line, shell=True))
    if not testing and not no_delete:
        logger.debug("Make house keeping")
        for a_file in list_files:
            logger.debug("Remove %s" % a_file)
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


def glob_re_regexp(pattern, input_dir=None):
    compiled_pattern = re.compile(pattern)
    if input_dir is None:
        obj_list = glob.glob(r"*")
    else:
        obj_list = glob.glob(os.sep.join([input_dir, r"*"]))
    obj_list = [f for f in obj_list if compiled_pattern.match(os.path.basename(f)) is not None]
    return obj_list
