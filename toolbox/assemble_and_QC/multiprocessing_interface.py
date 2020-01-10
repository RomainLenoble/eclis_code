#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Multiprocessing interface for python 2 and python 3
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import multiprocessing
from functools import partial
from contextlib import contextmanager

from .logger import get_logger


@contextmanager
def poolcontext(*args, **kwargs):
    pool = multiprocessing.Pool(*args, **kwargs)
    yield pool
    pool.terminate()


def launch_several_processes(func, list_values, max_procs=1, fixed_options=dict()):
    logger = get_logger()
    with poolcontext(max_procs) as pool:
        results = pool.map(partial(func, **fixed_options), list_values, chunksize=1)
    logger.debug("Results from subprocess call: %s" % results)
    return results
