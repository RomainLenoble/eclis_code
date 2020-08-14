#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script to launch assemble and QC.
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import argparse
import os
import random
import time
import string
import subprocess
import sys
from io import open
import six


# --------------------------------------------------------------------
# Define first variables and set environment variables
# --------------------------------------------------------------------
# Directory in which the Assemble and QC are placed
here = os.path.dirname(__file__)
# Directory in which ECliS scripts are placed
ECLIS = os.sep.join([here, ".."])

if not os.path.isdir(ECLIS):
    print("The version of ECLIS scripts used at experiment setup is no more available!")
    print("It was:", ECLIS)
    print("If post-processing is launched within a simulation, you may try to set variable ECLIS in [DIRREL]/[MNEMO].conf to a more recent version.")
    print("Else, point to a more recent version of job_postpro or try to export ECLIS variable before launch.")
else:
    print("The version of ECLIS used for the post-treatment is:", ECLIS)

os.environ["ECLIS"] = ECLIS
sys.path.append(ECLIS)
print("Update the path and python path to include ECLIS:")
print("PATH=%s" % os.environ["PATH"])
# --------------------------------------------------------------------
# Change the environment to use mtool
# --------------------------------------------------------------------
from cm_environment import set_eclis_environment


set_eclis_environment()


# --------------------------------------------------------------------
# Build the parser and the check type functions needed
# --------------------------------------------------------------------
def reformat_time_limit(time_limit):
    if isinstance(time_limit, six.string_types):
        if ":" in time_limit:
            time_limit = time_limit.split(":")
            # Build JJ:HH:MM:SS
            for i in range(4 - len(time_limit)):
                time_limit.insert(0, "00")
            # Convert into minutes
            time_limit = (int(time_limit[0] * 24) + int(time_limit[1])) * 60 + int(time_limit[2])
        else:
            time_limit = int(time_limit)
    if not isinstance(time_limit, int):
        raise argparse.ArgumentTypeError("Time limit should be an integer or a string [JJ:]HH:MM:SS.")
    return time_limit


def check_bool(value):
    if isinstance(value, bool):
        return value
    elif isinstance(value, (six.string_types, int)):
        if value in ["", "0", "no", "none", "None", "False", "false", 0]:
            return False
        elif value in ["1", "yes", "True", "true", 1]:
            return True
        else:
            try:
                return bool(value)
            except ValueError:
                raise argparse.ArgumentTypeError("%s is not a boolean" % value)
    else:
        raise TypeError("Unexpected case")


def check_int(value):
    if isinstance(value, int):
        return value
    elif isinstance(value, six.string_types) and value in ["none", "None", ""]:
        return None
    else:
        try:
            value = int(value)
            return value
        except ValueError:
            raise argparse.ArgumentTypeError("%s is not an integer" % value)


class CheckIntAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if values is not None:
            setattr(namespace, self.dest, values)
        else:
            setattr(namespace, self.dest, self.default)


def check_none_or_other(value):
    if value is None or value in ["", "none", "None"]:
        return None
    elif isinstance(value, six.string_types):
        return value.strip()
    else:
        return str(value).strip()


current_server = os.uname()[1]


parser = argparse.ArgumentParser()
parser.add_argument("--must_ncrcat", default=False, type=check_bool,
                    help="Should we assemble data from subdirs before any other task?")
parser.add_argument("--DONT_SEND", default=False, type=check_bool,
                    help="For the rare case one doesn't want to archive post-processed files")
parser.add_argument("--carry_on_ncrcat", default=False, type=check_bool,
                    help="Should a begun ncr-catting be carried on?")
parser.add_argument("--LSAVEORIGINALS", default=True, type=check_bool,
                    help="If working with data from local dir, default is to save a copy after assembling (if any) and before post-pro")
parser.add_argument("--max_trials", default=5, type=check_int, action=CheckIntAction,
                    help="Max trials number for archive server transfer")
parser.add_argument("--OUTPUTLOG", default="assemble_and_QC.out",
                    help="Output log file")
