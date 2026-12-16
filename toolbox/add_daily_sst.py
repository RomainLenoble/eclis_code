#!/usr/bin/env python3
"""
add_daily_sst.py

Add daily ERA5 SST records to a SURFEX PREP restart file (FA/LFI), for the
SURFEX option NAM_SEAFLUXn: CINTERPOL_SST='READAY', NSST_NDAYS=<ndays>
(see IAL worktree dev-sst, .notes/handoff-dev-sst.md).

Convention (from dev-sst)
    - one record per day, named 'SFX.SST_YYYYMMDD' (same prefix/format/geometry as the
      existing 'SFX.SST' record, unit K);
    - value = daily mean of the 24 hourly ERA5 fields (constant over the day);
    - window = ndays consecutive days from the run start date, covering run days + 1
      (ALEX: 20200928 .. 20201005 = 8 records, NSST_NDAYS=8);
    - land points must still hold a valid K value (SURFEX only reads its sea points, but a
      coastal sea point may fall on an ERA5 land cell): ERA5 land is filled with the nearest
      sea value before regridding, and any remaining invalid point is set to the existing
      'SFX.SST' value of the PREP file.
    - every new record is also registered in the SURFEX field index (_FBUF_*), which the AROME
      I/O layer needs (same mechanism as surfex_emission_records.py, copied next to this script).

Input ERA5 files: <sst_dir>/[YYYY/MM/[raw_sst/]]era5_sst_YYYYMMDD.grib (24 hourly 'sst' messages, rotated_ll).

Usage
    add_daily_sst.py PREP.fa --start 20200928 --ndays 8 [--sst-dir DIR] [--out OUT.fa]
                     [--interp nearest|linear] [--smooth-km KM] [--check]
Without --out the PREP file is modified in place.
"""
import argparse
import datetime as dt
import os
import shutil
import sys

import numpy as np
import epygram

epygram.init_env()

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import surfex_emission_records as ser  # noqa: E402  (index helpers, LFI access; same dir)

DEFAULT_SST_DIR = '/home/lenobler/Data/05_alex_sst'
FILE_PATTERN = 'era5_sst_{date:%Y%m%d}.grib'


def sst_path(sst_dir, d):
    """First existing of <sst_dir>/YYYY/MM/raw_sst/, <sst_dir>/YYYY/MM/, <sst_dir>/ + era5_sst_YYYYMMDD.grib
    (shared forcing layout, month layout, flat layout). If none exists, the flat path is returned."""
    name = FILE_PATTERN.format(date=d)
    ym = os.path.join(sst_dir, '%04d' % d.year, '%02d' % d.month)
    for p in (os.path.join(ym, 'raw_sst', name), os.path.join(ym, name)):
        if os.path.exists(p):
            return p
    return os.path.join(sst_dir, name)


SST_MIN, SST_MAX = 250., 340.  # K, sanity range for a valid sea-surface temperature


def fill_nearest(data):
    """Fill masked (land) points of a 2D masked array with the value of the nearest sea point."""
    mask = np.ma.getmaskarray(data)
    if not mask.any():
        return np.asarray(data)
    if mask.all():
        raise RuntimeError('ERA5 field is entirely masked')
    from scipy import ndimage
    idx = ndimage.distance_transform_edt(mask, return_distances=False, return_indices=True)
    return np.asarray(data.filled(0.))[tuple(idx)]


def daily_mean(grib_path, day):
    """Return (template_field, mean_data) for the 24 hourly fields of an ERA5 SST file, land filled.

    The validity date of every message is checked against `day`: the 24 messages must be the
    hours 00..23 of that day (not only the file name)."""
    r = epygram.open(grib_path, 'r')
    try:
        fields = r.readfields({'shortName': 'sst'})
    finally:
        r.close()
    if len(fields) != 24:
        raise RuntimeError('%s has %d fields (expected 24)' % (grib_path, len(fields)))
    valid = sorted(f.validity.get() for f in fields)
    expected = [day.replace(hour=h, minute=0, second=0, microsecond=0) for h in range(24)]
    if valid != expected:
        raise RuntimeError('%s: validity dates %s .. %s do not match the expected day %s (hours 0-23)'
                           % (grib_path, valid[0], valid[-1], day.date()))
    stack = np.ma.stack([f.getdata() for f in fields])
    # a point is sea if it is valid in all hours (the ERA5 mask is constant in time)
    mean = np.ma.mean(stack, axis=0)
    return fields[0], fill_nearest(mean)


