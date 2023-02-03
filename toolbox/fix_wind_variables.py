#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script to launch assemble and QC.
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import argparse
import xarray as xr
import numpy as np
import six

parser = argparse.ArgumentParser()
parser.add_argument("input_files", nargs="+", help="Input files")
parser.add_argument("--variable1", required=True, help="First variable to consider (ua or sfcWind)")
parser.add_argument("--variable2", default=None, help="Second variable to consider (if first is ua)")
parser.add_argument("--weight_file", required=True, help="Weight file")
args = parser.parse_args()
if isinstance(args.variable2, six.string_types) and len(args.variable2) == 0:
	args.variable2 = None

with xr.open_dataset(args.weight_file) as weight_fic:
	coefu = weight_fic.variables["coefu"].data
	print("coefu", coefu[23, 235])
	coefv = weight_fic.variables["coefv"].data
	print("coefv", coefv[23, 235])
	coefspeed = weight_fic.variables["coefsfcWind"].data
	print("coefspeed", coefspeed[23, 235])
# coefuv = np.sqrt(np.multiply(coefu, coefu)+np.multiply(coefv, coefv))


for input_file in args.input_files:
	tmp_input_file = input_file + ".tmp.nc"
	if args.variable2 is None:  # Case sfcWind
		with xr.open_dataset(input_file) as input_fic:
			print(input_fic.variables[args.variable1].dims)
			print(input_fic.variables[args.variable1].data[0,23,235])
			input_fic.variables[args.variable1].data[None, :, :] = input_fic.variables[args.variable1].data[None, :, :] * coefspeed
			print(input_fic.variables[args.variable1].data[0, 23, 235])
		input_fic.to_netcdf(tmp_input_file)
	else:
		input_file_2 = input_file.replace(args.variable1, args.variable2)
		tmp_input_file_2 = input_file_2 + ".tmp.nc"
		with xr.open_dataset(input_file) as input_fic:
			with xr.open_dataset(input_file_2) as input_fic_2:
				print(input_fic.variables[args.variable1].dims)
				print(input_fic_2.variables[args.variable2].dims)
				data1 = input_fic.variables[args.variable1].data
				data2 = input_fic_2.variables[args.variable2].data
				if len(input_fic.variables[args.variable1].dims) == 3:
					print(data1[0, 23, 235])
					print(data2[0, 23, 235])
					data1[None, :, :] = input_fic.variables[args.variable1].data[None, :, :] * coefu + \
					                    input_fic_2.variables[args.variable2].data[None, :, :] * coefv
					data2[None, :, :] = -input_fic.variables[args.variable1].data[None, :, :] * coefv + \
					                    input_fic_2.variables[args.variable2].data[None, :, :] * coefu
					print(data1[0, 23, 235])
					print(data2[0, 23, 235])
				elif len(input_fic.variables[args.variable1].dims) == 4:
					print(data1[0, 2, 23, 235])
					print(data2[0, 2, 23, 235])
					data1[None, None, :, :] = input_fic.variables[args.variable1].data[None, None, :, :] * coefu + \
					                          input_fic_2.variables[args.variable2].data[None, None, :, :] * coefv
					data2[None, None, :, :] = -input_fic.variables[args.variable1].data[None, None, :, :] * coefv + \
					                          input_fic_2.variables[args.variable2].data[None, None, :, :] * coefu
					print(data1[0, 2, 23, 235])
					print(data2[0, 2, 23, 235])
				input_fic.variables[args.variable1].data = data1
				input_fic_2.variables[args.variable2].data = data2
				input_fic.to_netcdf(tmp_input_file)
				input_fic_2.to_netcdf(tmp_input_file_2)

