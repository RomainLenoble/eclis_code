#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Fix spaces in various attributes:
- parent_experiment_id
- parent_activity_id
"""


from __future__ import unicode_literals, print_function, absolute_import, division


import argparse
from netCDF4 import Dataset as ncf
import multiprocessing
import glob
import os


parser = argparse.ArgumentParser()
parser.add_argument("-d", "--directory", required=True, help="Directory in which files are")
parser.add_argument("-p", "--pattern", required=True, help="Patterns of the files to be treated")
parser.add_argument("-m", "--maxprocs", default=40, type=int, help="Max number of parallel processes")

args = parser.parse_args()

attributes_to_correct = ["parent_experiment_id", "parent_activity_id"]


def correct_arguments(filename):
    f = ncf(filename, 'r+')
    for att in sorted(list(set(attributes_to_correct) & set(f.ncattrs()))):
        val = f.getncattr(att)
        val = "".join(val.split(" "))
        f.setncattr(att, val)
        print("Correct %s into %s in file %s" % (att, val, filename))
    f.close()
    return True


files_to_treat = glob.glob(os.sep.join([args.directory, args.pattern]))

with multiprocessing.Pool(args.maxprocs) as p:
    print(p.map(correct_arguments, files_to_treat))