parser.add_argument("--ELAPSFRONT_AQC", default=os.environ.get("ELAPSFRONT_AQC", "08:00:00"), type=reformat_time_limit,
                    help="Transfer job time limit")
parser.add_argument("--ELAPS_AQC", default=os.environ.get("ELAPS_AQC", 1440), type=reformat_time_limit,
                    help="Compute job time limit")
if current_server.startswith("belenos") or current_server.startswith("taranis"):
    parser.add_argument("--MEMFRONT_AQC", default=os.environ.get("MEMFRONT_AQC", "2Gb"),
                        help="Transfer job memory limit")
    parser.add_argument("--QUEUE_AQC", default=os.environ.get("QUEUE_AQC", "normal256"),
                        help="Compute job queue")
    parser.add_argument("--MEM_AQC", default=os.environ.get("MEM_AQC", "240gb"),
                        help="Compute job memory limit")
else:
    parser.add_argument("--MEMFRONT_AQC", default=os.environ.get("MEMFRONT_AQC", "100Mb"),
                        help="Transfer job memory limit")
    parser.add_argument("--QUEUE_AQC", default=os.environ.get("QUEUE_AQC", "normal64"),
                        help="Compute job queue")
    parser.add_argument("--MEM_AQC", default=os.environ.get("MEM_AQC", "60gb"),
                        help="Compute job memory limit")
parser.add_argument("--QOS_AQC", default=os.environ.get("QOS_AQC", "normal"),
                    help="Compute job Quality Of Service")
parser.add_argument("--TASKSPN_AQC", default=os.environ.get("TASKSPN_AQC", 1), type=check_int, action=CheckIntAction,
                    help="Compute job tasks per node")
parser.add_argument("--NNP_AQC", default=os.environ.get("NNP_AQC", 40), type=check_int, action=CheckIntAction,
                    help="Compute job ...")
parser.add_argument("--NPROC_AQC", default=os.environ.get("NPROC_AQC", 1), type=check_int, action=CheckIntAction,
                    help="Compute job process number")
parser.add_argument("--NN_AQC", default=os.environ.get("NN_AQC", 1), type=check_int, action=CheckIntAction,
                    help="Compute job node number")
parser.add_argument("--ACCOUNT", default=os.environ.get("ACCOUNT", ""), help="Other account to be used (e.g. mgie)")
if current_server.startswith("beaufix") or current_server.startswith("prolix") or current_server.startswith("belenos") \
        or current_server.startswith("taranis"):
    default_maxproc = 40
else:
    default_maxproc = 1
parser.add_argument("--maxproc", default=os.environ.get("maxproc", default_maxproc), type=check_int,
                    action=CheckIntAction, help="Compute job max process")
parser.add_argument("--maxproc_ftput", default=os.environ.get("maxproc_ftput", default_maxproc), type=check_int,
                    action=CheckIntAction, help="Ftput max simultaneous processes")
parser.add_argument("--HDL", default=os.environ.get("HDL", "21.14100"),
                    help="...")
parser.add_argument("--PROJECT", default=os.environ.get("PROJECT", "default"),
                    help="Project name")
parser.add_argument("--testing", default=os.environ.get("testing", False), type=check_bool,
                    help="Use testing mode?")
parser.add_argument("--verbose", default=os.environ.get("verbose", False), type=check_bool,
                    help="Use verbose mode?")
parser.add_argument("--on_fly", default=os.environ.get("on_fly", False), type=check_bool,
                    help="Is post-processing done on the fly?")
parser.add_argument("--user", default=os.environ.get("user", os.environ["USER"]),
                    help="User who does the simulation")
parser.add_argument("--archive_user", default=os.environ.get("archive_user", os.environ["USER"]),
                    type=check_none_or_other, help="User on the archive server")
parser.add_argument("--archive_server", default=os.environ.get("archive_server", "hendrix.meteo.fr"),
                    help="Name of the archive server")
parser.add_argument("--RUNMAIL", default=os.environ.get("RUNMAIL", None), type=check_none_or_other,
                    help="E-mail to which info on the run of Assemble and QC should be sent")