def restart_date(path):
    """Best effort: date (datetime) stored in the SURFEX restart (SFX.DTCUR* records), else None."""
    r = ser._open(path, 'r')
    try:
        names = sorted(n for n in ser._names(r) if n.startswith(ser.PREFIX + 'DTCUR'))
        vals = {n: ser.read_record(r, n).tolist() for n in names}
    finally:
        r.close()
    for n, v in vals.items():
        if len(v) >= 3 and 1900 <= v[0] <= 2300 and 1 <= v[1] <= 12 and 1 <= v[2] <= 31:
            return dt.datetime(v[0], v[1], v[2])
    # records may hold the date in separate scalar records (YEAR/MONTH/DAY)
    def one(key):
        for n, v in vals.items():
            if key in n.upper() and len(v) == 1:
                return v[0]
    y, m, d = one('YEAR'), one('MONTH'), one('DAY')
    if None not in (y, m, d):
        return dt.datetime(y, m, d)
    print('WARNING: could not read the restart date; DTCUR records: %s' % vals)
    return None


def sea_weight(pgd_path, shape):
    """Sea fraction (0-1) of the SURFEX grid, from SFX.FRAC_SEA of the PGD file (fill values -> 0)."""
    pgd = epygram.open(pgd_path, 'r')
    frac = np.ma.filled(pgd.readfield('SFX.FRAC_SEA').getdata(), 0.)
    pgd.close()
    if frac.shape != tuple(shape):
        sys.exit('FRAC_SEA shape %s != SST shape %s (wrong PGD file?)' % (frac.shape, tuple(shape)))
    frac = np.where(np.isfinite(frac) & (frac >= 0) & (frac <= 1), frac, 0.)
    if not (frac > 0).any():
        sys.exit('no sea point in SFX.FRAC_SEA of %s' % pgd_path)
    return frac


def smooth(data, sigma_pts, weight=None):
    """Gaussian smoothing (sigma in grid points) of a 2D field, edges extended.

    With a weight field (sea fraction) the smoothing is normalised: only sea points contribute,
    gaussian(w*data) / gaussian(w), so land values never leak into the coastal sea points."""
    if sigma_pts <= 0:
        return data
    from scipy import ndimage
    if weight is None:
        return ndimage.gaussian_filter(data, sigma=sigma_pts, mode='nearest')
    num = ndimage.gaussian_filter(weight * data, sigma=sigma_pts, mode='nearest')
    den = ndimage.gaussian_filter(weight, sigma=sigma_pts, mode='nearest')
    ok = den > 1e-6
    return np.where(ok, num / np.where(ok, den, 1.), data)


