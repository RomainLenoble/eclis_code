#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Functions to ncrcat the different files.
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import os
import glob
import re
import shutil
import subprocess
import uuid
import six

from toolbox.assemble_and_QC.utilities import glob_re_regexp
from toolbox.assemble_and_QC.date_utilities import Date, find_max_duration, is_interval_between_dates_ok, \
    check_time_continuity
from toolbox.assemble_and_QC.mail_sender import send_mail
from toolbox.assemble_and_QC.multiprocessing_interface import launch_several_processes
from toolbox.assemble_and_QC.logger import get_logger, change_log_level, change_log_file


# Regexp used to find files
regexp = re.compile(r"(?P<start>(.*)_)(?P<date_begin>[0-9]{4,14})([-_])(?P<date_end>[0-9]{4,14})(?P<end>(.*).nc)")

# Durations that are allowed for files
durations_allowed = [["year", 1000], ["year", 500], ["year", 300], ["year", 200], ["year", 100], ["year", 50],
                     ["year", 25], ["year", 10], ["year", 5], ["year", 2], ["year", 1],
                     ["month", 6], ["month", 2], ["month", 1],
                     ["day", 1],
                     ["hour", 12], ["hour", 6], ["hour", 3]]


def ncrcat(input_dirs, output_dir, log, sji=None, split_freqs=None,
           patterns=".*.nc", hdl="21.14100", testing=False, maxproc=None, verbose=False, no_delete=False, mail=None,
           expid="Unknown", concatenation_max_files_at_once=200, leap=True):
    logger = get_logger()
    if verbose:
        change_log_level("debug")

    # Correct max_proc if needed
    if maxproc is None:
        if sji is None:
            maxproc = 1
        else:
            maxproc = 40
    logger.debug("Correct maxprocs if needed: %d" % maxproc)

    # Correct split_freqs if needed
    if split_freqs is None:
        split_freqs = "/scratch/CMIP6/V2/data/dr2xml/tl127/splitfreqs.dat"

    # Change current directory
    os.chdir(output_dir)
    logger.debug("Change current directory to %s" % output_dir)

    # Create the log directory
    log_directory = os.sep.join([output_dir, "log"])
    if not os.path.isdir(log_directory):
        os.makedirs(log_directory)
        logger.debug("Create the log directory %s" % log_directory)

    # Actually ncrcating
    # In each variable_table_grid subdir (except those with with 'fx_'), ncrcat all files
    # using a constraint on max size or duration. This is done in parallel thanks to xargs
    logger.info("Ncrcat-ing these dirs %s" % input_dirs)
    if len(input_dirs) > 0:
        for pattern in patterns:
            launch_several_processes(func=do_ncrcat_dir, list_values=input_dirs, max_procs=maxproc,
                                     fixed_options=dict(output_dir=output_dir, max_size=split_freqs,
                                                        no_delete=no_delete, testing=testing, hdl=hdl,
                                                        verbose=verbose, pattern=pattern, log=log, leap=leap,
                                                        concatenation_max_files_at_once=concatenation_max_files_at_once)
                                     )
            input_dirs = [d for d in input_dirs if os.path.isdir(d)]
        if len(input_dirs) > 0:
            send_mail(dest=mail, subject="Experiment %s - final ncrcat has issue!" % expid,
                      text="See %s and content of %s" % (log, os.sep.join([output_dir, "log"])))
            logger.error("Issue with some var-table pairs: %s" % input_dirs)
            raise Exception("Issue with some var-table pairs: %s" % input_dirs)

    transpose_last_date_file = os.path.sep.join([output_dir, "transpose_last_date"])
    if os.path.isfile(transpose_last_date_file):
        os.remove(transpose_last_date_file)
    if len(glob.glob(os.sep.join([output_dir, "*.nc"]))) == 0:
        logger.error("Issue: no output in %s" % output_dir)
        raise Exception("Issue: no output in %s" % output_dir)
    logger.info("----------------------------------------------------------------------------------")
    logger.info("ncrcat-ing experiment outputs was successful. Output files are at %s" % output_dir)
    logger.info("----------------------------------------------------------------------------------")


