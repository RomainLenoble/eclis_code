#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script to launch assemble and QC.
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import os
import random
import time
import string
import subprocess
import sys
from io import open
import six
import getpass
import copy


# --------------------------------------------------------------------
# Define first variables and set environment variables
# --------------------------------------------------------------------
# Directory in which the Assemble and QC are placed
here = os.path.dirname(os.path.abspath(__file__))
# Directory in which ECliS scripts are placed
ECLIS = os.sep.join([here, ".."])
ECLIS = os.path.abspath(ECLIS)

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
from toolbox.assemble_and_QC.tools import find_default_conf_values, write_conf_file, exec_file, get_default_value, \
    find_conf_file, read_expid_conf_file, find_experiment_from_relanrc
from toolbox.assemble_and_QC.parser_utilities import reformat_time_limit, check_bool, check_int, check_none_or_other, \
    CheckIntAction, CustomedDictArgumentParser, format_string, plugins_management, format_list

set_eclis_environment()


# --------------------------------------------------------------------
# Build the parser and the check type functions needed
# --------------------------------------------------------------------
# Parse arguments needed to get the configuration file, if it exists.
# If the configuration file exists, default values will be taken from it
current_user = getpass.getuser()

print_help = False

parser = CustomedDictArgumentParser(allow_print_help=False)
parser.add_argument("--EXPID", required=True,
                    help="Id of the experiment")
parser.add_argument("--GROUP",
                    help="Group of the experiment (if not specified, use .relanrc)")
parser.add_argument("--conf_file",
                    help="Configuration file")
parser.add_argument("--user", default=os.environ.get("user", current_user),
                    help="User who does the simulation")
parser.add_argument("--RELDIR", default=os.environ.get("RELDIR", None), type=check_none_or_other,
                    help="Relance directory")
parser.add_argument("--WORKDIR", default=os.environ.get("WORKDIR", None), type=check_none_or_other,
                    help="Working directory to build useful directories")
parser.add_argument("--PLUGINS_POSTPRO", action="append",
                    help="Plugins associated with post-processing")
parser.add_argument("-x", dest="verbose", default=False, action="store_true",
                    help="Use verbose mode?")
parser.add_argument("--source_conf_file",
                    help="Configuration file from source experiment")
parser.add_argument("--SOURCE_RELDIR", default=os.environ.get("SOURCE_RELDIR", None), type=check_none_or_other,
                    help="Source relance directory")
parser.add_argument("--keys_from_source_conf_file", action="append",
                    default=os.environ.get("keys_from_source_conf_file", list()),
                    help="Keys that should be taken from source conf file")
init_args, remaining_args = parser.parse_known_args()

