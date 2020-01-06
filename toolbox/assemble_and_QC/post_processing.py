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


def perform_post_processing(upostpro, datadir, expid, listings, maxproc, sji, log):
    print("User defined post-processing (after ncrcat):", upostpro)
    if upostpro is not None:
        subprocess_env = copy.deepcopy(os.environ)
        subprocess_env["EXPID"] = expid
        subprocess_env["DATADIR"] = datadir
        subprocess_env["LISTINGS"] = listings
        subprocess_env["maxproc"] = str(maxproc)
        subprocess_env["sji"] = sji
        command_line = " ".join([upostpro, datadir])
        time_init = time.time()
        with open(log, "a") as log_fic:
            subprocess.call(command_line, stdout=log_fic, stderr=log_fic, env=subprocess_env, shell=True)
        print("Running time (in seconds):", time.time() - time_init)