def check_files_list(list_sizes, list_begins, list_ends, fixed_size, max_size, interval_type, interval_duration, log=None, verbose=False):
    """
    Check if a list of files would not be too big is concatenate and if it represents time-continuity
    :param list of int list_sizes: list of the size of the files
    :param list of Date list_begins: list of the begin date of the files
    :param list of Date list_ends: list of the end date of the files
    :param int fixed_size: fixed size of a file
    :param int max_size: allowed max size for the concatenate file
    :param six.string_types log: log file name
    :param bool verbose: verbose level
    :return bool,int: boolean indicating if the list is correct (size and time-continuity) and the expected size of the
                      concatenate file
    """
    logger = get_logger()
    if verbose:
        change_log_level("debug")
    # Check total size
    (test, total_size) = check_files_size(sizes=list_sizes, fixedsize=fixed_size, max_size=max_size)
    logger.debug("Can complete sequence be concatenate together? %s" % test)
    if test:
        logger.debug("Yes... The total size will be %d" % total_size)
    else:
        logger.debug("No... The file would be too big: %d > %d" % (total_size, max_size))
    # Check time continuity
    if test:
        test = check_time_continuity(begins=list_begins, ends=list_ends, interval_type=interval_type, interval_duration=interval_duration)
        logger.debug("Do the files represent time continuity? %s" % test)
    return test, total_size


def find_info_from_input_dir(input_dir):
    """
    Find out the variable, table and grid from the input directory
    :param six.string_types input_dir: input directory for files
    :return six.string_types,six.string_types,six.string_types: variable, table and grid names to be treated
    """
    logger = get_logger()
    directory_name = input_dir.split(os.path.sep)
    if len(directory_name) > 0:
        if len(directory_name) == 1:
            directory_name = directory_name[0]
        elif len(directory_name) > 1 and "_" in directory_name[-1]:
            directory_name = directory_name[-1]
        elif len(directory_name) > 2 and "_" in directory_name[-2]:
            directory_name = directory_name[-2]
        else:
            logger.error("Directory name %s do not seem to be well structured..." % directory_name)
            raise ValueError("Directory name %s do not seem to be well structured..." % directory_name)
    else:
        logger.error("Directory name %s do not seem to be well structured..." % directory_name)
        raise ValueError("Directory name %s do not seem to be well structured..." % directory_name)
    directory_name = directory_name.split("_")
    if len(directory_name) < 4:
        logger.error("Directory's name %s does not fit the template." % "_".join(directory_name))
        raise ValueError("Directory's name %s does not fit the template." % "_".join(directory_name))
    else:
        var = directory_name[1]
        table = directory_name[2]
        grid = "_".join(directory_name[3:])
        return var, table, grid