if init_args:
    if init_args.SOURCE_RELDIR is None:
        if init_args.GROUP is None:
            init_args.SOURCE_RELDIR = find_experiment_from_relanrc(expid=init_args.EXPID, user=init_args.user)
            init_args.GROUP = read_expid_conf_file(os.sep.join([init_args.SOURCE_RELDIR, init_args.EXPID + ".conf"]),
                                                   "GROUP")
        else:
            init_args.SOURCE_RELDIR = os.sep.join([os.path.expanduser("~{}".format(init_args.user)), "relances",
                                                   init_args.GROUP, init_args.EXPID])
    if init_args.source_conf_file is None:
        init_args.source_conf_file, tmp = find_conf_file(os.sep.join([init_args.SOURCE_RELDIR,
                                                                      init_args.EXPID + ".postpro"]))

    if init_args.RELDIR is None:
        if current_user == init_args.user:
            init_args.RELDIR = init_args.SOURCE_RELDIR
        else:
            init_args.RELDIR = os.sep.join([init_args.WORKDIR, "eclis", init_args.GROUP, init_args.EXPID, "postpros"])

    if init_args.conf_file is None:
        init_args.conf_file, next_conf_file = find_conf_file(os.sep.join([init_args.RELDIR,
                                                                          init_args.EXPID + ".postpro"]))
    else:
        init_args.conf_file, next_conf_file = find_conf_file(init_args.conf_file)

    if init_args.keys_from_source_conf_file is None:
        init_args.keys_from_source_conf_file = list()
    for elt in init_args.keys_from_source_conf_file:
        tmp_elt = [c for c in elt.split(" ") if len(c) > 0]
        if len(tmp_elt) == 0:
            init_args.keys_from_source_conf_file.pop(elt)
        elif len(tmp_elt) > 1:
            init_args.keys_from_source_conf_file.pop(elt)
            init_args.keys_from_source_conf_file.extend(tmp_elt)
    init_args.keys_from_source_conf_file.extend(["PLUGINS_POSTPRO", "begin_date", "end_date", "PROJECT", "GEOM", "HDL",
                                                 "split_freq", "upostpro", "pre_upostpro", "GROUP", "raw_input",
                                                 "raw_input_dir", "raw_list_dir", "raw_list_archdir"])

    conf_dict, comments = find_default_conf_values(init_args.conf_file, init_args.source_conf_file,
                                                   init_args.keys_from_source_conf_file)

    if not os.path.isdir(init_args.RELDIR):
        os.makedirs(init_args.RELDIR)

    if init_args.PLUGINS_POSTPRO is None:
        init_args.PLUGINS_POSTPRO = list()
    elif isinstance(init_args.PLUGINS_POSTPRO, six.string_types):
        init_args.PLUGINS_POSTPRO = [elt for elt in init_args.PLUGINS_POSTPRO.split(" ") if len(elt) > 0]
    plugins_postpro = os.environ.get("PLUGINS_POSTPRO", None)
    if plugins_postpro is not None:
        init_args.PLUGINS_POSTPRO.extend([c.strip() for c in plugins_postpro.split(" ")
                                          if c is not None and len(c.strip()) > 0])
    if "PLUGINS_POSTPRO" in conf_dict:
        plugins_postpro = conf_dict["PLUGINS_POSTPRO"]
        if not isinstance(plugins_postpro, list):
            plugins_postpro = [plugins_postpro, ]
        for plugin in plugins_postpro:
            if plugin is not None and plugin not in init_args.PLUGINS_POSTPRO:
                init_args.PLUGINS_POSTPRO.append(plugin)

    plugins_dir = os.sep.join([init_args.RELDIR, "plugins"])
    init_args.PLUGINS_POSTPRO = plugins_management(plugins_dir=plugins_dir, plugins_list=init_args.PLUGINS_POSTPRO)

    PLUGIN_POSTPRO_PRE_INSTALL = os.sep.join([plugins_dir, "POSTPRO_PRE_INSTALL"])
    if os.path.isfile(PLUGIN_POSTPRO_PRE_INSTALL):
        exec_file(PLUGIN_POSTPRO_PRE_INSTALL, globals(), locals())
    parser.conf_dict = conf_dict

# Parse all others arguments
random.seed(time.time())
tmp_file_name = random.randint(0, 999999)
current_server = os.uname()[1]
parser.allow_print_help = True

# Add parameters for input data settings
data_parser = parser.add_argument_group(title="Input data settings")
data_parser.add_argument(dest="from_archive", action="store_true", default=False,
                         help="Should data be get from archive server")
data_parser.add_argument(dest="input_dir", type=check_none_or_other,
                         help="Directory where input data can be found")
data_parser.add_argument(dest="patterns", action="append", default=list(), skip_conf_value=True,
                         help="Patterns of the files to be post-processed (python-like regexp)")
data_parser.add_argument(dest="begin_date", type=check_none_or_other,
                         help="Begin date of the data to post-process (format YYYY[MM[DD[HH[MM[SS]]]]])")
data_parser.add_argument(dest="end_date", type=check_none_or_other,
                         help="End date of the data to post-process (format YYYY[MM[DD[HH[MM[SS]]]]])")
data_parser.add_argument(dest="raw_input", type=check_bool, default=False,
                         help="Are raw inputs saved?")
data_parser.add_argument(dest="raw_input_dir", type=check_none_or_other,
                         help="Directory in which raw inputs are saved on archive")
data_parser.add_argument(dest="raw_list_dir", type=check_none_or_other,
                         help="Directory in which listings of raw outputs are saved on local server")
data_parser.add_argument(dest="raw_list_archdir", type=check_none_or_other,
                         help="Directory in which listings of raw outputs are saved on archive server")

