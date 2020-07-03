#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Version .1 : use CM_ARCHIVE for archive machine name

from __future__ import print_function, unicode_literals, division, absolute_import

import os
import string
import sys
import shutil
import re

from argparse import ArgumentParser

description = """
    Prestage, tar or delete files related to a CNRM-CM experiment

   The optional arguments -r, -l and -p do restrict the list of files to
   migrate/delete. They are combined with a conjunction (logical 'and') : only
   files matching all these criteria will be processed

   The EXPE.conf file is copied in ~/.exp_conf/ if action is delete and
      -r, -l, -p or -f are provided (otherwise, it is left unchanged and 
      the 'relance' directory is not deleted)

   In the following,
      - single letters A, L, O, I, R, C, X, S stand for Atmosphere, Land, Ocean, seaIce, Rivers,
      Coupler, Xios (incremental), Xios (non-incremental)

      - ATMRESARCH means 'atmospheric restarts archive directory',
      and the same apply to OCERESARCH, ICERESARCH ... See your experiment param_ file
      
"""
# ---------------------------------------------------------
# Define the parser used to deal with options and arguments
# ---------------------------------------------------------
parser = ArgumentParser(description=description)
parser.add_argument("--version", action="version", version='%(prog)s 2.0')

parser.add_argument("expid", type=str, help="Name of the simulation")

parser.add_argument("-u", "--user", type=str, help="User name")
parser.add_argument("-o", "--ftuser", type=str, help="User name on the archive server")
archive_servers_names = ["hendrix", "cougar"]
parser.add_argument("-s", "--server", type=str, help="Archive server")

parser.add_argument("-a", "--action",
                    choices=['delete', "tar", "prestage"],
                    action="store",
                    help="action to be performed; if a USER is specify, allows to migrate files from another "
                         "user but not to delete")
realm_names = dict(A='ATM', I='ICE', O='OCE', L='SFX', C='CPL', T='RIV', X='IOX',
                   S='IOS')  # , M='POSTM', G='POSTG', E='POSTE', R='POSTR' )
parser.add_argument("-r", "--realms",
                    choices=realm_names,
                    action="append",
                    default=list(),
                    help="process only files from one realm (if realms are not mixed in directories)")
parser.add_argument("-l", "--dirs", type=str, action="append", default=list(),
                    help="directory types to process (OCERESARCH, ATMRESARCH)")
parser.add_argument("-p", "--pattern", type=str,
                    help="pattern for directory types to process, e.g. : RESARCH for ATMRESARCH+OCERESARCH+..., PATHM "
                         "for monthly means ...; this can be a regular expression",
                    action="store")
parser.add_argument("-f", "--freq",
                    help="whatever the option, left unchanged one out of n restarts files starting with first one - 1 "
                         "means keep all restart files",
                    action="store", type=int, default=0)
parser.add_argument("-t", "--test",
                    help="does not do the job, but let you check the ftp directives in ./ftp.in",
                    action="store_true", default=False)
parser.add_argument("-c", "--copy_request",
                    help="copy the migration request file in ~/.migrations",
                    action="store_true")
parser.add_argument("-m", "--mail", type=str,
                    help="mail address to send the result of migration, useful when of migrating files from another user",
                    action="store", default=None)
parser.add_argument("-v", "--verbose", help="active verbose mode", action="store_true")


# ----------------------------------------------
# Définition de fonctions et classes auxiliaires
# ----------------------------------------------
def realm_long(char):
    return realm_names[char]


def print_verbose(msg=""):
    if verbose:
        print(msg)


class CMFilesError(Exception):
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return "\n\n ERROR in CM files: " + repr(self.value) + "\n\n"


# -------------------------------------------
# Récupération des arguments passés au script
# -------------------------------------------
args = parser.parse_args()
print("---------------------------------------")
print("You are using the CNRM-CM files manager")
print("---------------------------------------")


# --------------------------------------------------
# Détermination des valeurs des différents attributs
# --------------------------------------------------
# Verbose level
verbose = args.verbose
print_verbose()
print_verbose("The verbose mode is activated.")
print_verbose("Here are the value of the different entry parameters:")
print_verbose()
print_verbose("verbose: %s" % verbose)
# Nom de l'expérience
EXPE = args.expid
print_verbose("expid: %s" % EXPE)
# Nom de l'utilisateur sur le serveur courant (dans le cas d'un déplacement, nom de l'utilisateur vers lequel
# l'expérience sera déplacée)
USER = args.user
if USER is None:
    USER = os.environ.get("USER")