def do_ncrcat_dir(input_dir, output_dir, max_size, testing=False, hdl="21.14100", verbose=False, pattern="*.nc",
                  no_delete=False, log=None, concatenation_max_files_at_once=200, leap=True):
    """
    Perform ncrcating
    :param six.string_types input_dir: directory in which input files are
    :param six.string_types output_dir: directory in which outputs will be
    :param six.string_types or int max_size: split frequencies file or maximum size of the outputs
    :param bool testing: is this launch a test?
    :param six.string_types hdl: hdl of the output files
    :param bool verbose: should the code be launched in verbose mode?
    :param six.string_types pattern: pattern of the files to be considered
    :param bool no_delete: should the input files and input_dir be deleted once the catting is done?
    """
    # Find variable, grid and table to be processed
    var, table, grid = find_info_from_input_dir(input_dir=input_dir)
    if isinstance(max_size, six.string_types) and os.path.isfile(max_size):
        subprocess_log = os.sep.join([output_dir, "log", os.path.basename(input_dir) + ".txt"])
    else:
        subprocess_log = os.sep.join([output_dir, "log", "_".join([var, grid, table]) + ".txt"])
    logger = change_log_file(subprocess_log)
    logger.debug("Variable/table/Grid to process: %s/%s/%s" % (var, table, grid))
    logger.debug("Directory to be treated: %s" % input_dir)
    logger.debug("Pattern to be treated: %s" % pattern)

    # Move to current directory
    oldcwd = os.getcwd()
    os.chdir(input_dir)
    logger.debug("Change current directory to %s" % input_dir)

    # Find the files to be treated
    allfiles = glob_re_regexp(pattern=pattern, input_dir=input_dir)
    allfiles = sorted(allfiles)

    # Deal with case where there are files which match the considered pattern
    if len(allfiles) > 0:
        # Initialize the list of files which are still to be assembled and add the files size, begin date and end date
        files = list()
        sizes = list()
        begins = list()
        ends = list()
        for a_file in allfiles:
            a_match = regexp.match(a_file)
            if a_match is not None:
                a_match = a_match.groupdict()
                files.append(a_file)
                sizes.append(os.path.getsize(a_file))
                begins.append(a_match["date_begin"])
                ends.append(a_match["date_end"])
            else:
                logger.error("The following file does not match regexp: %s" % a_file)
                raise ValueError("The following file does not match regexp: %s" % a_file)

        logger.info("The files to be concatenate are (name/size/begin date/end date):")
        for (f, s, b, e) in zip(files, sizes, begins, ends):
            logger.info("/".join([f, str(s), b, e]))

        # Call specific treatments
        if len(files) > 0:
            if len(begins[0]) == 4:
                interval_type = "year"
            elif len(begins[0]) == 6:
                interval_type = "month"
            elif len(begins[0]) == 8:
                interval_type = "day"
            else:
                interval_type = "hour"
            if len(files) > 1:
                interval_duration = Date.from_string(begins[1], leap=leap) - Date.from_string(ends[0], leap=leap)
                if interval_duration[interval_type] != 0:
                    interval_duration = interval_duration[interval_type]
                else:
                    interval_duration = 1
            else:
                interval_duration = 1
            logger.debug("Is max size %s a file? %s" % (max_size, os.path.isfile(max_size)))
            if isinstance(max_size, six.string_types) and os.path.isfile(max_size):
                logger.debug("Deal with split freqs file %s" % max_size)
                do_ncrcat_dir_by_time(output_dir=output_dir, max_size=max_size, testing=testing, hdl=hdl, verbose=verbose,
                                      var=var, log=subprocess_log, files=files, begins=begins, ends=ends, table=table,
                                      no_delete=no_delete, concatenation_max_files_at_once=concatenation_max_files_at_once,
                                      leap=leap, interval_type=interval_type, interval_duration=interval_duration)
            else:
                logger.debug("Deal with max size %s" % max_size)
                do_ncrcat_dir_by_size(output_dir=output_dir, max_size=max_size, testing=testing, hdl=hdl, verbose=verbose,
                                      var=var, log=subprocess_log, files=files, sizes=sizes, begins=begins, ends=ends,
                                      no_delete=no_delete, concatenation_max_files_at_once=concatenation_max_files_at_once,
                                      leap=leap, interval_type=interval_type, interval_duration=interval_duration)

        logger = change_log_file(log)
        # Check results
        allfiles = glob_re_regexp(pattern=pattern, input_dir=input_dir)
        if testing:
            logger.error("Test of ncrcatdir_by_size.py finished")
            raise Exception("Test of ncrcatdir_by_size.py finished")
        elif len(allfiles) > 0:
            logger.error("Issue with %s %s %s, see %s" % (var, table, grid, subprocess_log))
            raise Exception("Issue with %s %s %s, see %s" % (var, table, grid, subprocess_log))
        else:
            if os.path.exists(subprocess_log):
                try:
                    os.remove(subprocess_log)
                except OSError:
                    pass
                finally:
                    if os.path.exists(subprocess_log):
                        logger.error("Could not remove %s" % subprocess_log)
                        raise OSError("Could not remove %s" % subprocess_log)
            os.chdir(oldcwd)
            if not no_delete:
                try:
                    os.removedirs(input_dir)
                except OSError:
                    pass
                finally:
                    if os.path.exists(input_dir):
                        logger.error("Could not remove %s" % input_dir)
                        raise OSError("Could not remove %s" % input_dir)
            logger.info("processed var/table/grid : %s/%s/%s" % (var, table, grid))
    else:
        logger.info("No file match pattern %s, skip" % pattern)
        logger = change_log_file(log)
        os.chdir(oldcwd)
        logger.info("Try dir %s with next pattern, no file match with pattern %s" % (input_dir, pattern))