parser.add_argument("--IOXKEEPDIR", default=os.environ.get("IOXKEEPDIR", None), type=check_none_or_other,
                    help='Local dir containing simulation output (can be "" -> get data from IOXOUTARCH)')
parser.add_argument("--IOXOUTARCH", default=os.environ.get("IOXOUTARCH", None), type=check_none_or_other,
                    help="Archive server input dir (if IOXKEEPDIR is empty) and default output dir")
parser.add_argument("--ALTOUTARCH", default=os.environ.get("ALTOUTARCH", None), type=check_none_or_other,
                    help="Archive server output dir (optional, default is IOXOUTARCH)")
parser.add_argument("--DATADIR", default=os.environ.get("DATADIR", None), type=check_none_or_other,
                    help="Directory in which the data will be placed on the current server")
parser.add_argument("--RELDIR", default=os.environ.get("RELDIR", None), type=check_none_or_other,
                    help="Relance directory")
parser.add_argument("--WORKDIR", default=os.environ.get("WORKDIR", None), type=check_none_or_other,
                    help="Directory in which the treatment will be done")
parser.add_argument("--RAZ_DATADIR", default=os.environ.get("RAZ_DATADIR", False), type=check_bool,
                    help="When getting files from hendrix, default is to re-use already dowloaded data")
parser.add_argument("--CAN_ERASE_DATADIR", default=os.environ.get("CAN_ERASE_DATADIR", None),
                    help="Can the data directory be deleted once assemble and QC is finished?")
parser.add_argument("--DONT_SAVE_LIST", default=os.environ.get("DONT_SAVE_LIST", None), type=check_none_or_other,
                    help="File containing the list of files not to save")
parser.add_argument("--DONT_SAVE_DIR", default=os.environ.get("DONT_SAVE_DIR", None), type=check_none_or_other,
                    help="Directory in which files not to save will be moved")
parser.add_argument("--EXPID", default=os.environ.get("EXPID", "Unknown"),
                    help="Id of the experiment")
parser.add_argument("--begin_date", default=os.environ.get("BEGIN_DATE", None), type=check_none_or_other,
                    help="Begin date of the data to post-process")
parser.add_argument("--end_date", default=os.environ.get("END_DATE", None), type=check_none_or_other,
                    help="End date of the data to post-process")
parser.add_argument("--patterns", action="append", default=list(),
                    help="Directory in which the treatment will be done")
parser.add_argument("--split_freq", default=os.environ.get("SPLIT_FREQ", None), type=check_none_or_other,
                    help="Either a file telling which split duration per (variable,table) or a MAXSIZE (Mbytes)")
parser.add_argument("--upostpro", default=os.environ.get("UPOSTPRO", None), type=check_none_or_other,
                    help="Script implementing datafiles post-processing")
parser.add_argument("--pre_upostpro", default=os.environ.get("PRE_UPOSTPRO", None), type=check_none_or_other,
                    help="Script implementing datafiles post-processing before ncrcatting")
parser.add_argument("--QC_is_blocking", default=os.environ.get("QC_is_blocking", True), type=check_bool,
                    help="Should the quality control check be blocking or not?"
                         "Change to 0 under your own responsibility")
parser.add_argument("--PrePARE", default=os.environ.get("PREPARE", None), type=check_none_or_other,
                    help="PrePARE script to be used")
parser.add_argument("--prepare_excluded_files", default=os.environ.get("PREPARE_EXCLUDED_FILES", None), type=check_none_or_other,
                    help="Files that should be excluded from prepare launch")
parser.add_argument("--lfix_stdnames", default=os.environ.get("LFIX_STDNAMES", 0), type=check_int,
                    action=CheckIntAction, help="...")
parser.add_argument("--NCTIME", default=os.environ.get("NCTIME", None), type=check_none_or_other,
                    help="NCTIME quality control script to be used")
parser.add_argument("--nctime_excluded_files", default=os.environ.get("NCTIME_EXCLUDED_FILES", None), type=check_none_or_other,
                    help="Files that should be excluded from nctime launch")