print_verbose("user: %s" % USER)
# Nom de l'utilisateur sur le serveur de stockage
FTUSER = args.ftuser
if FTUSER is None:
    FTUSER = USER
print_verbose("ftuser: %s" % FTUSER)
# Répertoires à supprimer
LISTDIR = args.dirs
print_verbose("dirs: %s" % LISTDIR)
# Pattern des fichiers à supprimer
PATT = args.pattern
print_verbose("pattern: %s" % PATT)
# Fréquence des fichiers supprimés
outof = args.freq
print_verbose("freq: %s" % outof)
# Pour faire des tests
testonly = args.test
print_verbose("test: %s" % testonly)
# Action à effectuer
action = args.action
print_verbose("action: %s" % action)
# Le script de migration est copié dans ce répertoire
copy_request = args.copy_request
print_verbose("copy_request: %s" % copy_request)
# Envoi des mails
mail = args.mail
print_verbose("mail: %s" % mail)
# Liste des domaines
listrealm = [realm_long(realm) for realm in args.realms]
print_verbose("realms: %s" % listrealm)
# Activation de la suppression partielle
partial_delete = False
if listrealm or LISTDIR or outof != 0 or action != 'delete' or PATT:
    partial_delete = True
print_verbose("partial_delete: %s" % partial_delete)

if USER is not None and USER != os.environ.get("USER") and action == "delete":
    raise CMFilesError("Could not delete files not owned...")


# --------------------------------------------------------------------
# Détermination de l'emplacement des $HOME sur les différents serveurs
# --------------------------------------------------------------------
print_verbose("---------------------------------------")
print_verbose()
print_verbose("Find HOME directory on current server and archive")
print_verbose()
# Détermination du nom du serveur d'archivage
archive = os.getenv("CM_ARCHIVE")
if archive is None:
    archive = 'hendrix'
print_verbose("archive: %s" % archive)
# Détermination du HOME sur le serveur courant
if USER is not None:
    HOME = os.path.expanduser("~%s" % USER)
else:
    HOME = os.environ.get('HOME')
print_verbose("HOME: %s" % HOME)
# Détermination du HOME sur le serveur d'archivage
if FTUSER is not None:
    if archive in ["cougar", "hendrix"]:
        ARCHIVE_HOME = "/home/%s" % FTUSER
    else:
        raise CMFilesError("Unknown archive server %s", archive)
else:
    if archive in ['cougar', 'hendrix']:
        ARCHIVE_HOME = "~"
    else:
        raise CMFilesError("Unknown archive server %s", archive)
print_verbose("ARCHIVE_HOME: %s" % ARCHIVE_HOME)


# --------------------------------------
# Détermination du répertoire de relance
# --------------------------------------
print_verbose("---------------------------------------")
print_verbose()
print_verbose("Find the relance directory")
print_verbose()
# Read the relanrc file
relanrc = '%s/.relances/relanrc' % HOME
print_verbose("Read the relanrc file at %s" % relanrc)
with open(relanrc) as f:
    lines_relan = f.readlines()
    expid_pattern = r"^" + EXPE + r"=(?P<relan>.*)$"
    print_verbose("expid pattern: %s" % expid_pattern)
    expid_pattern = re.compile(expid_pattern)
    rep_relance = list()
    for ln in lines_relan:
        test = expid_pattern.match(ln.strip())
        if test:
            rep_relance.append(test.groupdict()["relan"])
print_verbose("Relance directories found: %s" % rep_relance)
# Determine the relance directory
rep_relance_in_relanrc = True
if len(rep_relance) == 0:
    rep_relance_in_relanrc = False
    rep_relance = "/".join([HOME, "relances", EXPE])
elif len(rep_relance) == 1:
    rep_relance = rep_relance[0]
else:
    ref_rep = rep_relance[0]
    for test_rep in rep_relance[1:]:
        if test_rep.strip() != ref_rep.strip():
            raise CMFilesError("Multiple relance directory have been found for expe %s", EXPE)
    rep_relance = ref_rep