def do_ncrcat_dir_by_time(output_dir, max_size, testing, hdl, var, table, files, begins, ends, interval_type, interval_duration,
                          no_delete=False, log=None, verbose=False, concatenation_max_files_at_once=200, leap=True):
    """
    Perform ncrcating in case of split frequencies
    :param six.string_types output_dir: directory in which outputs will be produced
    :param six.string_types max_size: split frequencies file
    :param bool testing: is this launch a test?
    :param six.string_types hdl: hdl for the output files
    :param six.string_types var: variable to be treated
    :param six.string_types table: table to be treated
    :param list of six.string_types files: name of the files to be concatenate
    :param list of six.string_types begins: begin date of the files to be concatenate
    :param list of six.string_types ends: end dates of the files to be concatenate
    :param bool no_delete: Should the files be deleted once catting is done?
    """
    logger = get_logger()
    # Find maximum duration allowed
    max_duration_value, max_duration_type = find_max_duration(max_size=max_size, var=var, table=table)
    logger.debug("Max duration interval found %s %s" % (max_duration_value, max_duration_type))

    # Find the correct list of files to concatenate
    i_begin = 0
    i_end = len(files) - 1
    begins_date = [Date.from_string(elt, leap=leap) for elt in begins]
    ends_date = [Date.from_string(elt, leap=leap) for elt in ends]
    while (i_begin <= i_end) and (i_begin < len(files)):
        logger.debug("Indexes between %d and %d are treated" % (i_begin, i_end))
        test = False
        while i_begin < i_end and not test:
            logger.debug("Begin and end strings: %s %s" % (begins[i_begin], ends[i_end]))
            begin = begins_date[i_begin]
            end = ends_date[i_end]
            logger.debug("First and last dates treated %s %s" % (begin, end))
            if is_interval_between_dates_ok(first_date=begin, last_date=end, interval_type=max_duration_type,
                                            interval_duration=max_duration_value, allow_less=True):
                logger.debug("Interval between dates corresponds")
                if check_time_continuity(begins=begins_date[i_begin:i_end + 1], ends=ends_date[i_begin:i_end + 1],
                                         interval_type=interval_type, interval_duration=interval_duration):
                    test = True
                    logger.debug("Time is continued between files")
                else:
                    logger.debug("Time is not continued between files")
                    i_end -= 1
            else:
                logger.debug("Interval between dates does not correspond")
                i_end -= 1
        if not test:
            # Copy only the first file
            logger.debug("Deal with a single element %s" % files[i_begin])
            i_end = i_begin
            test = True
        if test:
            # Concatenate the files that where found and go on with the next ones
            logger.debug("Concatenate the following list of files: %s" % files[i_begin:i_end + 1])
            concatenate_files(list_files=files[i_begin:i_end + 1], list_begins=begins[i_begin:i_end + 1],
                              output_dir=output_dir, hdl=hdl, uuidgen=str(uuid.uuid4()), log=log,
                              testing=testing, verbose=verbose, no_delete=no_delete,
                              concatenation_max_files_at_once=concatenation_max_files_at_once)
            i_begin = i_end + 1
            i_end = len(files) - 1
        else:
            logger.error("Unable to cut the files into coherent periods...")
            raise Exception("Unable to cut the files into coherent periods...")


