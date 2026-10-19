#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
gen_gfl_fields : Build a XIOS field_definition XML file (gfl_fields.xml) from the
GFL tracers declared in a NAMGFL namelist block.

This replaces the historic, hand-maintained aero_fields.xml : instead of a
fixed list of ARPEGE/TACTIC aerosol diagnostics, it reads the NAMGFL block of
the namelist actually used for the run and emits one <field> per GFL tracer
found there, so the XIOS field declarations always stay in sync with what the
model namelist actually requests.

Namelist syntax handled (one entry per tracer, in a NAMGFL block) :

    &NAMGFL
      YAERO_NL(1)%CNAME='SEASALT1_MMR',
      YAERO_NL(2)%CNAME='SEASALT2_MMR',
      ...
      YLIMA_NL(1)%CNAME='...',
      YCHEM_NL(1)%CNAME='...',
    /

For each requested family (YAERO_NL, YLIMA_NL, YCHEM_NL, ...), every tracer
found in the namelist (ordered by its namelist index, id = lowercased CNAME,
e.g. CNAME='SEASALT1_MMR' -> id="seasalt1_mmr") is declared the same way "ta"
is declared in atmo_fields.xml, on three grids :

    <field_group id="<FAMILY>_mmr_3D_instant">       on FULL_klev (model levels)
    <field_group id="<FAMILY>_mmr_3D_instant_plev">  on FULL_pstd (pressure levels)
    <field_group id="<FAMILY>_mmr_3D_instant_zlev">  on FULL_zstd (height levels)

The model-levels field carries id/long_name/unit and an output name of
"<id>_m" ; the pressure- and height-levels fields are field_ref's to it
(id="<id>_p"/"<id>_z", output name "<id>"), so XIOS does the vertical
interpolation. A family with no entries in the namelist is simply skipped
(with a note on stderr) : YLIMA_NL/YCHEM_NL will be picked up automatically,
with no script change needed, once they appear in the namelist.

Fields are declared in kg kg-1 (mass mixing ratio), except LIMA tracers which
are number concentrations and are declared in kg-1.

For the AERO family only, an extra 2D field_group
<field_group id="AERO_od_2D_instant"> is emitted alongside the 3D mmr ones,
with one column-integrated optical-depth <field> per AERO tracer and per
wavelength listed in OD_WAVELENGTHS_NM (default: 550 nm only), e.g.
id="<cname>_od550", unit "1". This diagnostic stays a single 2D group (no
plev/zlev variants). Edit OD_WAVELENGTHS_NM in the script to emit extra
wavelengths.

Usage:
    gen_gfl_fields.py --namelist nam_atm_cy49_cas.nml --output gfl_fields.xml
    gen_gfl_fields.py --namelist nam.nml --families AERO,LIMA,CHEM -o gfl_fields.xml
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import argparse
import datetime
import re
import sys
from xml.sax.saxutils import quoteattr


DEFAULT_FAMILIES = ["AERO", "LIMA", "CHEM"]

# Unit to emit for each GFL family's <field>. LIMA tracers are number
# concentrations (per unit mass of air), not mass mixing ratios, hence kg-1
# instead of the default kg kg-1.
DEFAULT_UNIT = "kg kg-1"
FAMILY_UNITS = {
    "LIMA": "kg-1",
}

# Families for which an extra, 2D column-integrated optical-depth diagnostic
# ('<cname>_od<wavelength>') is emitted alongside the 3D mmr field, one per
# wavelength listed below (nm). Add/remove wavelengths here to change what
# gets emitted, e.g. OD_WAVELENGTHS_NM = [440, 550, 865].
OD_FAMILIES = ["AERO"]
OD_WAVELENGTHS_NM = [550]
OD_UNIT = "1"

# The two extra vertical-level variants emitted for every family's tracers,
# alongside the base model-levels group: (id_suffix, grid_ref, field_id_suffix,
# label). Each variant field is a field_ref to the model-levels field ; XIOS
# handles the vertical interpolation.
LEVEL_VARIANTS = [
    ("_plev", "FULL_pstd", "p", "pressure levels"),
    ("_zlev", "FULL_zstd", "z", "height levels"),
]