print_verbose("Relance directory chosen: %s" % rep_relance)


# ---------------------------------------------------
# Détermination du fichier de configuration EXPE.conf
# ---------------------------------------------------
print_verbose("---------------------------------------")
print_verbose()
print_verbose("Find configuration file")
print_verbose()
print_verbose("Check if relance directory %s exists..." % rep_relance)
if os.path.exists(rep_relance):
    # Si le répertoire de relance existe, vérification de la disponibilité du fichier de configuration ici
    print_verbose("... Yes")
    file_conf = "/".join([rep_relance, EXPE + ".conf"])
    print_verbose("Check if configuration file %s exists..." % file_conf)
    if os.path.exists(file_conf):
        print_verbose("...Yes")
    else:
        print_verbose("... No")
        raise CMFilesError("Le fichier de conf (%s) n'existe pas, pas de nettoyage automatique possible" % file_conf)
else:
    # Sinon, recherche du fichier de configuration en local
    print_verbose("... No")
    print("WARNING in CM files: je ne trouve pas le repertoire de relance dans relanrc, je cherche le fichier conf en local")
    rep_relance = '.'
    file_conf = "/".join([rep_relance, EXPE + ".conf"])
    print_verbose("Check if configuration file %s exists..." % file_conf)
    if os.path.exists(file_conf):
        print_verbose("... Yes")
    else:
        print_verbose("... No")
        # Sinon, recherche dans $HOME/.exp_conf
        print("je ne trouve pas le fichier conf en local, je cherche dans $HOME/.exp_conf")
        rep_relance = "/".join([HOME, ".exp_conf"])
        file_conf = "/".join([rep_relance, EXPE + ".conf"])
        print_verbose("Check if configuration file %s exists..." % file_conf)
        if os.path.exists(file_conf):
            print_verbose("... Yes")
        else:
            print_verbose("... No")
            raise CMFilesError("Le fichier de conf (%s) n'existe pas, pas de nettoyage automatique possible" % file_conf)


# ------------------------------------------------------------
# Copie du fichier de configuration à la bonne place si besoin
# ------------------------------------------------------------
print_verbose("---------------------------------------")
print_verbose()
print_verbose("Copy the configuration file at the right place if needed")
print_verbose()
if not os.path.lexists(HOME + '/.exp_conf'):
    print_verbose("Create directory %s" % HOME + '/.exp_conf')
    os.mkdir(HOME + '/.exp_conf')
if not re.match(HOME + r"/\.exp_conf/.*", file_conf) and not partial_delete:
    print_verbose("Copy the configuration file %s to %s" % (file_conf, HOME + '/.exp_conf'))
    shutil.copy(file_conf, HOME + '/.exp_conf')


# ----------------------------
# Lecture du fichier EXPE.conf
# ----------------------------
print_verbose("---------------------------------------")
print_verbose()
print_verbose("Read the configuration file")
print_verbose()
with open(file_conf) as f:
    lines = f.readlines()


# --------------------------------------------------------------------
# Extraction des variables finissant par "ARCH" et du repertoire FTEXP
# --------------------------------------------------------------------
print_verbose("---------------------------------------")
print_verbose()
print_verbose("Extract the values ending by 'ARCH' and the 'FTEXP' directory")
print_verbose()
# Répertoire du serveur courant contenant les fichiers à transférer vers le serveur d'archivage
ftexp = None
print_verbose("Initialize 'ftexp' to %s" % ftexp)
ftexp_pattern = re.compile(r"^FTEXP=(?P<ftexp>.*)$")
print_verbose("'ftexp' pattern: %s" % ftexp_pattern)
# Répertoire d'exécution sur le serveur courant
rundir = None
print_verbose("Initialize 'rundir' to %s" % rundir)
rundir_pattern = re.compile(r"^RUNDIR=(?P<rundir>.*)$")
print_verbose("'rundir' pattern: %s" % rundir_pattern)
# Mail utilisé pendant la simulation
auto_mail = None
print_verbose("Initialize 'auto_mail' to %s" % auto_mail)
mail_pattern = re.compile(r"^RUNMAIL=(?P<mail>.*)$")
print_verbose("'mail' pattern: %s" % mail_pattern)
# Liste des répertoires sur le serveur d'archivage
listreparch = []
print_verbose("Initialize 'listreparch' to %s" % listreparch)
arch_pattern = re.compile(r"^(?P<key>\w*ARCH)=(?P<value>.*)$")
print_verbose("'arch' pattern: %s" % arch_pattern)
# Liste des noms de repertoire de fichiers restarts sur le serveur d'archivage
rep_restarts = []
print_verbose("Initialize 'rep_restarts' to %s" % rep_restarts)
# Liste des formes des noms de fichiers restart sur le serveur d'archivage
patt_restarts = dict()
print_verbose("Initialize 'patt_restarts' to %s" % patt_restarts)