def do_ncrcat_dir_by_size(output_dir, max_size, testing, hdl, verbose, var, log, files, sizes, begins, ends,
                         interval_type, interval_duration, no_delete=False, concatenation_max_files_at_once=200, leap=True):
    """
    Perform ncrcating in case of max size
    :param six.string_types output_dir: directory in which outputs will be produced
    :param six.string_types or int max_size: split frequencies file
    :param bool testing: is this launch a test?
    :param six.string_types hdl: hdl for the output files
    :param bool verbose: should the code be launched in verbose mode?
    :param six.string_types var: variable to be treated
    :param six.string_types log: log file name
    :param list of six.string_types files: name of the files to be concatenate
    :param list of int sizes: size of the files to be concatenate
    :param list of six.string_types begins: begin date of the files to be concatenate
    :param list of six.string_types ends: end dates of the files to be concatenate
    :param bool no_delete: Should the files be deleted once catting is done?
    """
    logger = get_logger()
    # Convert max size to kbytes
    try:
        max_size = int(max_size)
    except:
        logger.error("Max size should be an integer. "
                     "Should it be a file containing split frequencies, check that the file exists...")
        raise Exception("Max size should be an integer. "
                        "Should it be a file containing split frequencies, check that the file exists...")
    max_size = max_size * 1000 * 1000

    # Find the fixed size for the considered variable
    fixed_size = find_fixed_size(a_file=files[0], var=var, a_size=sizes[0])
    logger.debug("The fixed size of the files containing the variable %s is: %s" % (var, fixed_size))
    # Find the correct list of files to concatenate
    i_begin = 0
    i_end = len(files)
    begins_date = [Date.from_string(elt, leap=leap) for elt in begins]
    ends_date = [Date.from_string(elt, leap=leap) for elt in ends]
    while (i_begin <= i_end - 1) and (i_begin < len(files)):
        logger.debug("Indexes between %d and %d are treated" % (i_begin, i_end - 1))
        # ----------------------------------
        # Case of complete sequence to check
        # ----------------------------------
        logger.debug("Treat the complete period")
        (test, total_size) = \
            check_files_list(list_sizes=sizes[i_begin:i_end], list_begins=begins_date[i_begin:i_end],
                             list_ends=ends_date[i_begin:i_end], fixed_size=fixed_size, max_size=max_size, log=log,
                             verbose=verbose, interval_type=interval_type, interval_duration=interval_duration)
        # ---------------------------------------
        # Case of a part of the sequence to check
        # ---------------------------------------
        if not test:
            logger.debug("Treat part of the complete period")
            i_duration = 0
            begin_date = begins_date[i_begin]
            logger.debug("Treat periods beginning on %s" % begin_date)
            # Loop on durations allowed
            while i_duration < len(durations_allowed) and not test:
                logger.debug("Deal with a period of %s" % durations_allowed[i_duration])
                next_end_date = \
                    begin_date.add_interval(**{durations_allowed[i_duration][0]: durations_allowed[i_duration][1]})
                next_end_date = next_end_date.add_interval(**{interval_type: -interval_duration})
                logger.debug("The end date for this duration is %s" % next_end_date)
                # Loop on date formats
                if next_end_date in ends_date:
                    end_date_found = ends_date.index(next_end_date) + 1
                    logger.debug("Yes at pos %s" % end_date_found)
                else:
                    end_date_found = None
                    logger.debug("No")
                if end_date_found:
                    (test, total_size) = check_files_list(list_sizes=sizes[i_begin:end_date_found],
                                                          list_begins=begins_date[i_begin:end_date_found],
                                                          list_ends=ends_date[i_begin:end_date_found],
                                                          fixed_size=fixed_size, max_size=max_size,
                                                          log=log, verbose=verbose, interval_type=interval_type,
                                                          interval_duration=interval_duration)
                    if test:
                        i_end = end_date_found
                if not test:
                    i_duration += 1
            if i_duration == len(durations_allowed):
                # Copy the first file only
                logger.debug("Deal with a single element %s" % files[i_begin])
                i_end = i_begin + 1
                total_size = sizes[i_begin]
                logger.debug("Its size is %s" % total_size)
                test = True
        if test:
            # Concatenate the files that where found and go on with the next ones
            logger.debug("Concatenate the following list of files: %s" % files[i_begin:i_end])
            concatenate_files(list_files=files[i_begin:i_end], list_begins=begins[i_begin:i_end],
                              output_dir=output_dir, hdl=hdl, uuidgen=str(uuid.uuid4()), log=log,
                              total_size=total_size, testing=testing, verbose=verbose, no_delete=no_delete,
                              concatenation_max_files_at_once=concatenation_max_files_at_once)
            i_begin = i_end
            i_end = len(files)
        else:
            logger.error("Unable to cut the files into coherent periods...")
            raise Exception("Unable to cut the files into coherent periods...")