# Matches e.g.  YAERO_NL(3)%CNAME = 'SEASALT3_MMR'
CNAME_RE = re.compile(
    r"""Y(?P<family>[A-Z][A-Z0-9]*)_NL
        \s*\(\s*(?P<idx>\d+)\s*\)
        \s*%\s*CNAME\s*=\s*
        (['"])(?P<cname>[^'"]+)\3""",
    re.VERBOSE,
)

NAMGFL_RE = re.compile(r"&NAMGFL\b(?P<body>.*?)^\s*/\s*$", re.DOTALL | re.MULTILINE | re.IGNORECASE)


def strip_comment(line):
    """Drop a trailing '!' comment, and whole-line comments."""
    stripped = line.strip()
    if stripped.startswith("!"):
        return ""
    # CNAME values used here are plain identifiers, so it is safe to just
    # cut at the first '!' met outside of a quoted string.
    out = []
    in_quote = None
    for ch in line:
        if in_quote:
            if ch == in_quote:
                in_quote = None
        elif ch in ("'", '"'):
            in_quote = ch
        elif ch == "!":
            break
        out.append(ch)
    return "".join(out)


def parse_namgfl(text):
    """Return {family: {idx: cname}} for every YxxxNL(...)%CNAME found in the NAMGFL block."""
    match = NAMGFL_RE.search(text)
    if not match:
        raise ValueError("No &NAMGFL ... / block found in namelist")
    body = "\n".join(strip_comment(line) for line in match.group("body").splitlines())

    families = {}
    for m in CNAME_RE.finditer(body):
        family = m.group("family")
        idx = int(m.group("idx"))
        cname = m.group("cname")
        families.setdefault(family, {})[idx] = cname
    return families


def field_id(cname):
    return cname.lower()


def field_long_name(cname):
    base = re.sub(r"_mmr$", "", cname.lower())
    return "mass_fraction_of_%s_in_air" % base


def field_od_id(cname, wavelength_nm):
    # base = re.sub(r"_mmr$", "", cname.lower())
    base = cname.lower()
    return "%sod%d" % (base, wavelength_nm)


def field_od_long_name(cname, wavelength_nm):
    base = re.sub(r"_mmr$", "", cname.lower())
    return "optical_depth_of_%s_at_%dnm" % (base, wavelength_nm)


