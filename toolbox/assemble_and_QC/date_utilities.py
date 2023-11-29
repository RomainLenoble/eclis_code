#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Tools used in assembling and quality control check related to dates
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import datetime
import re

from toolbox.assemble_and_QC.logger import get_logger


# Dates format tools
date_formats = ["%Y", "%Y%m", "%Y%m%d", "%Y%m%d%H", "%Y%m%d%H%M", "%Y%m%d%H%M%S"]
nb_seconds = dict(day=3600*24, hour=3600, minute=60, second=1)
dates_precision = dict()
dates_precision["4"] = "year"
dates_precision["6"] = "month"
dates_precision["8"] = "day"
dates_precision["10"] = "hour"
dates_precision["12"] = "minute"
dates_precision["14"] = "second"
dates_shortcut = dict()
dates_shortcut["y"] = "year"
dates_shortcut["year"] = "year"
dates_shortcut["m"] = "month"
dates_shortcut["month"] = "month"
dates_shortcut["d"] = "day"
dates_shortcut["day"] = "day"
dates_shortcut["H"] = "hour"
dates_shortcut["hour"] = "hour"
dates_shortcut["M"] = "minute"
dates_shortcut["minute"] = "minute"
dates_shortcut["S"] = "second"
dates_shortcut["second"] = "second"

# Regexp used for max duration
# y -> year ; m -> month ; d -> day ; H -> hour ; M -> minute ; S -> second
max_duration_regexp = re.compile(r"(?P<duration>\d+)(?P<type>[ymdHMS]{1})")