def concatenate_files(list_files, list_begins, output_dir, hdl, uuidgen, log, total_size=0, testing=False,
                      verbose=False, no_delete=False, concatenation_max_files_at_once=200):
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
        real_path = os.path.realpath(list_files[0])
        if testing:
            name = os.path.basename(list_files[0])
            name.replace(".nc", "_{}.nc".format(str(total_size)))
            open(os.path.sep.join([output_dir, name]), "a").close()
            logger.debug("Create %s" % name)
        elif no_delete:
            shutil.copy(real_path, output_dir)
            logger.debug("Copy the file to %s" % output_dir)
        else:
            if os.path.islink(list_files[0]):
                shutil.copy(real_path, output_dir)
                os.remove(list_files[0])
            else:
                shutil.move(list_files[0], output_dir)
            logger.debug("Move the file to %s" % output_dir)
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
            do_concatenate(list_files=list_files, name=name, no_delete=no_delete,
                           concatenation_max_files_at_once=concatenation_max_files_at_once)
            logger.debug("Launch ncatted...")
            logger.debug(subprocess.check_output("ncatted --version", shell=True))
            command_line = 'ncatted -h -O -a tracking_id,global,m,c,"hdl:{}/{}" {}'.format(hdl, uuidgen, name)
            logger.debug(command_line)
            logger.debug(subprocess.check_output(command_line, shell=True))


def do_concatenate(list_files, name, no_delete=False, concatenation_max_files_at_once=200, recursion=1):
    logger = get_logger()
    logger.debug("Number of files to be concatenate: %d" % len(list_files))
    if len(list_files) > concatenation_max_files_at_once:
        tmp_name = name + "_{}.nc".format(recursion)
        start_list_files = list_files[0:concatenation_max_files_at_once]
        do_concatenate(start_list_files, name=tmp_name, no_delete=no_delete,
                       concatenation_max_files_at_once=concatenation_max_files_at_once)
        end_list_files = list_files[concatenation_max_files_at_once:]
        end_list_files.insert(0, tmp_name)
        do_concatenate(end_list_files, name=name, no_delete=no_delete,
                       concatenation_max_files_at_once=concatenation_max_files_at_once, recursion=recursion + 1)
    else:
        logger.debug("Launch ncrcat...")
        logger.debug(subprocess.check_output("ncrcat --version", shell=True))
        command_line = 'ncrcat -h -H -O {} {}'.format(" ".join(list_files), name)
        logger.debug(command_line)
        logger.debug(subprocess.check_output(command_line, shell=True))
        if not no_delete:
            logger.debug("Make house keeping")
            for a_file in list_files:
                logger.debug("Remove %s" % a_file)
                os.remove(a_file)


def find_fixed_size(a_file, a_size, var):
    """
    Find the fixed size of a NetCDF file (coordinates, dim... but not value of the main field)
    :param six.string_types a_file: file from which the fixed size will be computed
    :param six.string_types var: variable contained by the file
    :return int: the fixed size of the file
    """
    fixed_fic = "fixfield.nc"
    if var in ["None", "none", None]:
        subprocess.check_call("ncks -O -x {} {}".format(a_file, fixed_fic), shell=True)
    else:
        subprocess.check_call("ncks -O -x -v {} {} {}".format(var, a_file, fixed_fic), shell=True)
    fixedsize = os.path.getsize(fixed_fic)
    os.remove(fixed_fic)
    if fixedsize > a_size:
        fixedsize = 0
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
        return False, total_size