# Add parameters for experiment settings
experiment_parser = parser.add_argument_group(title="Experiment settings")
experiment_parser.add_argument(dest="PROJECT", default="default", type=check_none_or_other,
                               help="Project name")
experiment_parser.add_argument(dest="GEOM", type=check_none_or_other,
                               help="Geometry of the files")
experiment_parser.add_argument(dest="HDL", default="21.14100", type=check_none_or_other, hide=True,
                               help="HDL value associated with the project")
experiment_parser.add_argument(dest="RUNMAIL", type=check_none_or_other,
                               help="E-mail to which info on the run of Assemble and QC should be sent")

# Add parameters for ncrcatting settings
ncrcatting_parser = parser.add_argument_group(title="Ncrcatting settings")
ncrcatting_parser.add_argument(dest="must_ncrcat", default=True, type=check_bool,
                               help="Should data be assembled from subdirs before any other task?")
ncrcatting_parser.add_argument(dest="carry_on_ncrcat", default=False, type=check_bool,
                               help="Should a begun ncr-catting be carried on?")
ncrcatting_parser.add_argument(dest="split_freq", type=check_none_or_other, default="4000",
                               help="Either a file telling which split duration per (variable,table) "
                                    "or a MAXSIZE (Mbytes)")
ncrcatting_parser.add_argument(dest="concatenation_max_files_at_once", default=200, type=check_int, hide=True,
                               help="Define the maximum number of files that can be concatenate at once"
                                    " (if more than this, concatenation will be performed in several times.")
ncrcatting_parser.add_argument(dest="LEAP", default=True, type=check_bool,
                               help="Is the simulation taking account leap years?")

# Add parameters for post-processing settings
postpro_parser = parser.add_argument_group(title="Post-processing settings")
postpro_parser.add_argument(dest="upostpro", type=check_none_or_other,
                            help="Script implementing datafiles post-processing")
postpro_parser.add_argument(dest="pre_upostpro", type=check_none_or_other,
                            help="Script implementing datafiles post-processing before ncrcatting")

# Add parameters for quality check
QC_parser = parser.add_argument_group(title="Quality control settings")
QC_parser.add_argument(dest="QC_is_blocking", default=True, type=check_bool,
                       help="Should the quality control check be blocking or not? "
                            "Change to 0 under your own responsibility")

# Add parameters for archive settings
archive_parser = parser.add_argument_group(title="Archive settings")
archive_parser.add_argument(dest="output_dir", type=check_none_or_other,
                            help="Directory where post-processed data will be put on archive server")
archive_parser.add_argument(dest="listings_output_dir", type=check_none_or_other, hide=True,
                            help="Directory where listings will be put on archive server")
archive_parser.add_argument(dest="ftserv_user", default=current_user, type=check_none_or_other,
                            help="User for ftserv")
archive_parser.add_argument(dest="archive_server", default="hendrix.meteo.fr",
                            help="Name of the archive server")
archive_parser.add_argument(dest="archive_server_protocol", default="ftserv",
                            choices=["ftserv", "scp", "rsync", "copy", "move"],
                            help="Protocol to be used to access to archive server", hide=True)
archive_parser.add_argument(dest="DONT_SEND", default=False, type=check_bool, hide=True,
                            help="For the rare case one doesn't want to archive post-processed files")
archive_parser.add_argument(dest="LSAVEORIGINALS", default=True, type=check_bool, hide=True,
                            help="If working with data from local dir, default is to save a copy after assembling "
                                 "(if any) and before post-pro")
archive_parser.add_argument(dest="originals_output_dir", type=check_none_or_other, hide=True,
                            help="Directory where original data will be put on archive server")
archive_parser.add_argument(dest="max_trials", default=5, type=check_int, action=CheckIntAction, hide=True,
                            help="Max trials number for archive server transfer")
archive_parser.add_argument(dest="DONT_SAVE_LIST", type=check_none_or_other, hide=True,
                            help="File containing the list of files not to save")
archive_parser.add_argument(dest="DONT_SAVE_DIR", type=check_none_or_other, hide=True,
                            help="Directory in which files not to save will be moved")
archive_parser.add_argument(dest="compressed", type=check_bool, hide=True, default=False,
                            help="Should outputs be compressed before being sent to archive?")