# Traitement du contenu du fichier de configuration
for ln in lines:
    lnls = ln.split()
    if len(lnls) < 1:
        pass
    elif len(lnls) > 1 and lnls[0][0] != '#':
        # print "Nota: syntaxe non geree sur la ligne : ",lnls
        pass
    else:
        test_mail = mail_pattern.match(ln.strip())
        test_ftexp = ftexp_pattern.match(ln.strip())
        test_rundir = ftexp_pattern.match(ln.strip())
        test_arch = arch_pattern.match(ln.strip())

        if test_mail:
            auto_mail = test_mail.groupdict()["mail"]
            print_verbose("Change 'auto_mail' to %s" % auto_mail)
        elif test_ftexp:
            ftexp = test_ftexp.groupdict()["ftexp"]
            print_verbose("Change 'ftexp' to %s" % ftexp)
        elif test_rundir:
            rundir = test_rundir.groupdict()["rundir"]
            print_verbose("Change 'rundir' to %s" % rundir)
        elif test_arch:
            key = test_arch.groupdict()["key"]
            value = test_arch.groupdict()["value"]
            print_verbose("Find key %s and value %s" % (key, value))
            realm_found = [key.find(realm) for realm in listrealm]
            print_verbose("Find realms %s" % realm_found)
            if (LISTDIR and value not in LISTDIR) or \
                    (PATT and re.match(r".*{}.*".format(PATT), key)) or \
                    (listrealm and max(realm_found) < 0):
                to_process = False
            else:
                to_process = True
            print_verbose("Will the line be processed? %s" % to_process)
            if to_process:
                # Enlever les cotes s'il y en a
                tmp_rep = value.strip()
                tmp_rep = tmp_rep.strip("'")
                tmp_rep = tmp_rep.strip('"')
                if USER is not None:
                    if tmp_rep.startswith("~/"):
                        tmp_rep = tmp_rep[2:]
                if len(tmp_rep) > 0:
                    if not tmp_rep.startswith("/") and not tmp_rep.startswith("~"):
                        tmp_rep = "/".join([ARCHIVE_HOME, tmp_rep])
                    if outof > 1 and key.endswith("RESARCH"):
                        print_verbose("The directory contains restarts and some must be discarded")
                        # Traitement special des repertoires de restarts : pas de suppression
                        if rep_restarts.count(tmp_rep) == 0:
                            print_verbose("Add the directory %s to the list" % tmp_rep)
                            rep_restarts.append(tmp_rep)
                        # Il faut connaitre la forme des noms de fichiers restarts du realm en question,
                        # pour les cas de melange dans un meme rep
                        realm_name = key[0:-7]
                        for lm in lines:
                            if re.match("^" + realm_name + r'.*RESGEN', lm):
                                lin = lm.split()
                                patt = re.sub(r"_DDDD_", r"[0-9]{8}", lin[0].split('=')[1])
                                print_verbose("Add the pattern %s to the dictionary for file %s" % (patt, tmp_rep))
                                if tmp_rep in patt_restarts:
                                    patt_restarts[tmp_rep].append(patt)
                                else:
                                    patt_restarts[tmp_rep] = [patt]
                    else:
                        print_verbose("No selection will be done on the directory's content")
                        print_verbose("Add %s to the list of files" % tmp_rep)
                        listreparch.append(tmp_rep)


