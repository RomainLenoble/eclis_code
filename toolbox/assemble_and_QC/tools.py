#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Tools used in assembling and quality control check
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import os
import shutil
import sys
import re
import copy
import glob

from toolbox.assemble_and_QC.logger import get_logger
from toolbox.assemble_and_QC.mail_sender import send_mail
from toolbox.assemble_and_QC.utilities import value2string, glob_re_regexp


class AssembleAndQCError(Exception):

    def __init__(self, *args, **kwargs):
        expid = kwargs.get("expid", "EXPID")
        listings = kwargs.get("listings", "Unknown")
        dest = kwargs.get("dest", None)
        send = kwargs.get("send", os.environ["USER"])
        subject = "Issue during final steps of {}".format(expid)
        self.value = "\n".join(args)
        self.text = "Some steps performed by script assemble_and_QC.py did not succeed. You must cure that.\n" \
                    "Investigate the issue by looking at the two last listings in directory {}.".format(listings)
        if len(args) > 0:
            self.text = "\n".join([self.text, self.value])
        send_mail(sender=send, dest=dest, subject=subject, text=self.text)

    def __str__(self):
        return repr(self.value)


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
    if copy_method in ["move", ]:
        shutil.move(current_file, tmp_dir)
        local_filename = os.sep.join([tmp_dir, file_basename])
    elif copy_method in ["copy", ]:
        shutil.copy2(current_file, tmp_dir)
        local_filename = os.sep.join([tmp_dir, file_basename])
    else:
        local_filename = os.path.abspath(current_file)
    add_to_transfer_file(local_filename, archive_dir, transfert_file)


conf_value_regexp = r"\s*(?P<key>\w+)\s*=\s*(?P<value>.*)\s*"
date_value_regexp = r"(?P<date>\d{8}-\d{2}:\d{2}:\d{2})"
conf_add_regexp = re.compile(r"^\s*#(\s*{}\s+-\s+Define)?{}$".format(date_value_regexp, conf_value_regexp))
conf_value_regexp = re.compile("^{}$".format(conf_value_regexp))


def read_conf_file(filename):
    if not os.path.isfile(filename):
        raise OSError("Could not find file %s" % filename)
    rep = dict()
    comment = list()
    with open(filename, "r") as fic:
        content = fic.read()
    content = content.split(os.linesep)
    content = [c.strip() for c in content if len(c.strip()) > 0]
    for l in content:
        match_add = conf_add_regexp.match(l)
        match_value = conf_value_regexp.match(l)
        if match_add is not None:
            key = match_add.groupdict()["key"]
        elif l.startswith("#"):
            comment.append(l)
        elif match_value is not None:
            key = match_value.groupdict()["key"]
            value = match_value.groupdict()["value"]
            value = interpret_conf_value(value)
            rep[key] = value
        else:
            raise ValueError("Could not interpret line %s" % l)
    return rep, comment


int_match = re.compile(r"^\s*(?P<val>\d+)\s*$")
string_match_1 = re.compile(r"^\s*u?'(?P<val>.*)'\s*$")
string_match_2 = re.compile(r'^\s*^u?"(?P<val>.*)"\s*$')


def interpret_conf_value(value):
    if value in ["False", "false"]:
        value = False
    elif value in ["True", "true"]:
        value = True
    elif value in ["None", "none", ""]:
        value = None
    elif int_match.match(value) is not None:
        value = int(int_match.match(value).groupdict()["val"])
    elif string_match_1.match(value) is not None:
        value = string_match_1.match(value).groupdict()["val"]
    elif string_match_2.match(value) is not None:
        value = string_match_2.match(value).groupdict()["val"]
    elif value.startswith("[") and value.endswith("]"):
        value = value.lstrip("[").rstrip("]").split(",")
        value = [c.strip() for c in value]
        value = [interpret_conf_value(c) for c in value if len(c) > 0]
    elif " " in value:
        value = [v.strip() for v in value.split(" ")]
    return value


