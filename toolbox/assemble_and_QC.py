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
from datetime import datetime
import getpass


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
from toolbox.assemble_and_QC.utilities import read_conf_file, write_conf_file
from toolbox.assemble_and_QC.parser_utilities import reformat_time_limit, check_bool, check_int, check_none_or_other, \
    CheckIntAction, CustomedArgumentParser, format_string


set_eclis_environment()


# --------------------------------------------------------------------
# Build the parser and the check type functions needed
# --------------------------------------------------------------------
# Parse arguments needed to get the configuration file, if it exists.
# If the configuration file exists, default values will be taken from it
current_user = getpass.getuser()

init_parser = argparse.ArgumentParser()
init_parser.add_argument("--conf_file", help="Configuration file")
init_parser.add_argument("--EXPID", required=True,
                         help="Id of the experiment")
init_parser.add_argument("--GROUP", required=True,
                         help="Group of the experiment")
init_parser.add_argument("--user", default=os.environ.get("user", current_user),
                         help="User who does the simulation")
init_parser.add_argument("--RELDIR", default=os.environ.get("RELDIR", None), type=check_none_or_other,
                         help="Relance directory")
init_parser.add_argument("--WORKDIR", default=os.environ.get("WORKDIR", None), type=check_none_or_other,
                         help="Directory in which the treatment will be done")
init_args, remaining_args = init_parser.parse_known_args()

if init_args.RELDIR is None:
    if current_user == init_args.user:
        init_args.RELDIR = os.sep.join([os.path.expanduser("~"), "relances", init_args.GROUP, init_args.EXPID])
    else:
        init_args.RELDIR = os.sep.join([init_args.WORKDIR, init_args.GROUP, init_args.EXPID, "postpros"])
        if not os.path.isdir(init_args.RELDIR):
            os.makedirs(init_args.RELDIR)
if init_args.conf_file is None:
    init_args.conf_file = os.sep.join([init_args.RELDIR, init_args.EXPID + ".postpro"])
if os.path.isfile(init_args.conf_file):
    conf_dict, comments = read_conf_file(init_args.conf_file)
else:
    conf_dict = dict()
    comments = list()


# Parse all others arguments
current_server = os.uname()[1]
parser = CustomedArgumentParser(conf_dict=conf_dict)
parser.add_argument(dest="must_ncrcat", default=False, type=check_bool,
                    help="Should we assemble data from subdirs before any other task?")
parser.add_argument(dest="DONT_SEND", default=False, type=check_bool,
                    help="For the rare case one doesn't want to archive post-processed files")
parser.add_argument(dest="carry_on_ncrcat", default=False, type=check_bool,
                    help="Should a begun ncr-catting be carried on?")
parser.add_argument(dest="LSAVEORIGINALS", default=True, type=check_bool,
                    help="If working with data from local dir, default is to save a copy after assembling (if any) and before post-pro")
parser.add_argument(dest="max_trials", default=5, type=check_int, action=CheckIntAction,
                    help="Max trials number for archive server transfer")
parser.add_argument(dest="OUTPUTLOG", default="assemble_and_QC.out",
                    help="Output log file")
parser.add_argument(dest="ELAPSFRONT_AQC", default="08:00:00", type=reformat_time_limit,
                    help="Transfer job time limit")
if current_server.startswith("belenos") or current_server.startswith("taranis"):
    default_memfront = "2Gb"
else:
    default_memfront = "100Mb"
parser.add_argument(dest="MEMFRONT_AQC", default=default_memfront,
                    help="Transfer job memory limit")
parser.add_argument(dest="ELAPS_AQC", default=1440, type=reformat_time_limit,
                    help="Compute job time limit")
if current_server.startswith("belenos") or current_server.startswith("taranis"):
    default_mem = "240Gb"
else:
    default_mem = "60Gb"
parser.add_argument(dest="MEM_AQC", default=default_mem,
                    help="Compute job memory limit")
parser.add_argument(dest="QOS_AQC", default="normal",
                    help="Compute job Quality Of Service")
if current_server.startswith("belenos") or current_server.startswith("taranis"):
    default_queue = "normal256"
else:
    default_queue = "normal64"
parser.add_argument(dest="QUEUE_AQC", default=default_queue,
                    help="Compute job queue")