# --------------------------------------------------------------------------------------------------------
# On commence par lister et filtrer les fichiers restarts a detruire si tous ne doivent pas être supprimés
# --------------------------------------------------------------------------------------------------------
print_verbose("---------------------------------------")
print_verbose()
print_verbose("List and filter restarts if needed")
print_verbose()
lrestarts = []
print_verbose("Initialize 'lrestarts' to %s" % lrestarts)
if outof > 1:
    print_verbose("Process restart selection")
    for r in rep_restarts:
        print_verbose("List the restarts contained in %s directory" % r)
        # Ecriture d'un fichier de commandes ftp pour lister les fichiers restart
        fic_cmd = 'list_restart'
        fic_result = 'the_restarts'
        with open(fic_cmd, 'w') as o:
            # o.write('prompt off\n') # nuisible depuis que ftp est appele avec '-i'
            o.write('ls ' + r + '\n')
        os.system("ftp %s < %s | grep -E -v -e 'Interactive' > %s" % (archive, fic_cmd, fic_result))
        os.remove(fic_cmd)
        print_verbose("Read the list of the restarts in %s directory" % r)
        # Lecture du resultat
        with open(fic_result) as g:
            restarts = g.readlines()
        os.remove(fic_result)
        # Ajout dans la liste des fichiers a detruire de tous les restarts sauf 1 tous les outof
        print_verbose("Process the list of restarts, delete all except 1 on %d" % outof)
        for patt in patt_restarts[r]:
            n = -1
            for l in restarts:
                # On ne va travailler que les fichiers correspondants a une forme de nom de fichier restart
                if re.match(r".*" + patt, l):
                    n += 1
                    if n % outof != 0:
                        words = l.split()
                        lastword = words[len(words) - 1]
                        lrestarts.append(lastword)
                        print_verbose("Append %s to 'lrestarts'" % lastword)
                        # print "un:",lastword, "n=",n, "n modulo",n % outof


# ---------------------------------------------------------------
# Recherche du repertoire racine commun aux différentes variables
# ---------------------------------------------------------------
print_verbose("---------------------------------------")
print_verbose()
print_verbose("Find the common root directory to all variables")
print_verbose()
racine = os.path.commonprefix(listreparch)
# Calcul des niveaux de repertoires a considerer
rcsplit = [elt for elt in racine.split('/') if len(elt) > 0]
niveau_racine = len(rcsplit)
print_verbose("The root directory is %s (level %d)" % (racine, niveau_racine))


rep_to_erase = []
print_verbose("Initialize 'rep_to_erase' to %s" % rep_to_erase)
if len(listreparch) > 0:
    niveau_max = max([len(elt.split('/')) for elt in listreparch])
    print_verbose("Compute max level: %d" % niveau_max)
    # Liste des repertoires a traiter (inclut les peres dans le cas 'delete')
    if action in ["prestage", ]:
        dernier_niveau = niveau_max
    elif action in ["delete", "tar"]:
        dernier_niveau = niveau_racine
    else:
        raise CMFilesError("Unknown action %s", action)
    print_verbose("Last level to be treated: %d" % dernier_niveau)
    for n in range(niveau_max, dernier_niveau - 1, -1):
        for rep in listreparch:
            elt = string.join(rep.split('/')[:n], '/')
            if elt not in rep_to_erase:
                rep_to_erase.append(elt)
                print_verbose("Add %s to 'rep_to_erase'" % elt)


# -------------------------------------------------------
# Ecriture d'un fichier de commandes ftp pour les actions
# -------------------------------------------------------
print_verbose("---------------------------------------")
print_verbose()
print_verbose("Write the file containing ftp directives or commands")
print_verbose()
# Ecriture des répertoires concernés
fic_cmd = 'ftp.in'
with open(fic_cmd, 'w') as o:
    if action in ["prestage", "tar"]:
        if mail is not None and auto_mail is not None:
            mail = mail + ',' + auto_mail
        elif auto_mail is not None:
            mail = auto_mail
        if mail is not None and mail != "":
            o.write('#MAIL=%s\n' % mail)
            print_verbose("Add mail directive to %s" % mail)
        else:
            print("No RUNMAIL in .conf file -> you won't get a mail when migration is done")
    if action in ["prestage", ]:
        o.write('#RECURSIF=1\n')
        print_verbose("Add recursive directive to 1")
    elif action in ["tar", ]:
        o.write("#TARFILE=%s.tar" % racine)
        print_verbose("Add tarfile directive to %s" % racine)

    for rep in rep_to_erase:
        if action in ['delete', ]:
            o.write('mdel %s/\n' % rep)
            o.write('del %s\n' % rep)
            o.write('rmdir %s\n' % rep)
            print_verbose("Add 'mdel %s' directive" % rep)
            print_verbose("Add 'del %s' directive" % rep)
            print_verbose("Add 'rmdir %s' directive" % rep)
        else:
            o.write('%s\n' % rep)
            print_verbose("Add '%s' directive" % rep)
    for r in lrestarts:
        if action in ['delete', ]:
            o.write('del ' + r + '\n')
            print_verbose("Add 'del %s' directive" % r)
        else:
            o.write(r + '\n')
            print_verbose("Add '%s' directive" % r)
