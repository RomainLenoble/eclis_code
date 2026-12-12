#!/usr/bin/env python3
"""
get_era5_sst_days.py

Download ERA5 hourly SST (single levels, sea_surface_temperature) from the CDS, one GRIB file per
day with the 24 hourly fields:  <outdir>/YYYY/MM/era5_sst_YYYYMMDD.grib
(the input expected by add_daily_sst.py / plugin sst_restart). Days already present are skipped.

Usage
    get_era5_sst_days.py START NDAYS OUTDIR [--area N/W/S/E] [--grid G/G] [--rotation LAT/LON]
    START = YYYYMMDD or YYYY-MM-DD.
    Same conventions as ERA5_interpole_to_arome/download_era5_sst.sh (MARS version, param 34, 24 hourly
    fields per day, same area), but through the CDS. --area / --grid / --rotation default to the values
    of get_era5/retrieve_days.py (AREA, GRID, no rotation) so that SST and LBC share the same grid;
    ERA5_SST_AREA / ERA5_SST_ROTATION / ERA5_SST_GRID override the defaults.
    NB: whether the CDS honours the rotation (-43.8/4.8) is not confirmed (see toolbox-32).

Needs cdsapi (~/.cdsapirc) and grib_copy (eccodes) in the PATH. On Belenos use the conda env `cds`
(python 3.12).
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta

import cdsapi


def parse_day(s):
    return datetime.strptime(s.replace('-', ''), '%Y%m%d')


def day_path(outdir, d):
    return os.path.join(outdir, d.strftime('%Y'), d.strftime('%m'), 'era5_sst_%s.grib' % d.strftime('%Y%m%d'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('start')
    ap.add_argument('ndays', type=int)
    ap.add_argument('outdir')
    ap.add_argument('--area', default=os.environ.get('ERA5_SST_AREA') or '8.5/-10.3/-8.2/10.5', help='N/W/S/E')
    ap.add_argument('--rotation', default=os.environ.get('ERA5_SST_ROTATION') or None, help='lat/lon of the south pole, e.g. -43.8/4.8')
    ap.add_argument('--grid', default=os.environ.get('ERA5_SST_GRID') or '0.28125/0.28125')
    args = ap.parse_args()
    area = [float(x) for x in args.area.split('/')]
    grid = [float(x) for x in args.grid.split('/')]

    os.makedirs(args.outdir, exist_ok=True)
    days = [parse_day(args.start) + timedelta(days=i) for i in range(args.ndays)]
    todo = []
    for d in days:
        p = day_path(args.outdir, d)
        if not (os.path.exists(p) and os.path.getsize(p) > 0):
            todo.append(d)
    if not todo:
        print('all %d days already present in %s' % (len(days), args.outdir))
        return
    print('downloading %d days (%s .. %s)' % (len(todo), todo[0].date(), todo[-1].date()))

    # one request for the missing days (a few MB), then split per day
    request = {
        'product_type': 'reanalysis',
        'variable': 'sea_surface_temperature',
        'year': sorted({d.strftime('%Y') for d in todo}),
        'month': sorted({d.strftime('%m') for d in todo}),
        'day': sorted({d.strftime('%d') for d in todo}),
        'time': ['%02d:00' % h for h in range(24)],
        'area': area, 'grid': grid, 'data_format': 'grib',
    }
    if args.rotation:
        request['rotation'] = [float(x) for x in args.rotation.split('/')]
    tmpdir = tempfile.mkdtemp(prefix='era5sst_', dir=args.outdir)
    try:
        big = os.path.join(tmpdir, 'sst.grib')
        cdsapi.Client(retry_max=int(os.environ.get('ERA5_CDS_RETRY_MAX', 10))).retrieve('reanalysis-era5-single-levels', request, big)
        for d in todo:
            tmp = os.path.join(tmpdir, d.strftime('%Y%m%d'))
            subprocess.run(['grib_copy', '-w', 'dataDate=%s' % d.strftime('%Y%m%d'), big, tmp], check=True)
            n = int(subprocess.check_output('grib_count %s' % tmp, shell=True).split()[0])
            if n != 24:
                sys.exit('%s: %d fields (expected 24)' % (d.date(), n))
            dest = day_path(args.outdir, d)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.move(tmp, dest)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == '__main__':
    main()