parser.add_argument(dest="TASKSPN_AQC", default=1, type=check_int, action=CheckIntAction,
                    help="Compute job tasks per node")
parser.add_argument(dest="NNP_AQC", default=40, type=check_int, action=CheckIntAction,
                    help="Compute job ...")
parser.add_argument(dest="NPROC_AQC", default=1, type=check_int, action=CheckIntAction,
                    help="Compute job process number")
parser.add_argument(dest="NN_AQC", default=1, type=check_int, action=CheckIntAction,
                    help="Compute job node number")
parser.add_argument(dest="ACCOUNT", default="",
                    help="Other account to be used (e.g. mgie)")
if current_server.startswith("beaufix") or current_server.startswith("prolix") or current_server.startswith("belenos") \
        or current_server.startswith("taranis"):
    default_maxproc = 40
else:
    default_maxproc = 1
parser.add_argument(dest="maxproc", default=default_maxproc, type=check_int,
                    action=CheckIntAction, help="Compute job max process")
parser.add_argument(dest="maxproc_ftput", default=default_maxproc, type=check_int,
                    action=CheckIntAction, help="Ftput max simultaneous processes")
parser.add_argument(dest="HDL", default="21.14100",
                    help="...")
parser.add_argument(dest="PROJECT", default="default",
                    help="Project name")
parser.add_argument(dest="testing", default=False, type=check_bool,
                    help="Use testing mode?")
parser.add_argument("-x", dest="verbose", default=False, type=check_bool,
                    help="Use verbose mode?")
parser.add_argument(dest="on_fly", default=False, type=check_bool,
                    help="Is post-processing done on the fly?")
parser.add_argument(dest="archive_user", default=current_user, type=check_none_or_other,
                    help="User on the archive server")
parser.add_argument(dest="archive_server", default="hendrix.meteo.fr",
                    help="Name of the archive server")
parser.add_argument(dest="RUNMAIL", type=check_none_or_other,
                    help="E-mail to which info on the run of Assemble and QC should be sent")
parser.add_argument(dest="IOXKEEPDIR", type=check_none_or_other,
                    help='Local dir containing simulation output (can be "" -> get data from IOXOUTARCH)')
parser.add_argument(dest="IOXOUTARCH", type=check_none_or_other,
                    help="Archive server input dir (if IOXKEEPDIR is empty) and default output dir")
parser.add_argument(dest="ALTOUTARCH", type=check_none_or_other,
                    help="Archive server output dir (optional, default is IOXOUTARCH)")
parser.add_argument(dest="DATADIR", type=check_none_or_other,
                    help="Directory in which the data will be placed on the current server")
parser.add_argument(dest="RAZ_DATADIR", default=False, type=check_bool,
                    help="When getting files from hendrix, default is to re-use already dowloaded data")
parser.add_argument(dest="CAN_ERASE_DATADIR", default=False, type=check_bool,
                    help="Can the data directory be deleted once assemble and QC is finished?")
parser.add_argument(dest="DONT_SAVE_LIST", type=check_none_or_other,
                    help="File containing the list of files not to save")
parser.add_argument(dest="DONT_SAVE_DIR", type=check_none_or_other,
                    help="Directory in which files not to save will be moved")
parser.add_argument(dest="begin_date", type=check_none_or_other,
                    help="Begin date of the data to post-process")
parser.add_argument(dest="end_date", type=check_none_or_other,
                    help="End date of the data to post-process")
parser.add_argument(dest="patterns", action="append", default=list(),
                    help="Directory in which the treatment will be done")
if current_server.startswith("beaufix") or current_server.startswith("prolix"):
    default_split_freq = "/scratch/CMIP6/V2/data/dr2xml/tl127/splitfreqs.dat"
elif current_server.startswith("belenos") or current_server.startswith("taranis"):
    default_split_freq = "/scratch/work/rigoudyg/CMIP6/data/dr2xml/tl127/splitfreqs.dat"
else:
    default_split_freq = "4000"
parser.add_argument(dest="split_freq", type=check_none_or_other, default=default_split_freq,
                    help="Either a file telling which split duration per (variable,table) or a MAXSIZE (Mbytes)")
parser.add_argument(dest="upostpro", type=check_none_or_other,
                    help="Script implementing datafiles post-processing")
