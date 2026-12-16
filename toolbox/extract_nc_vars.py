#!/usr/bin/env python3
"""Copy selected variables of a netCDF file into a new file (used by plugin transfer_sxmosca).

    extract_nc_vars.py IN OUT VAR [VAR ...]

The coordinates of the selected variables (dimension variables and those named in the 'coordinates',
'bounds' or 'grid_mapping' attributes) are kept. Fails if a requested variable is not in IN.
Records are copied one at a time, so memory stays small for large files.
"""
import os
import sys

import netCDF4


def selected(src, wanted):
    missing = [v for v in wanted if v not in src.variables]
    if missing:
        sys.exit('extract_nc_vars: not in %s: %s' % (src.filepath(), ' '.join(missing)))
    keep, todo = set(), list(wanted)
    while todo:
        name = todo.pop()
        if name in keep or name not in src.variables:
            continue
        keep.add(name)
        var = src.variables[name]
        todo.extend(var.dimensions)
        for att in ('coordinates', 'bounds', 'grid_mapping'):
            if att in var.ncattrs():
                todo.extend(var.getncattr(att).split())
    return [v for v in src.variables if v in keep]


def main(inp, out, wanted):
    tmp = out + '.part'
    with netCDF4.Dataset(inp) as src, netCDF4.Dataset(tmp, 'w', format=src.data_model) as dst:
        src.set_auto_maskandscale(False)
        names = selected(src, wanted)
        dst.setncatts({a: src.getncattr(a) for a in src.ncattrs()})
        for dname in {d for n in names for d in src.variables[n].dimensions}:
            dim = src.dimensions[dname]
            dst.createDimension(dname, None if dim.isunlimited() else len(dim))
        for name in names:
            var = src.variables[name]
            filters = var.filters() or {}
            chunks = var.chunking()
            atts = {a: var.getncattr(a) for a in var.ncattrs()}
            new = dst.createVariable(
                name, var.dtype, var.dimensions, fill_value=atts.pop('_FillValue', None),
                zlib=filters.get('zlib', False), complevel=filters.get('complevel', 4),
                shuffle=filters.get('shuffle', False),
                chunksizes=chunks if isinstance(chunks, list) else None)
            new.set_auto_maskandscale(False)
            new.setncatts(atts)
            if var.dimensions and src.dimensions[var.dimensions[0]].isunlimited():
                for i in range(var.shape[0]):
                    new[i] = var[i]
            else:
                new[...] = var[...]
    os.replace(tmp, out)


if __name__ == '__main__':
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