parser.add_argument("--nctime_max_proc", default=os.environ.get("NCTIME_MAX_PROC", 10), type=check_int,
                    action=CheckIntAction, help="Max proc number for NCTIME")
parser.add_argument("--PNQC", default=os.environ.get("PNQC", None), type=check_none_or_other,
                    help="PNQC script to be used")
args = parser.parse_args()


# --------------------------------------------------------------------
# Define additional variables and fix some values
# --------------------------------------------------------------------
if args.nctime_excluded_files is None:
    args.nctime_excluded_files = args.prepare_excluded_files
if len(args.patterns) == 0:
    args.patterns.append(os.environ.get("PATTERNS", ".*.nc"))
if args.split_freq is None:
    host_name = os.uname()[1]
    if host_name.startswith("beaufix") or host_name.startswith("prolix"):
        args.split_freq = "/scratch/CMIP6/V2/data/dr2xml/tl127/splitfreqs.dat"
    elif host_name.startswith("belenos") or host_name.startswith("taranis"):
        args.split_freq = "/scratch/work/rigoudyg/CMIP6/data/dr2xml/tl127/splitfreqs.dat"
    else:
        raise ValueError("Could not find a split_freq value.")


# Temporary job and output files
random.seed(time.time())
tmp_file_name = random.randint(0, 999999)
job_template = os.sep.join([ECLIS, "toolbox", "assemble_and_QC_template.py"])
job = os.path.abspath("assemble_and_QC.{tmp}.job".format(tmp=tmp_file_name))
output = os.path.abspath("assemble_and_QC.{tmp}.out".format(tmp=tmp_file_name))


def format_string(a_dict):

    def change_string(a_value):
        if isinstance(a_value, six.string_types):
            return "'%s'" % a_value
        if isinstance(a_value, (str, tuple, set, dict, int)):
            return str(a_value)
        else:
            return a_value

    for (key, value) in a_dict.items():
        a_dict[key] = change_string(value)
    return a_dict


substitute_dict = dict()
for key in sorted(args.__dict__):
    value = args.__dict__[key]
    if isinstance(value, six.string_types) and len(value) == 0:
        substitute_dict[key] = None
    else:
        substitute_dict[key] = value
substitute_dict["ECLIS"] = ECLIS
substitute_dict["LOG"] = output
substitute_dict = format_string(substitute_dict)
substitute_dict["MTOOL_PYTHON_INTERPRETER"] = os.environ.get("MTOOL_PYTHON_INTERPRETER", None)
if substitute_dict["ACCOUNT"] == None:
    substitute_dict["ACCOUNT"] = '""'
    substitute_dict["USE_OTHER_ACCOUNT"] = '"no"'
else:
    substitute_dict["USE_OTHER_ACCOUNT"] = '"yes"'
if substitute_dict["MTOOL_PYTHON_INTERPRETER"] is None:
    raise ValueError("Could not found an interpreter")


# --------------------------------------------------------------------
# Print the values of the variables
# --------------------------------------------------------------------
print("here=", here)

for (key, value) in substitute_dict.items():
    print("{key}={value}".format(key=key, value=value))


# --------------------------------------------------------------------
# Create the job file
# --------------------------------------------------------------------
with open(job_template, encoding="utf-8") as template_fic:
    content = template_fic.read()
content = string.Template(content)
content = content.substitute(**substitute_dict)
if os.path.exists(job):
    os.remove(job)
with open(job, "w") as job_fic:
    job_fic.write(content)


# --------------------------------------------------------------------
# Launch the job with mtool
# --------------------------------------------------------------------
mtool_command = os.sep.join([os.environ["MTOOL_ROOT"], "bin", "mtool_filter.pl"])
mtool_command = " ".join(["time", mtool_command])
mtool_command = " ".join([mtool_command, job, os.environ["CM_SUBMIT_METHOD"],
                          "--root={root}".format(root=os.environ["MTOOL_ROOT"])])
print(mtool_command)
rep = subprocess.check_output(mtool_command, shell=True, stderr=subprocess.STDOUT)
print(rep)
os.remove(job)