# Add parameters for job settings
job_parser = parser.add_argument_group("Job settings")
job_parser.add_argument(dest="ELAPSFRONT_AQC", default="08:00:00", type=reformat_time_limit,
                        help="Transfer job time limit")
if current_server.startswith("belenos") or current_server.startswith("taranis"):
    default_memfront = "2Gb"
else:
    default_memfront = "100Mb"
job_parser.add_argument(dest="MEMFRONT_AQC", default=default_memfront,
                        help="Transfer job memory limit")
job_parser.add_argument(dest="ELAPS_AQC", default=720, type=reformat_time_limit,
                        help="Compute job time limit")
if current_server.startswith("belenos") or current_server.startswith("taranis"):
    default_mem = "152Gb"
else:
    default_mem = "60Gb"
job_parser.add_argument(dest="MEM_AQC", default=default_mem,
                        help="Compute job memory limit")
job_parser.add_argument(dest="QOS_AQC", default="normal", hide=True,
                        help="Compute job Quality Of Service")
if current_server.startswith("belenos") or current_server.startswith("taranis"):
    default_queue = "shared"
else:
    default_queue = "normal64"
job_parser.add_argument(dest="QUEUE_AQC", default=default_queue, hide=True,
                        help="Compute job queue")
job_parser.add_argument(dest="TASKSPN_AQC", default=1, type=check_int, action=CheckIntAction, hide=True,
                        help="Compute job tasks per node")
job_parser.add_argument(dest="NNP_AQC", default=40, type=check_int, action=CheckIntAction, hide=True,
                        help="Compute job ...")
job_parser.add_argument(dest="NPROC_AQC", default=1, type=check_int, action=CheckIntAction, hide=True,
                        help="Compute job process number")
job_parser.add_argument(dest="NN_AQC", default=1, type=check_int, action=CheckIntAction, hide=True,
                        help="Compute job node number")
job_parser.add_argument(dest="ACCOUNT", default="", hide=True,
                        help="Other account to be used (e.g. mgie)")
if current_server.startswith("beaufix") or current_server.startswith("prolix") or current_server.startswith("belenos") \
        or current_server.startswith("taranis"):
    default_maxproc = 40
else:
    default_maxproc = 1
job_parser.add_argument(dest="maxproc", default=default_maxproc, type=check_int, hide=True,
                        action=CheckIntAction, help="Compute job max process")
job_parser.add_argument(dest="maxproc_ftput", default=default_maxproc, type=check_int, hide=True,
                        action=CheckIntAction, help="Ftput max simultaneous processes")

# Add parameters for run settings
run_parser = parser.add_argument_group("Run settings")
run_parser.add_argument(dest="on_fly", default=False, type=check_bool, hide=True,
                        help="Is post-processing done on the fly?")
run_parser.add_argument(dest="listings_dir", type=check_none_or_other, hide=True,
                        help="Directory where listings will be put on server")
run_parser.add_argument(dest="DATADIR", type=check_none_or_other,
                        help="Directory in which the data will be placed on the current server")
run_parser.add_argument(dest="RAZ_DATADIR", default=False, type=check_bool,
                        help="When getting files from archive, default is to re-use already dowloaded data")
run_parser.add_argument(dest="CAN_ERASE_DATADIR", default=False, type=check_bool,
                        help="Can the data directory be deleted once assemble and QC is finished?")
run_parser.add_argument(dest="testing", default=False, type=check_bool, hide=True,
                        help="Use testing mode?")
run_parser.add_argument(dest="OUTPUTLOG", hide=True,
                        help="Output log file")


if init_args:
    PLUGIN_POSTPRO_INSTALL = os.sep.join([plugins_dir, "POSTPRO_INSTALL"])
    if os.path.isfile(PLUGIN_POSTPRO_INSTALL):
        exec_file(PLUGIN_POSTPRO_INSTALL, globals(), locals())
conf_dict = copy.deepcopy(parser.conf_dict)
args = parser.parse_args()

if init_args:
    args.RELDIR = init_args.RELDIR
    args.SOURCE_RELDIR = init_args.SOURCE_RELDIR
    args.conf_file = init_args.conf_file
    args.source_conf_file = init_args.source_conf_file
    args.PLUGINS_POSTPRO = init_args.PLUGINS_POSTPRO
