#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Parser utilities for assemble_and_QC
"""

from __future__ import unicode_literals, print_function, absolute_import, division


import six
import argparse
import shutil
import os
import re
import sys

from toolbox.assemble_and_QC.utilities import value2string


class CustomedArgumentGroup(argparse._ArgumentGroup):

    def __init__(self, container, title=None, description=None, **kwargs):
        self.conf_dict = container.conf_dict
        self.container = container
        super(CustomedArgumentGroup, self).__init__(container, title=title, description=description, **kwargs)

    def add_argument(self, *args, **kwargs):
        hide = kwargs.pop("hide", False)
        skip_conf_value = kwargs.pop("skip_conf_value", False)
        if hide and not self.container.add_verbose:
            kwargs["help"] = argparse.SUPPRESS
        if "dest" in kwargs:
            dest = kwargs.get("dest")
            if dest in self.conf_dict and self.conf_dict[dest] is not None and not \
                    ("default" in kwargs and skip_conf_value):
                if "type" in kwargs:
                    self.conf_dict[dest] = kwargs["type"].__call__(self.conf_dict[dest])
                kwargs["default"] = self.conf_dict[dest]
            super(CustomedArgumentGroup, self).add_argument("--{}".format(dest), *args, **kwargs)
        else:
            super(CustomedArgumentGroup, self).add_argument(*args, **kwargs)


class CustomedDictArgumentParser(argparse.ArgumentParser):

    def __init__(self, **kwargs):
        self.conf_dict = kwargs.pop("conf_dict", dict())
        self.allow_print_help = kwargs.pop("allow_print_help", True)
        self.add_verbose = True
        kwargs["formatter_class"] = argparse.ArgumentDefaultsHelpFormatter
        super(CustomedDictArgumentParser, self).__init__(**kwargs)

    def add_argument(self, *args, **kwargs):
        hide = kwargs.pop("hide", False)
        skip_conf_value = kwargs.pop("skip_conf_value", False)
        if hide and not self.add_verbose:
            kwargs["help"] = argparse.SUPPRESS
        if "dest" in kwargs:
            dest = kwargs.get("dest")
            if dest in self.conf_dict and self.conf_dict[dest] is not None and not \
                    ("default" in kwargs and skip_conf_value):
                if "type" in kwargs:
                    self.conf_dict[dest] = kwargs["type"].__call__(self.conf_dict[dest])
                kwargs["default"] = self.conf_dict[dest]
            super(CustomedDictArgumentParser, self).add_argument("--{}".format(dest), *args, **kwargs)
        else:
            super(CustomedDictArgumentParser, self).add_argument(*args, **kwargs)

    def add_argument_group(self, *args, **kwargs):
        group = CustomedArgumentGroup(self, *args, **kwargs)
        self._action_groups.append(group)
        return group

    def _print_message(self, message, file=None):
        if self.allow_print_help:
            super(CustomedDictArgumentParser, self)._print_message(message=message, file=file)

    def parse_known_args(self, args=None, namespace=None):
        if args is None:
            # args default to the system args
            args = sys.argv[1:]
        else:
            # make sure that args are mutable
            args = list(args)
        args = [value2string(a) for a in args]
        if self.allow_print_help:
            return super(CustomedDictArgumentParser, self).parse_known_args(args=args, namespace=namespace)
        else:
            args = [elt for elt in args if elt not in ["--help", "-h"]]
            if "-x" not in args and "-v" not in args and "--verbose" not in args:
                self.add_verbose = False
            try:
                return super(CustomedDictArgumentParser, self).parse_known_args(args=args, namespace=namespace)
            except:
                return False, None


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
    if isinstance(value, (six.string_types, int)):
        if value in ["", "0", "no", "none", "None", "False", "false", 0]:
            return False
        elif value in ["1", "yes", "True", "true", 1]:
            return True
        else:
            try:
                return bool(value)
            except ValueError:
                raise argparse.ArgumentTypeError("%s is not a boolean" % value)
    elif isinstance(value, bool):
        return value
    else:
        raise argparse.ArgumentTypeError("Unexpected case")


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
        elif isinstance(a_value, (list, tuple, set, dict)):
            return str(a_value)
        else:
            return a_value

    for (key, value) in a_dict.items():
        a_dict[key] = change_string(value)
    return a_dict


def plugins_management(plugins_dir, prefix="PLUGIN_POSTPRO_", plugins_list=list(), from_scratch=True):
    sections = ["PRE_INSTALL", "INSTALL", "POST_INSTALL", "INIT", "GET", "PUT1", "PRE_CONCATENATE", "CONCATENATE",
                "POST_CONCATENATE", "QC", "PUT2"]
    if not os.path.exists(plugins_dir):
        os.makedirs(plugins_dir)
    mtool_default_plugins_dir = os.sep.join([os.path.dirname(__file__), "..", "..", "mtoolrc_python", "postprocessing"])
    for section in sections:
        source_plugin = os.sep.join([mtool_default_plugins_dir, "POSTPRO_" + section])
        target_plugin = os.sep.join([plugins_dir, "POSTPRO_" + section])
        if not os.path.exists(target_plugin):
            shutil.copy2(source_plugin, target_plugin)
        elif from_scratch:
            os.remove(target_plugin)
            shutil.copy2(source_plugin, target_plugin)
    plugins_expanded_list = list()
    for plugin in plugins_list:
        if os.path.isfile(os.sep.join([os.getcwd(), plugin])):
            plugin = os.sep.join([os.getcwd(), plugin])
        elif os.path.isfile(os.sep.join([plugins_dir, plugin])):
            plugin = os.sep.join([plugins_dir, plugin])
        elif os.path.isfile(os.sep.join([os.path.dirname(__file__), "..", "..", "plugins", "postprocessing"])):
            plugin = os.sep.join([os.path.dirname(__file__), "..", "..", "plugins", "postprocessing"])
        if not os.path.isfile(plugin):
            print("Skip plugin %s, does not exist" % plugin)
        else:
            plugins_expanded_list.append(plugin)
            with open(plugin, "r") as fic:
                content = fic.read()
            iter_sections_title = list(re.finditer(r"(?P<all>\[\s*(?P<title>{}\w+)\s*\])".format(prefix), content))
            list_titles = list()
            list_elts = list()
            for elt in iter_sections_title:
                title = elt.groupdict()["title"]
                elt = elt.groupdict()["all"]
                list_titles.append(title)
                content = content.split(elt)
                if len(list_titles) > 1:
                    list_elts.append(content[0])
                content = content[1]
            list_elts.append(content)
            for (elt, elt_content) in zip(list_titles, list_elts):
                with open(os.sep.join([plugins_dir, elt.replace("PLUGIN_", "")]), "a") as fic:
                    fic.write(elt_content)
    return plugins_expanded_list


def format_list(input_elt):
    if isinstance(input_elt, six.string_types):
        return [input_elt, ]
    else:
        # Should be a list
        rep = list()
        for elt in input_elt:
            rep.extend(format_list(elt))
        return rep