def sst_record_name(day):
    return 'SST_%04d%02d%02d' % (day.year, day.month, day.day)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('prep', help='SURFEX PREP restart file (FA/LFI)')
    ap.add_argument('--start', required=True, help='first day, YYYYMMDD (date of the run start)')
    ap.add_argument('--ndays', type=int, required=True, help='NSST_NDAYS (run days + 1)')
    ap.add_argument('--pgd', help='SURFEX PGD file holding SFX.FRAC_SEA: makes --smooth-km mask-aware '
                    '(required with --smooth-km > 0)')
    ap.add_argument('--sst-dir', default=DEFAULT_SST_DIR)
    ap.add_argument('--out', help='output file (copy of PREP); default: modify PREP in place')
    ap.add_argument('--interp', default='linear', choices=['nearest', 'linear'],
                    help="horizontal interpolation ERA5 -> SURFEX grid (default: linear)")
    ap.add_argument('--smooth-km', type=float, default=0.,
                    help="Gaussian smoothing (sigma in km) applied after regridding, to soften the ERA5 "
                         "grid cells; 0 = none (default). ERA5 here is ~22 km: try 10-20.")
    ap.add_argument('--no-date-check', action='store_true',
                    help="do not abort if the restart date differs from --start")
    ap.add_argument('--check', action='store_true', help='only list the SST_* records and index entries')
    args = ap.parse_args()

    path = args.prep
    if args.check:
        r = epygram.open(path, 'r', fmt='LFI')
        names = sorted(n for n in ser._names(r) if n.startswith(ser.PREFIX + 'SST'))
        idx = [e for e in ser.read_index(r) if e['name'].startswith('SST')]
        r.close()
        print('records:', names)
        print('index  :', idx)
        return

    if args.out:
        shutil.copy(path, args.out)
        path = args.out

    start = dt.datetime.strptime(args.start, '%Y%m%d')
    days = [start + dt.timedelta(days=i) for i in range(args.ndays)]
    for d in days:
        p = sst_path(args.sst_dir, d)
        if not os.path.exists(p):
            sys.exit('missing ERA5 file: %s' % p)

    # --- the window must start at the date of the restart (SURFEX counts days from DTCUR)
    rdate = restart_date(path)
    if rdate is not None:
        print('restart date: %s, window starts %s' % (rdate.date(), start.date()))
        if rdate != start and not args.no_date_check:
            sys.exit('restart date %s != --start %s (use --no-date-check to override)' % (rdate.date(), start.date()))

    # --- template: the existing SFX.SST record gives geometry, fill values and field layout
    prep = epygram.open(path, 'r')
    f_sst = prep.readfield('SFX.SST')
    prep.close()
    sst_ref = np.ma.filled(f_sst.getdata(), np.nan)
    print('template SFX.SST: %s, range %.2f-%.2f K' % (f_sst.geometry.dimensions,
                                                       np.nanmin(sst_ref), np.nanmax(sst_ref)))

    # --- smoothing length in target grid points
    sigma_pts = 0.
    wsea = None
    if args.smooth_km > 0:
        dx = f_sst.geometry.grid.get('X_resolution')
        if not dx:
            sys.exit('cannot get the grid resolution of the SURFEX geometry for --smooth-km')
        sigma_pts = args.smooth_km * 1000. / dx
        if not args.pgd:
            sys.exit('--smooth-km needs --pgd (PGD file with SFX.FRAC_SEA) for a sea-only smoothing')
        wsea = sea_weight(args.pgd, sst_ref.shape)
        print('smoothing: sigma = %.1f km = %.1f grid points (dx = %.0f m)' % (args.smooth_km, sigma_pts, dx))

    # --- compute the daily fields and write each record as soon as it is named
    w = epygram.open(path, 'a')
    for d in days:
        p = sst_path(args.sst_dir, d)
        src, mean = daily_mean(p, d)
        src.setdata(mean)
        f_new = f_sst.copy()
        f_new.setdata(src.extract_subdomain(f_sst.geometry, interpolation=args.interp).getdata())
        data = np.ma.filled(f_new.getdata(), np.nan)
        bad = ~np.isfinite(data) | (data < SST_MIN) | (data > SST_MAX)
        # last resort: keep the restart's own SST there
        data = np.where(bad, sst_ref, data)
        data = smooth(data, sigma_pts, wsea)
        if not np.all(np.isfinite(data)):
            raise RuntimeError('%s: invalid SST remains after filling' % d.date())
        f_new.setdata(data)
        # NB: Field.copy() shares the fid dict between all copies (and f_sst): the name must be
        # set and the field written right away, before the next copy renames it.
        f_new.fid['FA'] = ser.PREFIX + sst_record_name(d)
        w.writefield(f_new)
        print('%s: mean %.2f K, %d points replaced by SFX.SST' % (d.date(), data.mean(), bad.sum()))

    w.close()

    # --- register the records in the SURFEX field index

    LF = ser._lfi4py()
    r = ser._open(path, 'a')
    try:
        existing = ser._names(r)
        entries = ser.read_index(r)
        ref = [e for e in entries if e['name'] == 'SST']
        # same type/mask/dims as the existing SST entry; fall back to a full-grid 1D field
        if ref:
            t, mask, d1, d2 = ref[0]['type'], ref[0]['mask'], ref[0]['d1'], ref[0]['d2']
        else:
            print("WARNING: no 'SST' entry in the field index, using X1/FULL")
            d1 = [e['d1'] for e in entries if e['type'] == 'X1' and e['mask'] == 'FULL'][0]
            t, mask, d2 = 'X1', 'FULL', -1
        new_names = [sst_record_name(d) for d in days]
        entries = [e for e in entries if e['name'] not in new_names]
        for n in new_names:
            entries.append(dict(name=n, type=t, mask=mask, d1=d1, d2=d2))
        ser.write_index(r, LF, entries, existing)
    finally:
        r.close()

    print('written to', path)
    r = epygram.open(path, 'r', fmt='LFI')
    names = ser._names(r)
    r.close()
    missing = [ser.PREFIX + sst_record_name(d) for d in days if ser.PREFIX + sst_record_name(d) not in names]
    if missing:
        sys.exit('records missing after write: %s' % missing)
    print('OK: %d records %s .. %s' % (len(days), sst_record_name(days[0]), sst_record_name(days[-1])))


if __name__ == '__main__':
    main()
