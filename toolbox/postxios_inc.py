#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
This script makes a copy (or moves) incremental files contained
in dir IOXDIR, to dir FTIOS, for a transfer to  be done by a later script.

Let us say that a file is 'complete' if the end date component of its name
is before NEXTDATE.
Files which are complete are moved whatever the value of FORCED
If FORCED=1 :
  - files which are not complete are copied
  - files which name include "fx_" are also copied

For files which are not complete, this script tells how
the filename should be changed at remote location to represent the
actual content (based on NEXTDATE)

The local->remote renaming scheme is written in IOXINX

Also :
 - some check on model-level data with time index of size zero and with 'ps'
 - the list of files which are complete is also written in file
     $FTIOS/complete_files, for use by further processing, as e.g.
     saving a copy of all complete files in a single, permanent, directory
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import re
import subprocess
import os
import shutil
import glob
import argparse
import six
import sys

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from toolbox.assemble_and_QC.date_utilities import convert_string_to_date
# TODO: get argument

def check_none_or_other(value):
    if value is None or value in ["", "none", "None"]:
        return None
    elif isinstance(value, six.string_types):
        return value.strip()
    else:
        return str(value).strip()


parser = argparse.ArgumentParser()
parser.add_argument("nextdate", type=check_none_or_other)
parser.add_argument("ioxdir", type=check_none_or_other)
parser.add_argument("ioxinx", type=check_none_or_other)
parser.add_argument("ftios", type=check_none_or_other)
parser.add_argument("forced", type=check_none_or_other)
parser.add_argument("at_end", type=check_none_or_other)
parser.add_argument("ldr", type=check_none_or_other)
parser.add_argument("rundir", type=check_none_or_other)
args = parser.parse_args()
nextdate = args.nextdate
if nextdate is None:
    raise ValueError("Need nextdate")
ioxdir = args.ioxdir
if ioxdir is None:
    raise ValueError("Need ioxdir")
ioxinx = args.ioxinx
if ioxinx is None:
    raise ValueError("Need ioxinx")
ftios = args.ftios
if ftios is None:
    ftios = "bidon"
forced = args.forced
if forced is None:
    forced = False
else:
    forced = bool(int(forced))
at_end = args.at_end
if at_end is None:
    at_end = False
else:
    at_end = bool(int(at_end))
ldr = args.ldr
if ldr is None:
    ldr = False
else:
    ldr = bool(int(ldr))
rundir = args.rundir
if rundir is None:
    raise ValueError("Need rundir")


def add_to_file(line, filename):
    with open(filename, "a") as fic:
        fic.write("\n" + line)


def sub_1_day(date):
    day = date[6:8]
    day = "{:02d}".format(int(day) - 1)
    return "%s%s" % (date[0:6], day)



def MONTH_LENGTH(year, month, leap=False):
    month_ann = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    month_bis = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    reste = year % 4
    reste100 = year % 100
    reste400 = year % 400
    biss = False
    if reste == 0 and (reste100 != 0 or (reste100 == 0 and reste400 == 0)):
        biss = True
    if not biss and not leap:
        nday = month_ann[month - 1]
    else:
        nday = month_bis[month - 1]
    return nday


def normalize_date(date, year=None, month=None, day=None):
    if year is None:
        year = date[0:4]
    year = int(year)
    if month is None:
        month = date[4:6]
    month = int(month)
    if day is None:
        day = date[6:8]
    day = int(day)
    if day == 0:
        month -= 1
    if month == 0:
        month = 12
        year -= 1
    if day == 0:
        day = MONTH_LENGTH(year, month)
    return "{:04d}{:02d}{:02d}".format(year, month, day)


def file_ok(filename):
    """
    Identify if a file has variable "ps" but is not named (in CMIP6
    conventions) with ps AND has a zero-sized time axis.
    """
    if filename == "dummy.nc":
        return True
    else:
        variable = filename.split("_")[0]
        if variable == "ps":
            return True
        else:
            ncdump_file = subprocess.check_output("ncdump -h {}".format(filename), shell=True)
            time_length_regexp = re.compile("\s*time\s*=\s*(?P<val>\d*).*")
            time_length = [c for c in ncdump_file if time_length_regexp.match(c) is not None][0]
            time_length = time_length_regexp.match(time_length).groupdict()["val"]
            if time_length not in [0, "0"]:
                return True
            elif "float ps" in " ".join(ncdump_file):
                print("file %s is not OK" % filename)
                return False
            else:
                return True


def init_file_OK():
    """
    ncdump needs machine-dependant libraries
    """
    exec(open("/usr/share/Modules/init/python.py").read())
    module("purge")
    current_server = os.uname()[1]
    if "beaufix" in current_server or "prolix" in current_server:
        module("load", "intel/16.1.150")
        module("load", "intelmpi/5.1.2.150")
        if "login" in current_server:
            module("load", "netcdf-c/4.4.0_par_giec")
            module("load", "hdf5/1.8.16_par_thrsaf")
            module("load", "szip/2.1")
            module("load", "zlib/1.2.8")
        else:
            module("load", "netcdf-c/4.4.0_transf")
            module("load", "hdf5/1.8.16_transf")
            module("load", "szip/2.1_transf")
            module("load", "zlib/1.2.8_transf")
    elif "belenos" in current_server or "taranis" in current_server:
        module("load", "intel/2018.5.274")
        module("load", "intelmpi/2018.5.274")
        module("load", "python/3.7.6")
        module("load", "netcdf-c/4.7.1")
        module("load", "phdf5/1.10.5")
        module("load", "szip/2.1.1")
        module("load", "zlib/1.2.11")