# Si on ne fait que tester, on s'arrête ici
if testonly:
    print_verbose("Test only, stop here")
    sys.exit()
# Détermination de l'identifiant unique
if args.realm is None:
    R = "none"
else:
    R = args.realm
if LISTDIR:
    L = "-".join(LISTDIR)
else:
    L = "none"
if PATT:
    P = PATT
else:
    P = "none"
uniqueident = EXPE + '_R' + R + '_L' + L + '_P' + P + '_F' + repr(outof)
print_verbose("Build the unique identifier %s" % uniqueident)
# Sinon, on lance l'action
if action in ["tar", "prestage"]:
    # S'il s'agit d'une demande de migration des données
    if action in ["prestage"]:
        uniqueident = uniqueident + ".MIG"
        target_directory = "ChargeEnEspaceRapide"
    elif action in ["tar", ]:
        uniqueident = uniqueident + ".TAR"
        target_directory = "TarQueue"
    else:
        raise CMFilesError("Unknown action %s" % action)
    print_verbose("Final unique identifier %s" % uniqueident)
    print_verbose("Target directory for demand %s" % target_directory)
    os.system("echo 'put %s /DemandeMig/%s/%s' | ftp %s " % (fic_cmd, target_directory, uniqueident, archive))
    print("Migration command file uploaded on /DemandeMig/%s/%s" % (target_directory, uniqueident))
elif action in ["delete", ]:
    # S'il s'agit d'une demande de suppression
    os.system("ftp -i %s < %s| grep -E -v -e '(operation failed|Interactive)'" % (archive, fic_cmd))
    print_verbose("Delete asked...")
else:
    raise CMFilesError("Unknown action %s" % action)
# Copie de la requête si demandé
if copy_request is not None:
    os.system("mkdir -p " + HOME + "/.migrations")
    shutil.copy(fic_cmd, HOME + "/.migrations/%s_%s" % (action, uniqueident))
    print("Command builded and copied at %s/.migrations/%s_%s" % (HOME, action, uniqueident))

os.remove(fic_cmd)


# -----------------------------------------------------------------------------------------------
# Dans le cas d'un nettoyage partiel, on ne nettoie pas le fichier de relance et le fichier .conf
# -----------------------------------------------------------------------------------------------
print_verbose("---------------------------------------")
print_verbose()
print_verbose("Stop if partial delete")
print_verbose()
if partial_delete:
    sys.exit()

# --------------------------------------
# Nettoyage du fichier relanrc si besoin
# --------------------------------------
print_verbose("---------------------------------------")
print_verbose()
print_verbose("Clean relanrc")
print_verbose()
if rep_relance_in_relanrc is True:
    with open('%s/.relances/relanrc' % HOME, 'w') as f:
        for ln in lines_relan:
            lnls = ln.split()
            if len(lnls) > 1 and lnls[0] != 'PLUGINS':
                print("erreur cas non prevu (%s)" % ln)
            else:
                lnls = lnls[0].split('=')
            if lnls[0] != EXPE:
                f.write(ln)


# ------------------------------------------------------------------
# Nettoyage du repertoire de relance et du FTDIR si effacement total
# ------------------------------------------------------------------
print_verbose("---------------------------------------")
print_verbose()
print_verbose("Clean relance and ftdir directories")
print_verbose()
if (rep_relance is not None) and (rep_relance != ".") and not (".exp_conf" in rep_relance):
    shutil.rmtree(rep_relance, ignore_errors=True)
if ftexp is not None:
    try:
        shutil.rmtree(ftexp)
    except:
        pass
