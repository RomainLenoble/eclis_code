#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Basic tools used in assembling and quality control check
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import collections
import glob
import os
import re

import six


def value2string(value):
    if isinstance(value, six.string_types):
        return value
    else:
        if isinstance(value, (list, tuple)):
            new_value = [value2string(c) for c in value]
            if isinstance(value, tuple):
                new_value = tuple(new_value)
        elif isinstance(value, (dict, collections.OrderedDict)):
            new_value = collections.OrderedDict()
            for (key, val) in value.items():
                new_value[value2string(key)] = value2string(val)
        else:
            new_value = value
        return str(new_value)


def glob_re_regexp(pattern, input_dir=None):
    compiled_pattern = re.compile(pattern)
    if input_dir is None:
        obj_list = glob.glob(r"*")
    else:
        obj_list = glob.glob(os.sep.join([input_dir, r"*"]))
    obj_list = [f for f in obj_list if compiled_pattern.match(os.path.basename(f)) is not None]
    return obj_list
