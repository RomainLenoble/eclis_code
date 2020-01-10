#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Functions to transpose the content of the output directories of a simulation
into the way it will be used for ncr-catting.
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import os
import glob
from collections import defaultdict
from functools import partial
import shutil
import re

from .date_utilities import convert_string_to_date
from .multiprocessing_interface import launch_several_processes
from .logger import change_log_level, get_logger


dirs_regexp = re.compile(r"\d{8}")


def do_transpose_a_dir(input_dir, prefix, output_dir, outliers, pattern, max_nb_files_per_dir, upostpro, project,
                       log=None):
    logger = get_logger()
    # Check that the input directory exists
    logger.info("Deal with directory %s" % input_dir)
    if not os.path.isdir(input_dir):
        logger.error("Directory %s does not exist." % input_dir)
        raise ValueError("Directory %s does not exist." % input_dir)
    # Determine which part of the file corresponds to the different variables that are interested
    if upostpro is None or "cordex" not in upostpro:
        if project == "ALADIN":
            index_var = 0
            index_freq = -2
            index_grid = 1
        else:
            index_var = 0
            index_freq = 1
            index_grid = 5
    else:
        index_var = 7
        index_freq = 6
        index_grid = None
    logger.debug("Indexes found for var, freq and grid: %d %d %d" %(index_var, index_freq, index_grid))

    # Move to the input directory
    os.chdir(input_dir)
    logger.debug("Change current directory to %s" % input_dir)

    # List all files contained in the input directory
    files_list = glob.glob(pattern)

    # Initialize dictionaries
    files_dict = defaultdict(partial(defaultdict, partial(defaultdict, list)))
    fix_files_dict = defaultdict(partial(defaultdict, partial(defaultdict, list)))

    # Fill dictionaries
    for a_file in files_list:
        split_file = a_file.split("_")
        var = split_file[index_var]
        freq = split_file[index_freq]
        if index_grid:
            grid = split_file[index_grid]
        else:
            grid = ""
        if a_file.endswith("_fx.nc") or a_file.endswith("_fix.nc"):
            fix_files_dict[var][freq][grid].append(a_file)
        else:
            files_dict[var][freq][grid].append(a_file)
    logger.debug("Find the following (var, freq, grid) tuple while filling the fixed fields dictionary:")
    for var in fix_files_dict:
        for freq in fix_files_dict[var]:
            for grid in fix_files_dict[var][freq]:
                logger.debug("%s %s %s" % (var, freq, grid))
    logger.debug("Find the following (var, freq, grid) tuple while filling the other fields dictionary:")
    for var in files_dict:
        for freq in files_dict[var]:
            for grid in files_dict[var][freq]:
                logger.debug("%s %s %s" % (var, freq, grid))

    del files_list

    # Deal with fixed fields
    logger.info("Deal with fixed fields")
    for var in fix_files_dict:
        for freq in fix_files_dict[var]:
            if upostpro in ["no", ]:
                for grid in fix_files_dict[var][freq]:
                    for a_file in fix_files_dict[var][freq][grid]:
                        logger.debug("Copy %s to %s" % (a_file, os.path.sep.join([output_dir, a_file])))
                        shutil.copy(a_file, os.path.sep.join([output_dir, a_file]))

    # Deal with other fields
    logger.info("Deal with other fields")
    for var in files_dict:
        for freq in files_dict[var]:
            for grid in files_dict[var][freq]:
                files_list = files_dict[var][freq][grid]
                logger.debug("Treat (%s, %s, %s) files list: %s" % (var, freq, grid, files_list))
                check_list = ["_".join([var, freq]) == a_file for a_file in files_list]
                if check_list.count(True) > 0:
                    new_list = list()
                    for (isTrue, a_file) in zip(check_list, files_list):
                        if not isTrue:
                            new_list.append(a_file)
                        else:
                            logger.warning("Issue with file %s" % a_file)
                            shutil.move(a_file, outliers)
                    files_list = new_list
                    del new_list

                id = "_".join([prefix, var, freq, grid])
                logger.debug("The id is: %s" % id)

                if len(files_list) > max_nb_files_per_dir:
                    suffix = input_dir.split(os.path.sep)[-1][0:4]
                    out_dir = os.path.sep.join([output_dir, id, suffix])
                else:
                    out_dir = os.path.sep.join([output_dir, id])
                logger.debug("The output dir is: %s" % out_dir)
                try:
                    os.makedirs(out_dir)
                except OSError:
                    pass
                finally:
                    if not os.path.isdir(out_dir):
                        raise OSError("Could not create the output directory %s" % out_dir)

                for a_file in files_list:
                    new_place = os.path.sep.join([out_dir, a_file])
                    if not os.path.exists(new_place):
                        os.symlink(os.path.sep.join([input_dir, a_file]), new_place)
                        logger.debug("Make symbolic link between %s and %s" %
                                     (os.path.sep.join([input_dir, a_file]), new_place))

    logger.info("processed dir %s" % input_dir)


