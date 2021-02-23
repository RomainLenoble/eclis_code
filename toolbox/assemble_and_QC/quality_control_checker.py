#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Functions to perform quality control, mostly using external tools.
Those tools must run on compute nodes.
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import subprocess
import time
import copy
import os

from toolbox.assemble_and_QC.tools import AssembleAndQCError
from toolbox.assemble_and_QC.logger import get_logger


def perform_nctime(nctime, datadir, log, nctime_excluded_files=None, nctime_max_proc=None, maxproc=10,
                   process_axis_ckeck=False, fatal=False):
    logger = get_logger()
    if nctime is not None:
        # Find out NCTIME max proc
        if nctime_max_proc is None:
            maxproc = int(maxproc)
            nctime_max_proc = min(maxproc, 10)
        # Perform overlap check
        logger.info("Running nctime overlap")
        nctime_path = nctime.split(" ")[-1]
        if not os.path.isfile(nctime_path):
            logger.error("The nctime script %s does not exists..." % nctime_path)
            raise OSError("The nctime script %s does not exists..." % nctime_path)
        subprocess_env = copy.deepcopy(os.environ)
        subprocess_env["nctime_maxproc"] = str(nctime_max_proc)
        command_line = " ".join([nctime, datadir])
        if nctime_excluded_files is not None:
            command_line = " ".join([command_line, nctime_excluded_files])
        time_init = time.time()
        with open(log, "a") as log_fic:
            rep = subprocess.call(command_line, stdout=log_fic, stderr=log_fic, env=subprocess_env, shell=True)
        logger.info("Running time (in seconds): %s" % (time.time() - time_init))
        if rep != 0 and fatal:
            logger.error("----------------------------------------------------------------------------------")
            logger.error("NCTIME QC exit code is %d - see %s for details" % (rep, log))
            logger.error("----------------------------------------------------------------------------------")
            raise AssembleAndQCError("Error during NCTIME overlap check")
        # If needed, perform axis check
        if process_axis_ckeck:
            logger.info("Running nctime axis")
            subprocess_env["nctime_option"] = "axis"
            time_init = time.time()
            with open(log, "a") as log_fic:
                rep = subprocess.call(command_line, stdout=log_fic, stderr=log_fic, env=subprocess_env, shell=True)
            logger.info("Running time (in seconds): %s" % (time.time() - time_init))
            if rep != 0 and fatal:
                logger.error("----------------------------------------------------------------------------------")
                logger.error("NCTIME QC exit code is %d - see %s for details" % (rep, log))
                logger.error("----------------------------------------------------------------------------------")
                raise AssembleAndQCError("Error during NCTIME axis check")
        # Print the result
        logger.info("----------------------------------------------------------------------------------")
        logger.info("NCTIME QC exit code is %d - see %s for details" % (rep, log))
        logger.info("----------------------------------------------------------------------------------")


def perform_prepare(prepare, datadir, log, maxproc=40, prepare_excluded_files=None, lfix_stdnames=0, fatal=False):
    logger = get_logger()
    if prepare is not None:
        logger.info("Launching PrePARE")
        if not os.path.isfile(prepare):
            logger.error("The PrePARE script %s does not exists..." % prepare)
            raise OSError("The PrePARE script %s does not exists..." % prepare)
        # Perform PrePARE check
        subprocess_env = copy.deepcopy(os.environ)
        subprocess_env["LFIX_STDNAMES"] = str(lfix_stdnames)
        subprocess_env["maxproc"] = str(maxproc)
        command_line = " ".join([prepare, datadir])
        if prepare_excluded_files is not None:
            command_line = " ".join([command_line, prepare_excluded_files])
        time_init = time.time()
        with open(log, "a") as log_fic:
            rep = subprocess.call(command_line, stdout=log_fic, stderr=log_fic, env=subprocess_env, shell=True)
        logger.info("Running time (in seconds): %s" % (time.time() - time_init))
        # Print the result
        logger.info("----------------------------------------------------------------------------------")
        logger.info("PrePARE QC exit code is %d - see %s for details" % (rep, log))
        logger.info("----------------------------------------------------------------------------------")
        if rep != 0 and fatal:
            raise AssembleAndQCError("Error during PrePARE check")


def perform_PNQC(PNQC, datadir, log, maxproc=10):
    logger = get_logger()
    if PNQC is not None:
        logger.info("Launching PNQC")
        if not os.path.isfile(PNQC):
            logger.error("The PNQC script %s does not exists..." % PNQC)
            raise OSError("The PNQC script %s does not exists..." % PNQC)
        # Perform PNQC
        subprocess_env = copy.deepcopy(os.environ)
        subprocess_env["maxproc"] = str(maxproc)
        command_line = " ".join([PNQC, datadir])
        time_init = time.time()
        with open(log, "a") as log_fic:
            subprocess.call(command_line, stdout=log_fic, stderr=log_fic, env=subprocess_env, shell=True)
        logger.info("Running time (in seconds): %s" % (time.time() - time_init))
        # Print the results
        logger.info("----------------------------------------------------------------------------------")
        logger.info("PNQC results (also available at %s)" % log)
        logger.info("----------------------------------------------------------------------------------")
        with open(log, "r") as log_fic:
            logger.info(log_fic.read())