def build_xml(families, requested, source_namelists):
    lines = []
    lines.append("<!-- Declaration of GFL tracer fields, generated by gen_gfl_fields.py")
    lines.append("     from the NAMGFL block of : %s" % ", ".join(source_namelists))
    lines.append("     Generated on %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    lines.append("")
    lines.append("     DO NOT EDIT BY HAND : re-run gen_gfl_fields.py against the namelist instead,")
    lines.append("     it will be regenerated identically from the same namelist.")
    lines.append("")
    lines.append('     Each tracer is declared the same way as "ta" in atmo_fields.xml :')
    lines.append("       - on model levels    (grid FULL_klev), id = lowercased CNAME, output name = <id>_m")
    lines.append("       - on pressure levels (grid FULL_pstd), id = <id>_p, field_ref = <id>, output name = <id>")
    lines.append("       - on height levels   (grid FULL_zstd), id = <id>_z, field_ref = <id>, output name = <id>")
    lines.append('')
    lines.append("     Enable what you need from the caller (e.g. arpsfx_files.xml) with, for instance :")
    for family in requested:
        if family in families:
            lines.append('       <field_group group_ref="%s_mmr_3D_instant"      enabled="false" />' % family)
            lines.append('       <field_group group_ref="%s_mmr_3D_instant_plev" enabled="false" />' % family)
            lines.append('       <field_group group_ref="%s_mmr_3D_instant_zlev" enabled="false" />' % family)
            if family in OD_FAMILIES:
                lines.append('       <field_group group_ref="%s_od_2D_instant" enabled="false" />' % family)
        else:
            lines.append("       (%s_mmr_3D_instant : not emitted, no Y%s_NL entries in the namelist)" % (family, family))
    lines.append("-->")
    lines.append("<field_definition>")
    lines.append('')
    lines.append('  <field_group prec="8" detect_missing_value="true" default_value="1.e+20" >')
    lines.append('')
    lines.append('    <field_group operation="instant" freq_op="1ts" >')

    for family in requested:
        tracers = families.get(family)
        if not tracers:
            print(
                "gen_gfl_fields: no Y%s_NL entries found in the namelist, skipping %s_mmr_3D_instant "
                "(it will be generated automatically once the namelist declares Y%s_NL tracers)"
                % (family, family, family),
                file=sys.stderr,
            )
            continue

        unit = FAMILY_UNITS.get(family, DEFAULT_UNIT)

        lines.append('')
        lines.append('      <!-- GFL family: %s (%d tracer(s)) : model levels -->' % (family, len(tracers)))
        lines.append('      <field_group id="%s_mmr_3D_instant" grid_ref="FULL_klev" >' % family)
        for idx in sorted(tracers):
            cname = tracers[idx]
            fid = field_id(cname)
            lines.append(
                '        <field id=%s name=%s long_name=%s unit=%s />'
                % (quoteattr(fid), quoteattr(fid + "_m"), quoteattr(field_long_name(cname)), quoteattr(unit))
            )
        lines.append('      </field_group>')

        for suffix, grid_ref, id_suffix, label in LEVEL_VARIANTS:
            lines.append('')
            lines.append('      <!-- GFL family: %s (%d tracer(s)) : %s -->' % (family, len(tracers), label))
            lines.append('      <field_group id="%s_mmr_3D_instant%s" grid_ref="%s" >' % (family, suffix, grid_ref))
            for idx in sorted(tracers):
                cname = tracers[idx]
                fid = field_id(cname)
                lines.append(
                    '        <field id=%s field_ref=%s name=%s />'
                    % (quoteattr("%s_%s" % (fid, id_suffix)), quoteattr(fid), quoteattr(fid))
                )
            lines.append('      </field_group>')

        if family in OD_FAMILIES:
            lines.append('')
            lines.append(
                '      <!-- GFL family: %s, optical depth diagnostics at %s nm (%d tracer(s)) -->'
                % (family, ", ".join(str(w) for w in OD_WAVELENGTHS_NM), len(tracers))
            )
            lines.append('      <field_group id="%s_od_2D_instant" grid_ref="FULL_grid" operation="instant" freq_op="1ts" >' % family)
            for idx in sorted(tracers):
                cname = tracers[idx]
                for wavelength in OD_WAVELENGTHS_NM:
                    lines.append(
                        '        <field id=%s long_name=%s unit=%s />'
                        % (
                            quoteattr(field_od_id(cname, wavelength)),
                            quoteattr(field_od_long_name(cname, wavelength)),
                            quoteattr(OD_UNIT),
                        )
                    )
            lines.append('      </field_group>')

    lines.append('')
    lines.append('    </field_group>')
    lines.append('')
    lines.append('  </field_group>')
    lines.append('')
    lines.append('</field_definition>')
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-n", "--namelist", required=True, nargs="+",
                         help="Namelist file(s) containing the NAMGFL block (e.g. $ATMNAMREF)")
    parser.add_argument("-o", "--output", required=True, help="Path of the gfl_fields.xml file to (re)write")
    parser.add_argument("-f", "--families", default=",".join(DEFAULT_FAMILIES),
                         help="Comma-separated list of GFL families to emit, matching Y<FAMILY>_NL in the "
                              "namelist (default: %(default)s)")
    args = parser.parse_args(argv)

    requested = [f.strip().upper() for f in args.families.split(",") if f.strip()]

    families = {}
    for namelist_path in args.namelist:
        with open(namelist_path) as f:
            text = f.read()
        for family, tracers in parse_namgfl(text).items():
            families.setdefault(family, {}).update(tracers)

    xml_text = build_xml(families, requested, args.namelist)

    with open(args.output, "w") as f:
        f.write(xml_text)

    emitted = [f for f in requested if f in families]
    print("gen_gfl_fields: wrote %s (families: %s)" % (args.output, ", ".join(emitted) if emitted else "none"))


if __name__ == "__main__":
    main()
