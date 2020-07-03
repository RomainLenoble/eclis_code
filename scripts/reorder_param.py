#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Reorganisation d'un fichier de parametres pour mettre les lignes dans l'ordre d'un autre.
-- Elimine les commentaires
"""

from __future__ import print_function, division, absolute_import, unicode_literals

import sys

forig = sys.argv[1]
fref = sys.argv[2]

fnew = forig + '_brut'
frefbrut = fref + '_brut'

# Lecture du fichier de reference et reecriture sans les commentaires
fref = open(fref)
frefbrut = open(frefbrut, 'w')
# un peu adhoc
frefbrut.write("#!/usr/bin/env bash\n")
clefs_ord = []
param_ref = dict()
command = []
for line in fref.readlines():
    if line.find('=') > 0 and line[0] != '#':
        for elt in line.split(';'):
            cleval = elt.split('=')
            clef = None
            if len(cleval) == 2:
                clef, valeur = cleval
            elif len(cleval) == 1:
                clef, valeur = cleval[0], " "
            elif len(cleval) == 0:
                pass
            elif len(cleval) > 2:
                print("   Attention ligne suivante non reconnue dans %s" % fref.name)
                print(line)
            if clef is not None:
                clef = clef.replace(' ', '')
                valeur = valeur.replace('^ ', '').replace('\n', '')
                clefs_ord.append(clef)
                param_ref[clef] = valeur
                frefbrut.write("%s=%s\n" % (clef, valeur))
    elif line[0] != "#" and line.replace(' ', '') != "\n":
        command.append(line)

for elt in command:
    frefbrut.write("%s\n" % elt)

fref.close()
frefbrut.close()

# Lecture du fichier a modifier
forig = open(forig)
param_orig = dict()
command = []
for line in forig.readlines():
    if line.find('=') > 0 and line[0] != '#':
        for elt in line.split(';'):
            cleval = elt.split('=')
            clef = None
            if len(cleval) == 2:
                clef, valeur = cleval
            elif len(cleval) == 1:
                clef, valeur = cleval[0], " "
            elif len(cleval) == 0:
                pass
            elif len(cleval) > 2:
                print("   Attention ligne suivante non reconnue dans %s" % forig.name)
                print(line)
            if clef is not None:
                clef = clef.replace(' ', '')
                valeur = valeur.replace('^ ', '').replace('\n', '')
                param_orig[clef] = valeur
    elif line[0] != "#" and line.replace(' ', '') != "\n":
        command.append(line)

forig.close()

fnew = open(fnew, 'w')
# un peu adhoc
fnew.write("#!/usr/bin/env bash\n")
# Reecriture du fichier dans l'ordre voulu
for kk in clefs_ord:
    if kk in param_orig.keys():
        fnew.write("%s=%s\n" % (kk, param_orig[kk]))
        param_orig.pop(kk)

for kk in param_orig.keys():
    fnew.write("%s=%s\n" % (kk, param_orig[kk]))

for elt in command:
    fnew.write("%s\n" % elt)

fnew.close()