parser.add_argument(dest="pre_upostpro", type=check_none_or_other,
                    help="Script implementing datafiles post-processing before ncrcatting")
parser.add_argument(dest="QC_is_blocking", default=True, type=check_bool,
                    help="Should the quality control check be blocking or not?"
                         "Change to 0 under your own responsibility")
parser.add_argument(dest="PrePARE", type=check_none_or_other,
                    help="PrePARE script to be used")
parser.add_argument(dest="prepare_excluded_files", type=check_none_or_other,
                    help="Files that should be excluded from prepare launch")
parser.add_argument(dest="lfix_stdnames", default=0, type=check_int,
                    action=CheckIntAction, help="...")
parser.add_argument(dest="NCTIME", type=check_none_or_other,
                    help="NCTIME quality control script to be used")
parser.add_argument(dest="nctime_excluded_files", type=check_none_or_other,
                    help="Files that should be excluded from nctime launch")
parser.add_argument(dest="nctime_max_proc", default=10, type=check_int,
                    action=CheckIntAction, help="Max proc number for NCTIME")
parser.add_argument(dest="PNQC", type=check_none_or_other,
                    help="PNQC script to be used")
args = parser.parse_args(remaining_args)


# --------------------------------------------------------------------
# Define additional variables and fix some values
# --------------------------------------------------------------------
if args.nctime_excluded_files is None:
    args.nctime_excluded_files = args.prepare_excluded_files
args.patterns = [elt for elt in args.patterns if elt is not None and len(elt) != 0]
if len(args.patterns) == 0:
    args.patterns.append(os.environ.get("PATTERNS", ".*.nc"))


# Temporary job and output files
random.seed(time.time())
tmp_file_name = random.randint(0, 999999)
job_template = os.sep.join([ECLIS, "toolbox", "assemble_and_QC_template.py"])
job = os.path.abspath("assemble_and_QC.{tmp}.job".format(tmp=tmp_file_name))
output = os.path.abspath("assemble_and_QC.{tmp}.out".format(tmp=tmp_file_name))


substitute_dict = dict()
for key in sorted(init_args.__dict__):
    value = init_args.__dict__[key]
    if isinstance(value, six.string_types) and len(value) == 0:
        substitute_dict[key] = None
    else:
        substitute_dict[key] = value
for key in sorted(args.__dict__):
    value = args.__dict__[key]
    if isinstance(value, six.string_types) and len(value) == 0:
        substitute_dict[key] = None
    else:
        substitute_dict[key] = value
substitute_dict["ECLIS"] = ECLIS
substitute_dict["LOG"] = output
substitute_dict["MTOOL_PYTHON_INTERPRETER"] = os.environ.get("MTOOL_PYTHON_INTERPRETER", None)
if substitute_dict["ACCOUNT"] is None:
    substitute_dict["ACCOUNT"] = '""'
    substitute_dict["USE_OTHER_ACCOUNT"] = '"no"'
else:
    substitute_dict["USE_OTHER_ACCOUNT"] = '"yes"'
if substitute_dict["MTOOL_PYTHON_INTERPRETER"] is None:
    raise ValueError("Could not found an interpreter")


def get_default_value(args_values, conf_values):
    for key in list(args_values):
        args_value = args_values[key]
        if key in conf_values:
            conf_value = conf_values[key]["value"]
            if len(conf_values[key]["comment"]) == 0:
                conf_values[key]["comment"].append("# {} = {}".format(key, conf_value))
            if args_value != conf_value:
                conf_values[key]["value"] = args_value
                conf_values[key]["comment"].append("# {} - Define {} = {}".format(datetime.now(), key, args_value))
        else:
            conf_values[key] = dict()
            conf_values[key]["value"] = args_value
            conf_values[key]["comment"] = ["# {} = {}".format(key, args_value), ]
    return args_values, conf_values


substitute_dict, conf_dict = get_default_value(substitute_dict, conf_dict)
write_conf_file(conf_dict, comments, init_args.conf_file)


substitute_dict = format_string(substitute_dict)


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
                          "--root={root}".format(root=os.environ["MTOOL_ROOT"]),
                          "--logfile={log}".format(log=args.OUTPUTLOG)])
print(mtool_command)
rep = subprocess.check_output(mtool_command, shell=True, stderr=subprocess.STDOUT)
print(rep)
os.remove(job)
