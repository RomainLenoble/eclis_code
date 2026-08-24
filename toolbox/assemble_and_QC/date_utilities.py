#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Tools used in assembling and quality control check related to dates
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import copy
import calendar
import datetime
import re

from toolbox.assemble_and_QC.logger import get_logger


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

date_formats = ["%Y", "%Y%m", "%Y%m%d", "%Y%m%d%H", "%Y%m%d%H%M", "%Y%m%d%H%M%S"]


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


class Date(object):
    def __init__(self, year=0, month=1, day=1, hour=0, minute=0, second=0, leap=True,
                 format="{year:4d}{month:2d}{day:2d} {hour:2d}:{minute:2d}:{second:2d}"):
        self.date = copy.deepcopy(self.find_correct_date(year=year, month=month, day=day, hour=hour, minute=minute,
                                                         second=second, leap=leap))
        self.leap = leap
        self.print_format = format

    def __str__(self, format=None):
        if format is None:
            return self.print_format.format(**self.date)
        else:
            return format.format(**self.date)

    def __copy__(self):
        return self.__class__.__call__(leap=self.leap, format=self.print_format, **copy.deepcopy(self.date))

    @staticmethod
    def find_correct_date(year=0, month=1, day=1, hour=0, minute=0, second=0, leap=True):
        test = False
        change = copy.deepcopy({"year": year, "month": month, "day": day, "hour": hour, "minute": minute, "second": second})
        while not test:
            if second > 59 or second < 0:
                minute += second // 60
                second = second % 60
            elif minute > 59 or minute < 0:
                hour += minute // 60
                minute = minute % 60
            elif hour > 23 or hour < 0:
                day += hour // 24
                hour = hour % 24
            elif month > 12 or month < 1:
                year += month // 12
                month = month % 12
                if month == 0:
                    month = 12
                    year -= 1
            elif month in [1, 3, 5, 7, 8, 10, 12] and day > 31:
                day -= 31
                month += 1
            elif month in [4, 6, 9, 11] and day > 30:
                day -= 30
                month += 1
            elif month in [2, ] and (not leap or not calendar.isleap(year)) and day > 28:
                day -= 28
                month += 1
            elif month in [2, ] and leap and calendar.isleap(year) and day > 29:
                day -= 29
                month += 1
            elif day < 1 and month in [1, 2, 4, 6, 8, 9, 11]:
                day += 31
                month -= 1
            elif day < 1 and month in [5, 7, 10, 12]:
                day += 30
                month -= 1
            elif day < 1 and month in [3, ] and (not leap or not calendar.isleap(year)):
                day += 28
                month -= 1
            elif day < 1 and leap and calendar.isleap(year):
                day += 29
                month -= 1
            else:
                test = True
            if not test and year == change["year"] and month == change["month"] and day == change["day"] and \
                    hour == change["hour"] and minute == change["minute"] and second == change["second"]:
                raise ValueError("Unable to find change to do for year=%s, month=%s, day=%s, hour=%s, minute=%s, second=%s"
                                 % (year, month, day, hour, minute, second))
        return dict(year=year, month=month, day=day, hour=hour, minute=minute, second=second)

    def add_interval(self, **kwargs):
        logger = get_logger()
        new_dict_date = copy.deepcopy(self.date)
        for interval_type in kwargs:
            if interval_type not in new_dict_date:
                logger.error("Could not deal with interval_type %s, must be among %s" %
                             (interval_type, str(list(new_dict_date))))
                raise ValueError("Could not deal with interval_type %s, must be among %s" %
                                 (interval_type, str(list(new_dict_date))))
            elif not isinstance(kwargs[interval_type], int):
                logger.error("Interval length must be an integer, not %s" % type(kwargs[interval_type]))
                raise TypeError("Interval length must be an integer, not %s" % type(kwargs[interval_type]))
            new_dict_date[interval_type] += kwargs[interval_type]
        return self.__class__.__call__(leap=self.leap, format=self.print_format, **new_dict_date)

    def __eq__(self, other):
        logger = get_logger()
        if other.leap != self.leap:
            logger.error("Could not compare dates with different leap management: self %s, other %s" %
                         (self.leap, other.leap))
            raise ValueError("Could not compare dates with different leap management: self %s, other %s" %
                             (self.leap, other.leap))
        return all([self.date[elt] == other.date[elt] for elt in self.date])

    def __gt__(self, other):
        return other < self

    def __ge__(self, other):
        return self == other or self > other

    def __le__(self, other):
        return self == other or self < other

    def __lt__(self, other):
        logger = get_logger()
        if other.leap != self.leap:
            logger.error("Could not compare dates with different leap management: self %s, other %s" %
                         (self.leap, other.leap))
            raise ValueError("Could not compare dates with different leap management: self %s, other %s" %
                             (self.leap, other.leap))
        if self.date["year"] < other.date["year"]:
            return True
        elif self.date["year"] == other.date["year"]:
            if self.date["month"] < other.date["month"]:
                return True
            elif self.date["month"] == other.date["month"]:
                if self.date["day"] < other.date["day"]:
                    return True
                elif self.date["day"] == other.date["day"]:
                    if self.date["hour"] < other.date["hour"]:
                        return True
                    elif self.date["hour"] == other.date["hour"]:
                        if self.date["minute"] < other.date["minute"]:
                            return True
                        elif self.date["minute"] == other.date["minute"]:
                            if self.date["second"] < other.date["second"]:
                                return True
                            else:
                                return False
                        else:
                            return False
                    else:
                        return False
                else:
                    return False
            else:
                return False
        else:
            return False

    @classmethod
    def from_datetime(cls, ref, leap=True):
        return cls(year=ref.year, month=ref.month, day=ref.day, hour=ref.hour, minute=ref.minute, second=ref.second,
                   leap=leap)

    @classmethod
    def from_string(cls, a_date, leap=True):
        logger = get_logger()
        if not re.compile(r"\d+").match(a_date):
            logger.error("The input string is not a date: %s" % a_date)
            raise ValueError("The input string is not a date: %s" % a_date)
        length = len(a_date)
        if length in [4, ]:
            pattern = r"(?P<year>\d{4})"
        elif length in [6, ]:
            pattern = r"(?P<year>\d{4})(?P<month>\d{2})"
        elif length in [8, ]:
            pattern = r"(?P<year>\d{4})(?P<month>\d{2})(?P<day>\d{2})"
        elif length in [10, ]:
            pattern = r"(?P<year>\d{4})(?P<month>\d{2})(?P<day>\d{2})(?P<hour>\d{2})"
        elif length in [12, ]:
            pattern = r"(?P<year>\d{4})(?P<month>\d{2})(?P<day>\d{2})(?P<hour>\d{2})(?P<minute>\d{2})"
        elif length in [14, ]:
            pattern = r"(?P<year>\d{4})(?P<month>\d{2})(?P<day>\d{2})(?P<hour>\d{2})(?P<minute>\d{2})(?P<second>\d{2})"
        else:
            logger.error("The entry date has a length of %d, can not handle it" % len(a_date))
            raise ValueError("The entry date has a length of %d, can not handle it" % len(a_date))
        regexp_match = re.compile(pattern).match(a_date)
        if regexp_match is None:
            logger.error("Date %s does not match regexp %s" % (a_date, pattern))
            raise ValueError("Date %s does not match regexp %s" % (a_date, pattern))
        else:
            regexp_match = copy.deepcopy(regexp_match.groupdict())
            for elt in regexp_match:
                regexp_match[elt] = int(regexp_match[elt])
            return cls(leap=leap, **regexp_match)

    @staticmethod
    def compute_interval(date_1, date_2, reverse=False):
        rep = dict(year=0, month=0, day=0, hour=0, minute=0, second=0)
        tmp = date_2.add_interval(**rep)

        check_months = False
        if date_1.date["year"] != tmp.date["year"]:
            rep["year"] = date_1.date["year"] - tmp.date["year"]
            tmp = date_2.add_interval(**rep)
            if tmp > date_1:
                rep["year"] -= 1
                check_months = True

        check_days = False
        if date_1.date["month"] != tmp.date["month"] or check_months:
            rep["month"] = date_1.date["month"] - tmp.date["month"]
            if check_months:
                rep["month"] += 12
            tmp = date_2.add_interval(**rep)
            if tmp > date_1:
                rep["month"] -= 1
                check_days = True

        check_hours = False
        if date_1.date["day"] != tmp.date["day"] or check_days:
            rep["day"] = date_1.date["day"] - tmp.date["day"]
            if check_days:
                if tmp.date["month"] in [1, 3, 5, 7, 8, 10, 12]:
                    rep["day"] += 31
                elif tmp.date["month"] in [4, 6, 9, 11]:
                    rep["day"] += 30
                elif tmp.date["month"] == 2 and tmp.leap and calendar.isleap(tmp.date["year"]):
                    rep["day"] += 29
                else:
                    rep["day"] += 28
            tmp = date_2.add_interval(**rep)
            if tmp > date_1:
                rep["day"] -= 1
                check_hours = True

        check_minutes = False
        if date_1.date["hour"] != tmp.date["hour"] or check_hours:
            rep["hour"] = date_1.date["hour"] - tmp.date["hour"]
            if check_hours:
                rep["hour"] += 24
            tmp = date_2.add_interval(**rep)
            if tmp > date_1:
                rep["hour"] -= 1
                check_minutes = True

        check_seconds = False
        if date_1.date["minute"] != tmp.date["minute"] or check_minutes:
            rep["minute"] = date_1.date["minute"] - tmp.date["minute"]
            if check_minutes:
                rep["minute"] += 60
            tmp = date_2.add_interval(**rep)
            if tmp > date_1:
                rep["minute"] -= 1
                check_seconds = True

        if date_1.date["second"] != tmp.date["second"] or check_seconds:
            rep["second"] = date_1.date["second"] - tmp.date["second"]
            if check_seconds:
                rep["second"] += 60
            tmp = date_2.add_interval(**rep)
            if tmp != date_1:
                raise ValueError("Could not obtain target date")
        if reverse:
            rep = {key: -val for (key, val) in rep.items()}
        return rep

    def __sub__(self, other):
        logger = get_logger()
        if other.leap != self.leap:
            logger.error("Could not compare dates with different leap management: self %s, other %s" %
                         (self.leap, other.leap))
            raise ValueError("Could not compare dates with different leap management: self %s, other %s" %
                             (self.leap, other.leap))
        if self == other:
            return dict()
        elif self > other:
            return self.compute_interval(self, other)
        else:
            return self.compute_interval(other, self, reverse=True)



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
    :param Date first_date: initial date
    :param Date last_date: final date
    :param six.string_types interval_type: unit of the interval to be considered (i.e. years, months, days...)
    :param int interval_duration: duration of the interval
    :param bool allow_less: Can the duration between the two dates be less than the interval duration or should it be
                            strictly equal?
    :param bool leap: Should the simulation consider leap years?
    :return bool: a boolean indicating whether the interval between the two dates is equal (or less if allowed) to the
                  interval's duration
    """
    logger = get_logger()
    logger.debug("Interval type considered %s" % interval_type)
    computed_last_date = first_date.add_interval(**{interval_type: interval_duration})
    return (computed_last_date == last_date) or (computed_last_date > last_date and allow_less)


def check_time_continuity(begins, ends, interval_type, interval_duration):
    """
    Check if time is continued among a list of files.
    :param list of Date begins: list of the begin date of the files
    :param list of Date ends: list of the end date of the files
    :return bool: boolean indicating if the files are time-continued
    """
    test = True
    i = 0
    while i < len(begins) - 1 and test:
        test = test and is_time_continue_between_files(first_date=ends[i], last_date=begins[i + 1],
                                                       interval_type=interval_type, interval_duration=interval_duration)
        i += 1
    return test


def is_time_continue_between_files(first_date, last_date, interval_type, interval_duration):
    """
    Check that two files represent time continuity
    :param Date first_date: first date of the second file
    :param Date last_date: last date of the first file
    :return bool: boolean indicating whether the two files are time-continued
    """
    logger = get_logger()
    if first_date > last_date:
        logger.error("The last date %s is before the first date %s"% (last_date, first_date))
        raise ValueError("The last date %s is before the first date %s" % (last_date, first_date))
    return is_interval_between_dates_ok(first_date=first_date, last_date=last_date, interval_type=interval_type,
                                        interval_duration=interval_duration, allow_less=True)