else:
    exit(1)


# --------------------------------------------------------------------
# Define additional variables and fix some values
# --------------------------------------------------------------------
for key in sorted(args.__dict__):
    value = args.__dict__[key]
    if isinstance(value, six.string_types) and len(value) == 0:
        args.__dict__[key] = None

patterns = list()
if args.patterns is None:
    args.patterns = list()
else:
    args.patterns = [elt for elt in args.patterns if elt is not None and len(elt) != 0]
if len(args.patterns) == 0:
    if "PATTERNS" in os.environ:
        args.patterns.append(os.environ["PATTERNS"])
    elif "patterns" in conf_dict and conf_dict["patterns"] is not None:
        args.patterns.extend(conf_dict["patterns"])
    else:
        args.patterns.append(".*.nc")
args.patterns = format_list(args.patterns)
args.patterns = list(set(args.patterns))
if not isinstance(args.split_freq, six.string_types):
    args.split_freq = str(args.split_freq)
if not isinstance(args.HDL, six.string_types):
    args.HDL = str(args.HDL)
if args.ftserv_user is None:
    args.ftserv_user = args.user
if isinstance(args.RUNMAIL, six.string_types) and len(args.RUNMAIL) == 0:
    args.RUNMAIL = None
if isinstance(args.begin_date, six.string_types) and args.begin_date.strip() in ["", "None"]:
    args.begin_date = None
elif args.begin_date is not None and not isinstance(args.begin_date, six.string_types):
    args.begin_date = str(args.begin_date)
if isinstance(args.end_date, six.string_types) and args.end_date.strip() in ["", "None"]:
    args.end_date = None
elif args.end_date is not None and not isinstance(args.end_date, six.string_types):
    args.end_date = str(args.end_date)
if args.DONT_SAVE_LIST in ["None", ""]:
    args.DONT_SAVE_LIST = None
if args.DONT_SAVE_DIR in ["None", ""]:
    args.DONT_SAVE_DIR = None
if args.output_dir is None:
    if args.from_archive:
        args.output_dir = os.sep.join([args.GROUP, args.EXPID, "iox",
                                       "output_postprocessed"])
    else:
        args.output_dir = read_expid_conf_file(os.sep.join([args.SOURCE_RELDIR, args.EXPID + ".conf"]), "IOSOUTARCH")
if args.listings_output_dir is None:
    args.listings_output_dir = os.sep.join([args.output_dir, ".."])
if args.listings_dir is None:
    args.listings_dir = os.sep.join([args.RELDIR, "listings"])
if not os.path.exists(args.listings_dir):
    os.makedirs(args.listings_dir)
if args.originals_output_dir is None:
    args.originals_output_dir = os.sep.join([args.output_dir, "..", "output_originals"])
if args.input_dir is None:
    if args.from_archive:
        args.input_dir = read_expid_conf_file(os.sep.join([args.SOURCE_RELDIR, args.EXPID + ".conf"]), "IOSOUTARCH")
    else:
        args.input_dir = read_expid_conf_file(os.sep.join([args.SOURCE_RELDIR, args.EXPID + ".conf"]), "IOSDIR")
if args.DATADIR is None:
    if args.from_archive:
        args.DATADIR = os.sep.join([args.RELDIR, "postpro{}".format(args.output_dir.replace(os.sep, "%"))])
    elif args.user != current_user:
        args.DATADIR = os.sep.join([args.RELDIR, "assembled"])
    elif args.must_ncrcat:
        args.DATADIR = os.sep.join([args.input_dir, "assembled"])
    else:
        args.DATADIR = args.input_dir
