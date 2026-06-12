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

from toolbox.assemble_and_QC.date_utilities import Date
from toolbox.assemble_and_QC.multiprocessing_interface import launch_several_processes
from toolbox.assemble_and_QC.logger import change_log_level, get_logger
from toolbox.assemble_and_QC.utilities import glob_re_regexp
from toolbox.assemble_and_QC.tools import AssembleAndQCError

dirs_regexp = re.compile(r"\d{8}")


def do_transpose_a_dir(input_dir, prefix, output_dir, outliers, pattern, max_nb_files_per_dir, upostpro, project,
                       fix_dir):
    logger = get_logger()
    prefix_log = os.path.basename(input_dir)
    # Check that the input directory exists
    logger.info("%s: Deal with directory %s" % (prefix_log, input_dir))
    if not os.path.isdir(input_dir):
        logger.error("%s: Directory %s does not exist." % (prefix_log, input_dir))
        raise ValueError("%s: Directory %s does not exist." % (prefix_log, input_dir))
    # Determine which part of the file corresponds to the different variables that are interested
    if upostpro is None or "cordex" not in upostpro:
        if project in ["ALADIN", ]:
            index_var = 0
            index_freq = -2
            index_grid = 1
        elif project in ["AR7-FT", ]:
            index_var = [0, 1]
            index_freq = 2
            index_grid = [3, 4]
        else:
            index_var = 0
            index_freq = 1
            index_grid = 5
    else:
        index_var = 7
        index_freq = 6
        index_grid = None
    logger.debug("%s: Indexes found for var, freq and grid: %s %d %s" % (prefix_log, index_var, index_freq, index_grid))

    # Move to the input directory
    os.chdir(input_dir)
    logger.debug("%s: Change current directory to %s" % (prefix_log, input_dir))

    # List all files contained in the input directory
    files_list = glob_re_regexp(pattern)

    # Discard dummy files
    files_list = [f for f in files_list if "dummy" not in f]

    # Check that there is the same number of "_" in the files name
    files_nb_underscores = [f.count("_") for f in files_list if "fx" in f or "fix" in f]
    if len(files_nb_underscores) > 0:
        nb_ref = files_nb_underscores.pop()
        if not(all([nb == nb_ref for nb in files_nb_underscores])):
            logger.warning("Different number of '_' in fix fields filenames in %s." % input_dir)
        del nb_ref
    files_nb_underscores = [f.count("_") for f in files_list if "fx" not in f and "fix" not in f]
    if len(files_nb_underscores) > 0:
        nb_ref = files_nb_underscores.pop()
        if not(all([nb == nb_ref for nb in files_nb_underscores])):
            logger.warning("Different number of '_' in filenames in %s." % input_dir)
        del nb_ref
    del files_nb_underscores

    # Initialize dictionaries
    files_dict = defaultdict(partial(defaultdict, partial(defaultdict, list)))
    fix_files_dict = defaultdict(partial(defaultdict, partial(defaultdict, list)))

    # Fill dictionaries
    for a_file in files_list:
        logger.debug("%s: Treat file %s" % (prefix_log, a_file))
        split_file = a_file.split("_")
        if isinstance(index_var, int):
            var = split_file[index_var]
        elif isinstance(index_var, list):
            var = "-".join([split_file[i] for i in index_var])
        else:
            logger.error("Unexpected value for index_var: %s" % index_var)
            raise ValueError("Unexpected value for index_var: %s" % index_var)
        freq = split_file[index_freq]
        if index_grid is None:
            grid = ""
        elif isinstance(index_grid, int):
            grid = split_file[index_grid]
        elif isinstance(index_grid, list):
            grid = "-".join([split_file[i] for i in index_grid])
        else:
            logger.error("Unexpected value for index_grid: %s" % index_grid)
            raise ValueError("Unexpected value for index_grid: %s" % index_grid)
        if a_file.endswith("_fx.nc") or a_file.endswith("_fix.nc") or "fx" in freq or "fix" in freq:
            fix_files_dict[var][freq][grid].append(a_file)
        else:
            files_dict[var][freq][grid].append(a_file)
    logger.debug("%s: Find the following (var, freq, grid) tuple while filling the fixed fields dictionary:" %
                 prefix_log)
    for var in fix_files_dict:
        for freq in fix_files_dict[var]:
            for grid in fix_files_dict[var][freq]:
                logger.debug("%s: %s %s %s" % (prefix_log, var, freq, grid))
    logger.debug("%s: Find the following (var, freq, grid) tuple while filling the other fields dictionary:" %
                 prefix_log)
    for var in files_dict:
        for freq in files_dict[var]:
            for grid in files_dict[var][freq]:
                logger.debug("%s: %s %s %s" % (prefix_log, var, freq, grid))

    del files_list

    # Deal with fixed fields
    logger.info("%s: Deal with fixed fields" % prefix_log)
    # Check this condition... Where the fixed fields should be put in the other cases?
    for var in fix_files_dict:
        for freq in fix_files_dict[var]:
            for grid in fix_files_dict[var][freq]:
                for a_file in fix_files_dict[var][freq][grid]:
                    logger.debug("%s: Copy %s to %s" % (prefix_log, a_file, os.path.sep.join([output_dir, a_file])))
                    shutil.copy(a_file, os.path.sep.join([fix_dir, a_file]))

    # Deal with other fields
    logger.info("%s: Deal with other fields" % prefix_log)
    for var in files_dict:
        for freq in files_dict[var]:
            for grid in files_dict[var][freq]:
                files_list = files_dict[var][freq][grid]
                logger.debug("%s: Treat (%s, %s, %s) files list: %s" % (prefix_log, var, freq, grid, files_list))
                check_list = ["_".join([var, freq]) == a_file for a_file in files_list]
                if check_list.count(True) > 0:
                    new_list = list()
                    for (isTrue, a_file) in zip(check_list, files_list):
                        if not isTrue:
                            new_list.append(a_file)
                        else:
                            logger.warning("%s: Issue with file %s" % (prefix_log, a_file))
                            shutil.move(a_file, outliers)
                    files_list = new_list
                    del new_list

                id = "_".join([prefix, var, freq, grid])
                logger.debug("%s: The id is: %s" % (prefix_log, id))

                if len(files_list) > max_nb_files_per_dir:
                    suffix = input_dir.split(os.path.sep)[-1][0:4]
                    out_dir = os.path.sep.join([output_dir, id, suffix])
                else:
                    out_dir = os.path.sep.join([output_dir, id])
                logger.debug("%s: The output dir is: %s" % (prefix_log, out_dir))
                try:
                    os.makedirs(out_dir)
                except OSError:
                    pass
                finally:
                    if not os.path.isdir(out_dir):
                        raise OSError("%s: Could not create the output directory %s" % (prefix_log, out_dir))

                for a_file in files_list:
                    new_place = os.path.sep.join([out_dir, a_file])
                    if not os.path.exists(new_place):
                        os.symlink(os.path.sep.join([input_dir, a_file]), new_place)
                        logger.debug("%s: Make symbolic link between %s and %s" %
                                     (prefix_log, os.path.sep.join([input_dir, a_file]), new_place))

    logger.info("%s: Processed dir %s" % (prefix_log, input_dir))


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

    # Create the directory for fixed files
    if postpros is not None and postpros not in ["no", ]:
        fix_dir = output_dir
    else:
        fix_dir = os.path.sep.join([output_dir, "fixed_fields"])
        if not os.path.exists(fix_dir):
            os.makedirs(fix_dir)

    # Find out the directories to be treated
    if not carry_on:
        dirs = glob.glob(r"*")
        dirs = [d for d in dirs if dirs_regexp.match(d) and os.path.isdir(d)]
        dirs = sorted(dirs)
        logger.debug("Directories matching date found in the current directory:")
        logger.debug(dirs)
    else:
        dirs = list()

    # Initialize transpose_last_date or the dates interval
    transpose_last_date_file = os.path.sep.join([output_dir, "transpose_last_date"])
    if begin_date is None and end_date is None:
        logger.debug("Case of begin_date and end_date are None")
        if not raz and os.path.exists(transpose_last_date_file):
            logger.info("Read transpose last date file")
            with open(transpose_last_date_file) as transpose_last_date_fic:
                transpose_last_date = transpose_last_date_fic.read()
            transpose_last_date = transpose_last_date.strip("\n").strip("\t").strip(" ")
            transpose_last_date = Date.from_string(transpose_last_date)
        else:
            logger.debug("If len(dirs) > 0 (%s), use the first element, else None" % len(dirs))
            if len(dirs) > 0:
                logger.debug("Transpose last date is %s" % dirs[0])
                transpose_last_date = Date.from_string(dirs[0])
            else:
                transpose_last_date = None
    else:
        logger.debug("Case of begin_date is not None (%s) and/or end_date is not None (%s)" %
                     (begin_date, end_date))
        if begin_date is not None:
            begin_date = Date.from_string(begin_date)
        if end_date is not None:
            end_date = Date.from_string(end_date)
        transpose_last_date = None
    logger.debug("Last date transpose taken into account: %s" % transpose_last_date)
    logger.debug("Begin and end dates chosen: %s and %s" % (begin_date, end_date))

    # List subdirs which name matches pattern YYYYMMDD and which are not yet processed
    logger.debug("Should assembling be carried on? %s" % carry_on)
    if not carry_on and len(dirs) > 0:
        if transpose_last_date is not None:
            dirs = [d for d in dirs if Date.from_string(d) >= transpose_last_date]
        elif begin_date is not None and end_date is not None:
            dirs = [d for d in dirs if begin_date <= Date.from_string(d) <= end_date]
        elif begin_date is not None and end_date is None:
            dirs = [d for d in dirs if begin_date <= Date.from_string(d)]
        else:
            dirs = [d for d in dirs if Date.from_string(d) <= end_date]
        logger.debug("Directories matching date found in the current directory after filtering:")
        logger.debug("%s" % dirs)

        # Discard last dir if applicable
        if on_fly and end_date is None:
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
                                                        upostpro=postpros, project=project, fix_dir=fix_dir)
                                     )
        os.chdir(output_dir)

        # Record which date has been reached
        logger.debug("Write the last date done: %s" % last)
        if os.path.exists(transpose_last_date_file):
            os.remove(transpose_last_date_file)
        with open(transpose_last_date_file, "w") as transpose_last_date_fic:
            transpose_last_date_fic.write(last)

    else:
        os.chdir(output_dir)
        logger.debug("Move to directory: %s" % output_dir)

    # Deal with non fixed fields
    logger.debug("Check dirs for non fixed fields")
    vtdirs = list()
    for d in glob.glob(os.sep.join([output_dir, "_".join([prefix, "*", "*", "*"])])):
        if os.path.isdir(d) and not d.endswith("fx") and not d.endswith("fix"):
            logger.debug("Check dir %s" % d)
            list_content = glob.glob(os.path.sep.join([d, "*"]))
            list_dirs = sorted([subd for subd in list_content if os.path.isdir(subd)])
            list_files = sorted(list(set(list_content) - set(list_dirs)))
            if len(list_dirs) > 0 and len(list_files) > 0:
                # Move all links to the main directory
                vtdirs.append(d)
                for subd in list_dirs:
                    for f in glob.glob(os.path.sep.join([subd, "*"])):
                        shutil.move(f, d)
                    shutil.rmtree(subd)
            elif len(list_dirs) > 0:
                vtdirs.extend(list_dirs)
            elif len(list_files) > 0:
                vtdirs.append(d)

    # Return the list of directories that must be treated during ncr-catting
    return vtdirs