def write_conf_file(conf_values, comment, filename):
    with open(filename, "w") as fic:
        fic.write("\n".join(comment))
        fic.write("\n\n")
        for key in sorted(list(conf_values)):
            fic.write("\n{}={}\n\n".format(value2string(key), value2string(conf_values[key])))


conf_file_regexp = r"^\s*(?P<key>{})\s*=\s*(?P<value>[^#]+)\s*.*$"


def read_expid_conf_file(filename, key):
    with open(filename, "r") as fic:
        content = fic.read()
        content = content.split("\n")
    regexp = re.compile(conf_file_regexp.format(key))
    content = [c for c in content if regexp.match(c)]
    if len(content) > 0:
        value = regexp.match(content[-1]).groupdict()["value"]
        value = value.strip(" ")
        if value.startswith('"') and value.endswith('"'):
            value = value.strip('"')
        if value.startswith("'") and value.endswith("'"):
            value = value.strip("'")
    else:
        value = None
    return value


def find_conf_file(filename):
    files_found = glob.glob(filename + ".*")
    if len(files_found) == 0:
        files_found = filename + ".0"
        next_file = filename + ".0"
    elif len(files_found) == 1:
        files_found = files_found[0]
        next_nb = int(files_found.split(".")[-1])
        next_file = filename + ".%s" % (next_nb + 1)
    else:
        list_numbers = list()
        match_regexp = re.compile("^(.*).postpro.(?P<nb>\d+)$")
        for elt in files_found:
            match_elt = match_regexp.match(elt)
            if match_elt:
                list_numbers.append(int(match_elt.groupdict()["nb"]))
        list_numbers = sorted(list_numbers)
        files_found = filename + ".%s" % (list_numbers[-1])
        next_file = filename + ".%s" % (list_numbers[-1] + 1)
    return files_found, next_file


def find_default_conf_values(conf_file, source_conf_file, keys_from_source_conf_file):
    if conf_file is not None and os.path.isfile(conf_file):
        conf_dict, comments = read_conf_file(conf_file)
    else:
        conf_dict = dict()
        comments = list()
    if source_conf_file is not None and source_conf_file != conf_file and os.path.isfile(source_conf_file):
        source_conf_dict, _ = read_conf_file(source_conf_file)
    else:
        source_conf_dict = dict()
    rep_dict = dict()
    for key in set(list(conf_dict) + list(source_conf_dict)):
        if key in keys_from_source_conf_file and key in source_conf_dict:
            rep_dict[key] = copy.deepcopy(source_conf_dict[key])
        elif key in conf_dict:
            rep_dict[key] = copy.deepcopy(conf_dict[key])
    return rep_dict, comments


def exec_file(filename, global_vars=globals(), local_vars=locals()):
    if sys.version.startswith("2."):
        execfile(filename, global_vars, local_vars)
    elif sys.version.startswith("3."):
        with open(filename, "r") as fic:
            content = fic.read()
        exec(content, global_vars, local_vars)


def get_default_value(args_values, conf_values):
    for key in list(args_values):
        args_value = args_values[key]
        if key in conf_values:
            conf_value = conf_values[key]
            if args_value != conf_value:
                conf_values[key] = args_value
        else:
            conf_values[key] = args_value
    return args_values, conf_values


def find_experiment_from_relanrc(expid, user):
    relanrc_path = os.path.expanduser("~{}/.relances/relanrc".format(user))
    with open(relanrc_path, "r") as f:
        content = f.readlines()
    reg = re.compile("{}=(?P<path>.*)".format(expid))
    content = [reg.match(elt).groupdict()["path"] for elt in content if reg.match(elt) is not None]
    if len(content) == 0:
        raise ValueError("Could not find expid %s in relanrc for user %s. Provide GROUP of the expid to find it" % (expid, user))
    elif len(content) > 1:
        raise ValueError("Found several values for expid %s of user %s. Error" % (expid, user))
    else:
        return content[0]