def do_transpose(input_dir, output_dir, log, carry_on=False, raz=True, on_fly=False, sji=None, patterns="*.nc",
                 begin_date=None, end_date=None, maxproc=None, postpros="no", project="default", verbose=False):
    # Change the log file
    logger = get_logger()
    if verbose:
        change_log_level("debug")
    # Correct max_proc if needed
    if maxproc is None:
        if sji is None:
            maxproc = 1
        else:
            maxproc = 40
    logger.debug("Max processors used: %d" % maxproc)

    # Setup the prefix for symlink dirs ; must have no '_' !
    prefix = "toncrcat"
    logger.debug("The prefix used for the transposed directories is: %s" % prefix)

    # Change the current directory
    os.chdir(input_dir)
    logger.debug("Move to directory: %s" % input_dir)

    # Find out the directories to be treated
    if not carry_on:
        dirs = glob.glob(r"*")
        dirs = [d for d in dirs if dirs_regexp.match(d) and os.path.isdir(d)]
        dirs = sorted(dirs)
        logger.debug("Directories matching date found in the current directory:")
        logger.debug(dirs)

    # Initialize transpose_last_date or the dates interval
    transpose_last_date_file = os.path.sep.join([output_dir, "transpose_last_date"])
    if begin_date is None and end_date is None:
        logger.debug("Case of begin_date and end_date are None")
        if not raz and os.path.exists(transpose_last_date_file):
            logger.info("Read transpose last date file")
            with open(transpose_last_date_file) as transpose_last_date_fic:
                transpose_last_date = transpose_last_date_fic.read()
            transpose_last_date = convert_string_to_date(transpose_last_date)
        else:
            logger.debug("If len(dirs) > 0 (%s), use the first element, else None" % len(dirs))
            if len(dirs) > 0:
                logger.debug("Transpose last date is %s" % dirs[0])
                transpose_last_date = convert_string_to_date(dirs[0])
            else:
                transpose_last_date = None
    else:
        logger.debug("Case of begin_date is not None (%s) and/or end_date is not None (%s)" %
                     (begin_date, end_date))
        if begin_date is not None:
            begin_date = convert_string_to_date(begin_date)
        if end_date is not None:
            end_date = convert_string_to_date(end_date)
        transpose_last_date = None
    logger.debug("Last date transpose taken into account: %s" % transpose_last_date)
    logger.debug("Begin and end dates chosen: %s and %s" % (begin_date, end_date))

    # List subdirs which name matches pattern YYYYMMDD and which are not yet processed
    logger.debug("Should assembling be carried on? %s" % carry_on)
    if not carry_on and len(dirs) > 0:
        if transpose_last_date is not None:
            dirs = [d for d in dirs if convert_string_to_date(d) >= transpose_last_date]
        elif begin_date is not None and end_date is not None:
            dirs = [d for d in dirs if begin_date <= convert_string_to_date(d) <= end_date]
        elif begin_date is not None and end_date is None:
            dirs = [d for d in dirs if begin_date <= convert_string_to_date(d)]
        else:
            dirs = [d for d in dirs if convert_string_to_date(d) <= end_date]
        logger.debug("Directories matching date found in the current directory after filtering:")
        logger.debug("%s" % dirs)

        # Discard last dir if applicable
        if on_fly:
            last = dirs.pop()
        else:
            last = dirs[-1]
        logger.debug("Directories to be treated:")
        logger.debug("%s" % dirs)

        # Find the max number of files per dir
        years = sorted(list(set([d[0:4] for d in dirs])))
        max_files_per_dir = 12 * len(years) / len(dirs)
        logger.info("Max number of files allowed by directory before annual ncrcatting: %d" % max_files_per_dir)

        # Loop on subdirs, linking each file in a new subdir named $out/tocat_variable_table_grid
        # This is done in parallel thanks to xargs
        dirs = [os.sep.join([input_dir, d]) for d in dirs]
        logger.info("Creating symlink dirs transposing these dirs %s" % dirs)
        outliers = os.path.sep.join([output_dir, "outliers"])
        if not os.path.isdir(outliers):
            os.makedirs(outliers)

        if not os.path.isdir(output_dir):
            os.makedirs(output_dir)

        for pattern in patterns:
            launch_several_processes(func=do_transpose_a_dir, list_values=dirs, max_procs=maxproc,
                                     fixed_options=dict(prefix=prefix, output_dir=output_dir, outliers=outliers,
                                                        pattern=pattern, max_nb_files_per_dir=max_files_per_dir,
                                                        upostpro=postpros, project=project, log=log)
                                     )
        os.chdir(output_dir)

        # Record which date has been reached
        logger.debug("Write the last date done: %s" % last)
        if os.path.exists(transpose_last_date_file):
            os.remove(transpose_last_date_file)
        with open(transpose_last_date_file, "w") as transpose_last_date_fic:
            transpose_last_date_fic.write(last)

        # Handle fixed fields
        logger.debug("Handle fixed fields")
        for dfx in glob.glob("{}*[fx|fix]_g".format(prefix)):
            for fx in glob.glob(os.path.sep.join([dfx, "*"])):
                shutil.copy(fx, output_dir)
            shutil.rmtree(dfx)

    else:
        os.chdir(output_dir)
        logger.debug("Move to directory: %s" % output_dir)

    # Deal with fixed fields
    vtdirs = list()
    for d in glob.glob(os.sep.join([output_dir, "_".join([prefix, "*", "*", "*"])])):
        if os.path.isdir(d) and not d.endswith("fx") and not d.endswith("fix"):
            list_content = glob.glob(os.path.sep.join([d, "*"]))
            list_dirs = sorted([subd for subd in list_content if os.path.isdir(subd)])
            list_files = sorted(list(set(list_content) - set(list_dirs)))
            if len(list_dirs) > 0 and len(list_files) > 0:
                # Move all links to the main directory
                vtdirs.append(d)
                for subd in list_dirs:
                    for f in glob.glob(os.path.sep.join([d, subd, "*"])):
                        shutil.move(f, d)
                    os.remove(subd)
            elif len(list_dirs) > 0:
                vtdirs.extend(list_dirs)
            elif len(list_files) > 0:
                vtdirs.append(d)

    # Return the list of directories that must be treated during ncr-catting
    return vtdirs
