#!/usr/bin/env python3
"""
clip_negative_fa.py

Set to zero the negative values of the selected fields of an FA file (atmospheric restart),
in place by default. Fields are selected by a regular expression matched on the whole FA name
(re.fullmatch); the default selects the aerosol mixing ratios of the AROME restart
(S001DUST1 ... S060BC2: DUST1-3, SEASALT1-3, SULF, OM1-2, BC1-2).

For each field with negative points, prints the field name, the minimum before clipping and the
number of points modified (E zone included: the fields are clipped over the whole file grid),
then a summary. Fields that are not negative are left untouched (not rewritten).

Usage
    clip_negative_fa.py RESTART.fa [--fields REGEX] [--out OUT.fa] [--dry-run]
Without --out the file is modified in place (the caller must make sure it is not a link
to a shared file). --dry-run only reports.
"""
import argparse
import re
import shutil
import sys

import numpy as np
import epygram

epygram.init_env()

DEFAULT_FIELDS = r'S\d{3}(DUST|SEASALT|SULF|OM|BC)\d?'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('path', help='FA file (modified in place unless --out)')
    ap.add_argument('--fields', default=DEFAULT_FIELDS,
                    help='regex matching the whole FA field name (default: %s)' % DEFAULT_FIELDS)
    ap.add_argument('--out', help='write to a copy instead of modifying PATH')
    ap.add_argument('--dry-run', action='store_true', help='report only, write nothing')
    args = ap.parse_args()

    pattern = re.compile(args.fields or DEFAULT_FIELDS)
    path = args.path
    if args.out and not args.dry_run:
        shutil.copy(path, args.out)
        path = args.out

    r = epygram.open(path, 'r' if args.dry_run else 'a')
    names = [n for n in r.listfields() if pattern.fullmatch(n)]
    if not names:
        r.close()
        sys.exit('clip_negative_fa: no field of %s matches %r' % (args.path, pattern.pattern))
    print('clip_negative_fa: %s, %d field(s) match %r%s' % (
        path, len(names), pattern.pattern, ' (dry run)' if args.dry_run else ''), flush=True)

    n_fields = n_points = 0
    gmin = 0.
    for name in names:
        f = r.readfield(name)
        data = np.ma.filled(f.getdata(), np.nan)
        neg = data < 0.
        n = int(neg.sum())
        if n == 0:
            continue
        vmin = float(np.nanmin(data))
        print('  %-14s min before clip %.3e   %d point(s) set to 0' % (name, vmin, n), flush=True)
        n_fields += 1
        n_points += n
        gmin = min(gmin, vmin)
        if not args.dry_run:
            # NB: the field is written right away under its own name (existing field: overwritten)
            f.setdata(np.where(neg, 0., data))
            r.writefield(f)
    r.close()
    print('clip_negative_fa: %d of %d field(s) had negative values, %d point(s) %s, global minimum %.3e' % (
        n_fields, len(names), n_points, 'to clip' if args.dry_run else 'set to 0', gmin), flush=True)


if __name__ == '__main__':
    main()