def convert_string_to_date(a_date):
    """
    Convert a date from string to datetime
    :param six.string_types a_date: a string containing a date
    :return datetime.datetime: a datetime object corresponding to the date
    """
    logger = get_logger()
    if not re.compile(r"\d+").match(a_date):
        logger.error("The input string is not a date: %s" % a_date)
        raise ValueError("The input string is not a date: %s" % a_date)
    length = len(a_date)
    if length in [4, 6, 8, 10, 12, 14]:
        # The index of the date format is 0 for 4-digits date, 1 for 6-digits date...
        pattern = date_formats[(length - 4) // 2]
    else:
        logger.error("The entry date has a length of %d, can not handle it" % len(a_date))
        raise ValueError("The entry date has a length of %d, can not handle it" % len(a_date))
    new_date = datetime.datetime.strptime(a_date, pattern)
    return new_date


def convert_date_to_string(a_date, format_index):
    """
    Convert a datetime object into a string one
    :param datetime.datetime a_date: a datetime object
    :param int format_index: the index corresponding to the format of the string to be created
    :return six.string_types: a string object containing the date
    """
    rep = a_date.isoformat()
    rep = rep.replace("T", " ")
    rep = rep.replace(".", " ")
    rep = rep.replace("-", " ")
    rep = rep.replace(":", " ")
    rep = rep.split(" ")
    return "".join(rep[0:format_index + 1])


def find_max_duration(max_size, var, table):
    """
    Find the max duration for a variable and a table from split frequencies file
    :param six.string_types max_size: split frequencies file name
    :param six.string_types var: variable to be treated
    :param six.string_types table: table to be treated
    :return int or six.string_types: max duration and unit
    """
    logger = get_logger()
    logger.debug("Opening max size file %s" % max_size)
    with open(max_size) as f:
        content = [tuple([value for value in l.split(" ") if len(value) > 0]) for l in f.readlines()]
    logger.debug("Content found %s" % content)
    max_durations = list(set([l[2] for l in content if len(l) > 2 and l[0] == var and l[1] == table]))
    logger.debug("Max durations found %s (len %s)" %(max_durations, len(max_durations)))
    if len(max_durations) == 0:
        logger.error("Can not get max duration for var %s and table %s in %s" % (var, table, max_size))
        raise Exception("Can not get max duration for var %s and table %s in %s" % (var, table, max_size))
    elif len(max_durations) == 1:
        max_duration = max_durations[0]
        logger.debug("First max duration taken %s" % max_duration)
        match_regexp = max_duration_regexp.match(max_duration)
        logger.debug("Max duration regexp match %s" % match_regexp)
        if match_regexp:
            logger.debug("Match regexp groupdict: %s" % match_regexp.groupdict())
            duration = match_regexp.groupdict()["duration"]
            duration = int(duration)
            type = match_regexp.groupdict()["type"]
            type = dates_shortcut[type]
            return duration, type
        else:
            logger.error("Could not interpret max duration %s for var %s and table %s in %s" % (max_duration, var,
                                                                                                table, max_size))
            raise Exception("Could not interpret max duration %s for var %s and table %s in %s" % (max_duration, var,
                                                                                                   table, max_size))
    else:
        logger.error("Found several max duration for var %s and table %s in %s" % (var, table, max_size))
        raise Exception("Found several max duration for var %s and table %s in %s" % (var, table, max_size))


def is_interval_between_dates_ok(first_date, last_date, interval_type, interval_duration, allow_less=False):
    """
    Check that the interval between to dates is equal or less than the one specified.
    :param datetime.datetime first_date: initial date
    :param datetime.datetime last_date: final date
    :param six.string_types interval_type: unit of the interval to be considered (i.e. years, months, days...)
    :param int interval_duration: duration of the interval
    :param bool allow_less: Can the duration between the two dates be less than the interval duration or should it be
                            strictly equal?
    :return bool: a boolean indicating whether the interval between the two dates is equal (or less if allowed) to the
                  interval's duration
    """
    logger = get_logger()
    logger.debug("Interval type considered %s" % interval_type)
    if interval_type in ["year", "month"]:
        year = first_date.year
        month = first_date.month
        logger.debug("First date year and month %s %s" % (year, month))
        logger.debug("Interval duration and type %s %s" % (interval_duration, interval_type))
        if interval_type == "year":
            year += interval_duration
        else:
            month += interval_duration
            while month > 12:
                year += 1
                month -= 12
        logger.debug("First date + interval year and month %s %s" % (year, month))
        new_end_date = find_next_correct_date(year=year, month=month, day=first_date.day, hour=first_date.hour,
                                              minute=first_date.minute, second=first_date.second)
        logger.debug("New end date found %s" % new_end_date)
        if allow_less:
            return last_date <= new_end_date
        else:
            return last_date == new_end_date
    elif interval_type in ["day", "hour", "minute", "second"]:
        delta = last_date - first_date
        max_delta = datetime.timedelta(seconds=nb_seconds[interval_type] * interval_duration)
        if allow_less:
            return delta <= max_delta
        else:
            return delta == max_delta
    else:
        logger.error("Unknown duration type %s" % interval_type)
        raise ValueError("Unknown duration type %s" % interval_type)


def find_next_correct_date(year, month, day, hour, minute, second):
    """
    Giving year, month, day, hour, minute, second, find out which is the next existing date
    (if a date does not exist with the specified parameters) by shifting the parameters toward the future.
    :param int year: years of the date
    :param int month: months of the date
    :param int day: days of the date
    :param int hour: hours of the date
    :param int minute: minutes of the date
    :param int second: seconds of the date
    :return datetime.datetime: object corresponding to the next existing date
    """
    logger = get_logger()
    new_end_date = None
    offset = 0
    while new_end_date is None and day > 0:
        try:
            new_end_date = datetime.datetime(year=year, month=month, day=day, hour=hour, minute=minute, second=second)
        except ValueError:
            day -= 1
            offset += 1
    if day <= 0:
        logger.error("Could not find a correct date")
        raise ValueError("Could not find a correct date")
    if offset > 0:
        month += 1
        day = offset
        new_end_date = find_next_correct_date(year=year, month=month, day=day, hour=hour, minute=minute, second=second)
    return new_end_date


def is_time_continue_between_files(first_date, last_date):
    """
    Check that two files represent time continuity
    :param six.string_types first_date: first date of the second file
    :param six.string_types last_date: last date of the first file
    :return bool: boolean indicating whether the two files are time-continued
    """
    logger = get_logger()
    l_first = len(first_date)
    first_date = convert_string_to_date(first_date)
    last_date = convert_string_to_date(last_date)
    if first_date > last_date:
        logger.error("The last date %s is before the first date %s"% (last_date, first_date))
        raise ValueError("The last date %s is before the first date %s" % (last_date, first_date))
    if l_first == 4:
        return is_interval_between_dates_ok(first_date=first_date, last_date=last_date, interval_type="year",
                                            interval_duration=1, allow_less=True)
    elif l_first == 6:
        return is_interval_between_dates_ok(first_date=first_date, last_date=last_date, interval_type="month",
                                            interval_duration=1, allow_less=True)
    else:
        return is_interval_between_dates_ok(first_date=first_date, last_date=last_date, interval_type="day",
                                            interval_duration=1, allow_less=True)


def find_next_date(date, interval_type, interval_duration):
    """
    Find out which date corresponds to the addition of the input date and the interval
    :param six.string_types date: string object containing the initial date
    :param six.string_types interval_type: unit of the interval to be considered (i.e. years, months, days...)
    :param int interval_duration: duration of the interval to be considered
    :return datetime.datetime: object corresponding to the input date shifted by the interval
    """
    logger = get_logger()
    date_precision = str(len(date))
    if date_precision in dates_precision:
        date_precision = dates_precision[date_precision]
    else:
        logger.error("Unknown length %d for a date" % date_precision)
        raise ValueError("Unknown length %d for a date" % date_precision)
    date = convert_string_to_date(date)
    # Deal with time precision (must go back from one time unity)
    if date_precision in ["month"]:
        year = date.year
        month = date.month
        if month == 1:
            month = 12
            year -= 1
        else:
            month -= 1
        date = find_next_correct_date(year=year, month=month, day=date.day, hour=date.hour, minute=date.minute,
                                      second=date.second)
    elif date_precision in ["day", "hour", "minute", "second"]:
        date = date - datetime.timedelta(seconds=nb_seconds[date_precision])
    # Deal with duration
    if interval_type in ["year", "month"]:
        if interval_type == "year":
            return find_next_correct_date(year=date.year + interval_duration, month=date.month, day=date.day,
                                          hour=date.hour, minute=date.minute, second=date.second)
        else:
            year = date.year
            month = date.month
            month += interval_duration
            while month > 12:
                year += 1
                month -= 12
            return find_next_correct_date(year=year, month=month, day=date.day, hour=date.hour, minute=date.minute,
                                          second=date.second)
    elif interval_type in ["day", "hour", "minute", "second"]:
        return date + datetime.timedelta(seconds=nb_seconds[interval_type] * interval_duration)
    else:
        logger.error("Unknown duration type %s" % interval_type)
        raise ValueError("Unknown duration type %s" % interval_type)


def check_time_continuity(begins, ends):
    """
    Check if time is continued among a list of files.
    :param list of six.string_types begins: list of the begin date of the files
    :param list of six.string_types ends: list of the end date of the files
    :return bool: boolean indicating if the files are time-continued
    """
    test = True
    i = 0
    while i < len(begins) - 1 and test:
        test = test and is_time_continue_between_files(first_date=ends[i], last_date=begins[i + 1])
        i += 1
    return test