regexpall = re.compile("(.*)_(?P<begin>[0-9]{4,14})([-_])(?P<end>[0-9]{4,14})(.*)")
regexpday = re.compile("(.*)_([0-9]{4,14})([-_])([0-9]{6})([0-9]{2})(<endday>.*)")

if os.path.isdir(ftios):
    shutil.rmtree(ftios)
os.makedirs(ftios)

os.chdir(ioxdir)
files = glob.glob("*")
files_to_copy = list()
complete_files = os.sep.join([ftios, "complete_files"])
open(complete_files, "w").close()

init_file_OK()

for xios_filename in files:
    #
    # In DR mode, delete ill-formed files and carry on
    #
    # These are files for variables on model levels with ps
    # but no actual 3D data; due to weakness in dr2xml settings
    #
    if ldr and not file_ok(xios_filename):
        os.remove(xios_filename)
    else:
        #
        # extract begin and end date from filename
        #
        xios_filename_match = regexpall.match(xios_filename)
        if xios_filename_match is not None:
            begin = xios_filename_match.groupdict()["begin"]
            end = xios_filename_match.groupdict()["end"]
            if len(begin) != len(end):
                print("Issue interpreting dates for %s by %s" % (xios_filename, __file__))
            else:
                # Compute a normalized file end date (YYYYMMDD) regardless of date format in filename
                xios_end = end
                next = nextdate
                n = len(end)
                file_endday = 0
                if n == 4:
                    xios_end += "1231"
                elif n == 6:
                    xios_end += "31"
                elif n == 10:
                    raise ValueError("Unknown case")
                elif n == 12:
                    next += "0000"
                    file_endday = int(regexpday.match(xios_filename).groupdict()["endday"])
                elif n == 14:
                    next += "000000"
                    file_endday = int(regexpday.match(xios_filename).groupdict()["endday"])
                if convert_string_to_date(xios_end) < convert_string_to_date(next) or \
                        (convert_string_to_date(xios_end) == convert_string_to_date(next) and at_end):
                    # For handling rerun case, change 2nd comparison : NO, that doesn't work for normal cases
                    # For files which are definitely completed
                    content_based_name = xios_filename
                    shutil.move(xios_filename, ftios)
                    # Store alias scheme in index
                    add_to_file(" ".join([xios_filename, xios_filename]), ioxinx)
                    # Record the name of the complete file
                    add_to_file(xios_filename, complete_files)
                else:
                    # For files which are not complete, or which Xios may ~unduly
                    # re-generate (as empty) if it doesn't find it in dir
                    if forced or xios_end == next:
                        # If it's time to backup (or if experiment is finished)
                        # or (file is 'just' finished and its period includes 1st day 00h of nextdate)
                        # set relevant end date in the backup/remote filename and copy
                        if n <= 8:
                            # Must use previous day
                            datefc = normalize_date(sub_1_day(nextdate))
                            datefc = datefc[0:n]
                            nd = n
                        else:
                            if file_endday > 1:
                                datefc = normalize_date(sub_1_day(nextdate))
                            else:
                                # Must use current day, at 0h
                                datefc = nextdate
                            nd = 8
                        content_based_name = re.sub(r"(.*)_([0-9]{4,14})([-_])([0-9]{$n})(.*)",
                                                    r"\1_\2\3{}\5".format(datefc), xios_filename)
                        content_begin = re.sub(r"(.*)_([0-9]{4,14})([-_])([0-9]{4,14})\.nc", r"\2", content_based_name)
                        if convert_string_to_date(content_begin[0:nd]) > convert_string_to_date(datefc[0:nd]):
                            print("File %s has not yet to be copied or moved" % xios_filename)
                        else:
                            files_to_copy.append((xios_filename, os.sep.join([ftios, content_based_name])))
                            # Store alias scheme in index
                            add_to_file(" ".join([content_based_name, xios_filename]), ioxinx)

fixed_fields = list()
for pattern in ["*_Ofx_*nc", "*_fx_*nc", "*_Efx_*nc", "*_AERfx_*nc", "*_IfxAnt_*nc", "*_IfxGre_*nc"]:
    fixed_fields.extend(glob.glob(pattern))

if forced or at_end:
    for f in fixed_fields:
        files_to_copy.append((f, ftios))
        # Store alias scheme in index
        add_to_file(" ".join([f, f]), ioxinx)

for (f_source, f_target) in files_to_copy:
    if os.path.isfile(f_target):
        os.remove(f_target)
    shutil.copy(f_source, f_target)