#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Functions used in post-processing
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import time
import subprocess
import os
import copy

from toolbox.assemble_and_QC.logger import get_logger


def perform_post_processing(upostpro, datadir, expid, listings, hdl, geom, maxproc, sji, log):
    logger = get_logger()
    logger.info("User defined post-processing (after ncrcat): %s" % upostpro)
    test_upostpro = upostpro.split(" ")[-1]
    if not os.path.isfile(test_upostpro):
        logger.error("The post-treatment script %s does not exists..." % test_upostpro)
        raise OSError("The post-treatment script %s does not exists..." % test_upostpro)
    if upostpro is not None:
        subprocess_env = copy.deepcopy(os.environ)
        subprocess_env["EXPID"] = expid
        subprocess_env["DATADIR"] = datadir
        subprocess_env["LISTINGS"] = listings
        subprocess_env["maxproc"] = str(maxproc)
        subprocess_env["sji"] = sji
        if geom is not None:
            subprocess_env["GEOM"] = geom
        else:
            subprocess_env["GEOM"] = ""
        subprocess_env["HDL"] = hdl
        command_line = " ".join([upostpro, datadir])
        time_init = time.time()
        with open(log, "a") as log_fic:
            subprocess.check_call(command_line, stdout=log_fic, stderr=log_fic, env=subprocess_env, shell=True)
        logger.info("Running time (in seconds): %s" % (time.time() - time_init))