if args.raw_input:
    if args.raw_input_dir is None:
        args.raw_input_dir = read_expid_conf_file(os.sep.join([os.sep.SOURCE_RELDIR, args.EXPID + ".conf"]), "IOSRAWOUTARCH")
    if args.user != current_user and not args.raw_input_dir.startswith(os.sep):
            args.raw_input_dir = os.sep.join(["", "home", args.user, args.raw_input_dir])
    if args.raw_list_dir is None:
        args.raw_list_dir = read_expid_conf_file(os.sep.join([args.SOURCE_RELDIR, args.EXPID + ".conf"]), "IOSRAWLISTDIR")
        if args.user != current_user:
            args.raw_list_dir = (args.raw_list_dir, os.sep.join([args.RELDIR, "raw_list_dir"]))
    if args.raw_list_archdir is None:
        args.raw_list_archdir = read_expid_conf_file(os.sep.join([args.SOURCE_RELDIR, args.EXPID + ".conf"]), "IOSRAWLISTARCHDIR")


PLUGIN_POSTPRO_POST_INSTALL = os.sep.join([plugins_dir, "POSTPRO_POST_INSTALL"])
if os.path.isfile(PLUGIN_POSTPRO_POST_INSTALL):
    exec_file(PLUGIN_POSTPRO_POST_INSTALL, globals(), locals())


# Temporary job and output files
job_template = os.sep.join([ECLIS, "toolbox", "assemble_and_QC_template.py"])
tmpdir = os.environ.get("TMPDIR", os.sep.join([os.environ["HOME"], "tmp"]))
tmpdir = os.path.abspath(tmpdir)
if not os.path.exists(tmpdir):
    os.makedirs(tmpdir)
job = os.sep.join([tmpdir, "assemble_and_QC.{tmp}.job".format(tmp=tmp_file_name)])
if args.OUTPUTLOG is None:
    args.OUTPUTLOG = os.sep.join([args.listings_dir, "assemble_and_QC.{tmp}.out".format(tmp=tmp_file_name)])
elif not args.OUTPUTLOG.startswith(os.sep):
    args.OUTPUTLOG = os.sep.join([args.listings_dir, args.OUTPUTLOG])
if not os.path.exists(os.path.dirname(args.OUTPUTLOG)):
    os.makedirs(os.path.dirname(args.OUTPUTLOG))


substitute_dict = copy.deepcopy(args.__dict__)
substitute_dict["ECLIS"] = ECLIS

substitute_dict, conf_dict = get_default_value(substitute_dict, conf_dict)
write_conf_file(conf_dict, comments, next_conf_file)

substitute_dict["CONF"] = next_conf_file

substitute_dict = format_string(substitute_dict)

substitute_dict["LOG"] = args.OUTPUTLOG
substitute_dict["ECLIS"] = ECLIS

if substitute_dict["ACCOUNT"] is None:
    substitute_dict["ACCOUNT"] = ""
    substitute_dict["USE_OTHER_ACCOUNT"] = "no"
else:
    substitute_dict["USE_OTHER_ACCOUNT"] = "yes"

substitute_dict["MTOOL_PYTHON_INTERPRETER"] = os.environ.get("MTOOL_PYTHON_INTERPRETER", None)
if substitute_dict["MTOOL_PYTHON_INTERPRETER"] is None:
    raise ValueError("Could not find an interpreter")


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

PLUGIN_POSTPRO_INIT = os.sep.join([plugins_dir, "POSTPRO_INIT"])
if os.path.isfile(PLUGIN_POSTPRO_INIT):
    with open(PLUGIN_POSTPRO_INIT, "r") as fic:
        content_plugin = fic.read()
else:
    content_plugin = ""
content = content.replace("__PLUGIN_POSTPRO_INIT__", content_plugin)

content = string.Template(content)
content = content.substitute(**substitute_dict)
if os.path.exists(job):
    os.remove(job)
with open(job, "w") as job_fic:
    job_fic.write(content)


# --------------------------------------------------------------------
# Launch the job with mtool
# --------------------------------------------------------------------
if "MTOOL_INCPATH" in os.environ:
    os.environ["MTOOL_INCPATH"] = os.path.sep.join([os.environ["MTOOL_INCPATH"], plugins_dir])
mtool_command = os.sep.join([os.environ["MTOOL_ROOT"], "bin", "mtool_filter.pl"])
mtool_command = " ".join(["time", mtool_command])
mtool_command = " ".join([mtool_command, job, os.environ["CM_SUBMIT_METHOD"],
                          "--root={root}".format(root=os.environ["MTOOL_ROOT"])])
print(mtool_command)
subprocess.check_call(mtool_command, shell=True)
os.remove(job)
