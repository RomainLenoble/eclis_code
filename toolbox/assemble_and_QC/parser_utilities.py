#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Parser utilities for assemble_and_QC
"""

from __future__ import unicode_literals, print_function, absolute_import, division


import six
import argparse


class CustomedArgumentParser(argparse.ArgumentParser):

    def __init__(self, **kwargs):
        self.conf_dict = kwargs.pop("conf_dict")
        super(CustomedArgumentParser, self).__init__(**kwargs)

    def add_argument(self, *args, **kwargs):
        dest = kwargs.get("dest")
        if dest in self.conf_dict:
            kwargs["default"] = self.conf_dict[dest]["value"]
        super(CustomedArgumentParser, self).add_argument("--{}".format(dest), *args, **kwargs)


def reformat_time_limit(time_limit):
    if isinstance(time_limit, six.string_types):
        if ":" in time_limit:
            time_limit = time_limit.split(":")
            # Build JJ:HH:MM:SS
            for i in range(4 - len(time_limit)):
                time_limit.insert(0, "00")
            # Convert into minutes
            time_limit = (int(time_limit[0] * 24) + int(time_limit[1])) * 60 + int(time_limit[2])
        else:
            time_limit = int(time_limit)
    if not isinstance(time_limit, int):
        raise argparse.ArgumentTypeError("Time limit should be an integer or a string [JJ:]HH:MM:SS.")
    return time_limit


def check_bool(value):
    if isinstance(value, bool):
        return value
    elif isinstance(value, (six.string_types, int)):
        if value in ["", "0", "no", "none", "None", "False", "false", 0]:
            return False
        elif value in ["1", "yes", "True", "true", 1]:
            return True
        else:
            try:
                return bool(value)
            except ValueError:
                raise argparse.ArgumentTypeError("%s is not a boolean" % value)
    else:
        raise TypeError("Unexpected case")


def check_int(value):
    if isinstance(value, int):
        return value
    elif isinstance(value, six.string_types) and value in ["none", "None", ""]:
        return None
    else:
        try:
            value = int(value)
            return value
        except ValueError:
            raise argparse.ArgumentTypeError("%s is not an integer" % value)


class CheckIntAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if values is not None:
            setattr(namespace, self.dest, values)
        else:
            setattr(namespace, self.dest, self.default)


def check_none_or_other(value):
    if value is None or value in ["", "none", "None"]:
        return None
    elif isinstance(value, six.string_types):
        return value.strip()
    else:
        return str(value).strip()


def format_string(a_dict):

    def change_string(a_value):
        if isinstance(a_value, six.string_types):
            return "'%s'" % a_value
        if isinstance(a_value, (str, tuple, set, dict, int)):
            return str(a_value)
        else:
            return a_value

    for (key, value) in a_dict.items():
        a_dict[key] = change_string(value)
    return a_dict
