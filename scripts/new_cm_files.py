#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Version .2 : use CM_ARCHIVE for archive machine name

from __future__ import print_function, unicode_literals, division, absolute_import

import os
import sys
import shutil
import re
from argparse import ArgumentParser
import subprocess


sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


from toolbox.assemble_and_QC.logger import get_logger, change_log_file, change_log_level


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
archive_servers_names = ["hendrix", "cougar", "hendrix.meteo.fr"]
parser.add_argument("-s", "--server", choices=archive_servers_names, default=os.environ.get("CM_ARCHIVE"), type=str,
                    help="Archive server")

parser.add_argument("-a", "--action",
                    choices=['delete', "tar", "prestage"],
                    action="store",
                    help="Action to be performed; if a USER is specify, allows to migrate files from another "
                         "user but not to delete")
realm_names = dict(A='ATM', I='ICE', O='OCE', L='SFX', C='CPL', T='RIV', X='IOX',
                   S='IOS')  # , M='POSTM', G='POSTG', E='POSTE', R='POSTR' )
parser.add_argument("-r", "--realms",
                    choices=realm_names,
                    action="append",
                    default=list(),
                    help="Process only files from one realm (if realms are not mixed in directories)")
parser.add_argument("-l", "--dirs", type=str, action="append", default=list(),
                    help="Directory types to process (OCERESARCH, ATMRESARCH)")
parser.add_argument("-p", "--pattern", type=str,
                    help="Pattern for directory types to process, e.g. : RESARCH for ATMRESARCH+OCERESARCH+..., PATHM "
                         "for monthly means ...; this can be a regular expression",
                    action="store")
parser.add_argument("-f", "--freq",
                    help="Whatever the option, left unchanged one out of n restarts files starting with first one - 1 "
                         "means keep all restart files",
                    action="store", type=int, default=0)
parser.add_argument("-t", "--test",
                    help="Does not do the job, but let you check the ftp directives in ./ftp.in",
                    action="store_true", default=False)
parser.add_argument("-c", "--copy_request",
                    help="Copy the migration request file in ~/.migrations",
                    action="store_true")
parser.add_argument("-m", "--mail", type=str,
                    help="Mail address to send the result of migration, useful when of migrating files from another user",
                    action="store", default=None)
parser.add_argument("-v", "--verbose", help="Use verbose mode", action="store_true")


# ----------------------------------------------
# Definition of useful functions and classes
# ----------------------------------------------
def realm_long(char):
    return realm_names[char]


class CMFilesError(Exception):
    def __init__(self, value):
        self.value = value

    def __str__(self):
        logger = get_logger()
        logger.error(self.value)
        return "\n\n ERROR in CM files: " + repr(self.value) + "\n\n"


# ---------------------
# Get scripts arguments
# ---------------------
args = parser.parse_args()


# ----------------
# Activate logging
# ----------------
change_log_file(default=True)
# Verbose level
verbose = args.verbose
if verbose:
    change_log_level("debug")
else:
    change_log_level("info")
logger = get_logger()


logger.info("---------------------------------------\n"
            "You are using the CNRM-CM files manager\n"
            "---------------------------------------")


# --------------------------------
# Correct the values of attributes
# --------------------------------
logger.debug("\n\nThe verbose mode is activated.")
logger.debug("Here are the value of the different entry parameters:\n\n")
logger.debug("verbose: %s" % verbose)
# Nom de l'expérience
EXPE = args.expid
logger.debug("expid: %s" % EXPE)
# Nom de l'utilisateur sur le serveur courant (dans le cas d'un déplacement, nom de l'utilisateur vers lequel
# l'expérience sera déplacée)
USER = args.user
if USER is None:
    USER = os.environ.get("USER")
logger.debug("user: %s" % USER)
# Nom de l'utilisateur sur le serveur de stockage
FTUSER = args.ftuser
if FTUSER is None:
    FTUSER = USER
logger.debug("ftuser: %s" % FTUSER)
# Répertoires à supprimer
LISTDIR = args.dirs
logger.debug("dirs: %s" % LISTDIR)
# Pattern des fichiers à supprimer
PATT = args.pattern
logger.debug("pattern: %s" % PATT)
# Fréquence des fichiers supprimés
outof = args.freq
logger.debug("freq: %s" % outof)
# Pour faire des tests
testonly = args.test
logger.debug("test: %s" % testonly)
# Action à effectuer
action = args.action
logger.debug("action: %s" % action)
# Le script de migration est copié dans ce répertoire
copy_request = args.copy_request
logger.debug("copy_request: %s" % copy_request)
# Envoi des mails
mail = args.mail
logger.debug("mail: %s" % mail)
# Liste des domaines
listrealm = [realm_long(realm) for realm in args.realms]
logger.debug("realms: %s" % listrealm)
# Activation de la suppression partielle
partial_delete = False
if listrealm or LISTDIR or outof != 0 or action not in ['delete', ] or PATT:
    partial_delete = True
logger.debug("partial_delete: %s" % partial_delete)

if USER not in [None, os.environ.get("USER")] and action in ["delete", ]:
    raise CMFilesError("Could not delete files not owned...")


# --------------------------------------------------------------------
# Détermination de l'emplacement des $HOME sur les différents serveurs
# --------------------------------------------------------------------
logger.debug("---------------------------------------\n\n"
             "Find HOME directory on current server and archive"
             "\n\n")
# Détermination du nom du serveur d'archivage
archive = args.server
if archive is None:
    archive = 'hendrix.meteo.fr'
logger.debug("archive: %s" % archive)
# Détermination du HOME sur le serveur courant
if USER is not None:
    HOME = os.path.expanduser("~%s" % USER)
else:
    HOME = os.environ.get('HOME')
logger.debug("HOME: %s" % HOME)
# Détermination du HOME sur le serveur d'archivage
if FTUSER is not None:
    if archive in archive_servers_names:
        ARCHIVE_HOME = os.sep.join(["", "home", FTUSER])
    else:
        raise CMFilesError("Unknown archive server %s", archive)
else:
    if archive in archive_servers_names:
        ARCHIVE_HOME = "~"
    else:
        raise CMFilesError("Unknown archive server %s", archive)
logger.debug("ARCHIVE_HOME: %s" % ARCHIVE_HOME)


# ----------------------
# Find relance directory
# ----------------------
logger.debug("---------------------------------------\n\n"
             "Find the relance directory\n\n")
# Read the relanrc file
relanrc = os.sep.join([HOME, ".relances", "relanrc"])
logger.debug("Read the relanrc file at %s" % relanrc)
with open(relanrc) as f:
    lines_relan = f.readlines()
    expid_pattern = r"^" + EXPE + r"=(?P<relan>.*)$"
    logger.debug("expid pattern: %s" % expid_pattern)
    expid_pattern = re.compile(expid_pattern)
    rep_relance = list()
    for ln in lines_relan:
        test = expid_pattern.match(ln.strip())
        if test:
            rep_relance.append(test.groupdict()["relan"])
logger.debug("Relance directories found: %s" % rep_relance)
# Determine the relance directory
rep_relance_in_relanrc = True
if len(rep_relance) == 0:
    rep_relance_in_relanrc = False
    rep_relance = os.sep.join([HOME, "relances", EXPE])
elif len(rep_relance) == 1:
    rep_relance = rep_relance[0]
else:
    ref_rep = rep_relance[0]
    for test_rep in rep_relance[1:]:
        if test_rep.strip() != ref_rep.strip():
            raise CMFilesError("Multiple relance directory have been found for expe %s", EXPE)
    rep_relance = ref_rep
logger.debug("Relance directory chosen: %s" % rep_relance)


# ---------------------------------------------------
# Détermination du fichier de configuration EXPE.conf
# ---------------------------------------------------
logger.debug("---------------------------------------\n\n"
             "Find configuration file\n\n")
logger.debug("Check if relance directory %s exists..." % rep_relance)
if os.path.exists(rep_relance):
    # Si le répertoire de relance existe, vérification de la disponibilité du fichier de configuration ici
    logger.debug("... Yes")
    file_conf = os.sep.join([rep_relance, EXPE + ".conf"])
    logger.debug("Check if configuration file %s exists..." % file_conf)
    if os.path.exists(file_conf):
        logger.debug("...Yes")
    else:
        logger.debug("... No")
        raise CMFilesError("Le fichier de conf (%s) n'existe pas, pas de nettoyage automatique possible" % file_conf)
else:
    # Sinon, recherche du fichier de configuration en local
    logger.debug("... No")
    logger.warning("Je ne trouve pas le repertoire de relance dans relanrc, je cherche le fichier conf en local")
    rep_relance = '.'
    file_conf = os.sep.join([rep_relance, EXPE + ".conf"])
    logger.debug("Check if configuration file %s exists..." % file_conf)
    if os.path.exists(file_conf):
        logger.debug("... Yes")
    else:
        logger.debug("... No")
        # Sinon, recherche dans $HOME/.exp_conf
        rep_relance = os.sep.join([HOME, ".exp_conf"])
        logger.info("Je ne trouve pas le fichier conf en local, je cherche dans %s" % rep_relance)
        file_conf = os.sep.join([rep_relance, EXPE + ".conf"])
        logger.debug("Check if configuration file %s exists..." % file_conf)
        if os.path.exists(file_conf):
            logger.debug("... Yes")
        else:
            logger.debug("... No")
            raise CMFilesError("Le fichier de conf (%s) n'existe pas, pas de nettoyage automatique possible" % file_conf)


# ------------------------------------------------------------
# Copie du fichier de configuration à la bonne place si besoin
# ------------------------------------------------------------
logger.debug("---------------------------------------\n\n"
             "Copy the configuration file at the right place if needed\n\n")
home_exp_conf = os.sep.join([HOME, '.exp_conf'])
if not os.path.lexists(home_exp_conf):
    logger.debug("Create directory %s" % home_exp_conf)
    os.mkdir(home_exp_conf)
if not re.match(HOME + r"/\.exp_conf/.*", file_conf) and not partial_delete:
    logger.debug("Copy the configuration file %s to %s" % (file_conf, home_exp_conf))
    shutil.copy(file_conf, home_exp_conf)


# ----------------------------
# Lecture du fichier EXPE.conf
# ----------------------------
logger.debug("---------------------------------------\n\n"
             "Read the configuration file\n\n")
with open(file_conf) as f:
    lines = f.readlines()


# --------------------------------------------------------------------
# Extraction des variables finissant par "ARCH" et du repertoire FTEXP
# --------------------------------------------------------------------
logger.debug("---------------------------------------\n\n"
             "Extract the values ending by 'ARCH' and the 'FTEXP' directory\n\n")
# Répertoire du serveur courant contenant les fichiers à transférer vers le serveur d'archivage
ftexp = None
logger.debug("Initialize 'ftexp' to %s" % ftexp)
ftexp_pattern = re.compile(r"^FTEXP=(?P<ftexp>.*)$")
logger.debug("'ftexp' pattern: %s" % ftexp_pattern)
# Répertoire d'exécution sur le serveur courant
rundir = None
logger.debug("Initialize 'rundir' to %s" % rundir)
rundir_pattern = re.compile(r"^RUNDIR=(?P<rundir>.*)$")
logger.debug("'rundir' pattern: %s" % rundir_pattern)
# Mail utilisé pendant la simulation
auto_mail = None
logger.debug("Initialize 'auto_mail' to %s" % auto_mail)
mail_pattern = re.compile(r"^RUNMAIL=(?P<mail>.*)$")
logger.debug("'mail' pattern: %s" % mail_pattern)
# Liste des répertoires sur le serveur d'archivage
listreparch = []
logger.debug("Initialize 'listreparch' to %s" % listreparch)
arch_pattern = re.compile(r"^(?P<key>\w*ARCH)=(?P<value>.*)$")
logger.debug("'arch' pattern: %s" % arch_pattern)
# Liste des noms de repertoire de fichiers restarts sur le serveur d'archivage
rep_restarts = []
logger.debug("Initialize 'rep_restarts' to %s" % rep_restarts)
# Liste des formes des noms de fichiers restart sur le serveur d'archivage
patt_restarts = dict()
logger.debug("Initialize 'patt_restarts' to %s" % patt_restarts)

# Traitement du contenu du fichier de configuration
for ln in lines:
    lnls = ln.split()
    if len(lnls) < 1:
        pass
    elif len(lnls) > 1 and lnls[0][0] != '#':
        # logger.info("Nota: syntaxe non geree sur la ligne : %s" % lnls)
        pass
    else:
        test_mail = mail_pattern.match(ln.strip())
        test_ftexp = ftexp_pattern.match(ln.strip())
        test_rundir = ftexp_pattern.match(ln.strip())
        test_arch = arch_pattern.match(ln.strip())

        if test_mail:
            auto_mail = test_mail.groupdict()["mail"]
            logger.debug("Change 'auto_mail' to %s" % auto_mail)
        elif test_ftexp:
            ftexp = test_ftexp.groupdict()["ftexp"]
            logger.debug("Change 'ftexp' to %s" % ftexp)
        elif test_rundir:
            rundir = test_rundir.groupdict()["rundir"]
            logger.debug("Change 'rundir' to %s" % rundir)
        elif test_arch:
            key = test_arch.groupdict()["key"]
            value = test_arch.groupdict()["value"]
            logger.debug("Find key %s and value %s" % (key, value))
            realm_found = [key.find(realm) for realm in listrealm]
            logger.debug("Find realms %s" % realm_found)
            if (LISTDIR and value not in LISTDIR) or \
                    (PATT and re.match(r".*{}.*".format(PATT), key)) or \
                    (listrealm and max(realm_found) < 0):
                to_process = False
            else:
                to_process = True
            logger.debug("Will the line be processed? %s" % to_process)
            if to_process:
                # Enlever les cotes s'il y en a
                tmp_rep = value.strip().strip("'").strip('"').strip("'")
                if USER is not None and tmp_rep.startswith("~/"):
                    tmp_rep = tmp_rep[2:]
                if len(tmp_rep) > 0:
                    if not tmp_rep.startswith(os.sep) and not tmp_rep.startswith("~"):
                        tmp_rep = os.sep.join([ARCHIVE_HOME, tmp_rep])
                    if outof > 1 and key.endswith("RESARCH"):
                        logger.debug("The directory contains restarts and some must be discarded")
                        # Traitement special des repertoires de restarts : pas de suppression
                        if rep_restarts.count(tmp_rep) == 0:
                            logger.debug("Add the directory %s to the list" % tmp_rep)
                            rep_restarts.append(tmp_rep)
                        # Il faut connaitre la forme des noms de fichiers restarts du realm en question,
                        # pour les cas de melange dans un meme rep
                        realm_name = key[0:-7]
                        for lm in lines:
                            if re.match("^" + realm_name + r'.*RESGEN', lm):
                                lin = lm.split()
                                patt = re.sub(r"_DDDD_", r"[0-9]{8}", lin[0].split('=')[1])
                                logger.debug("Add the pattern %s to the dictionary for file %s" % (patt, tmp_rep))
                                if tmp_rep in patt_restarts:
                                    patt_restarts[tmp_rep].append(patt)
                                else:
                                    patt_restarts[tmp_rep] = [patt]
                    else:
                        logger.debug("No selection will be done on the directory's content")
                        logger.debug("Add %s to the list of files" % tmp_rep)
                        listreparch.append(tmp_rep)


# --------------------------------------------------------------------------------------------------------
# On commence par lister et filtrer les fichiers restarts a detruire si tous ne doivent pas être supprimés
# --------------------------------------------------------------------------------------------------------
logger.debug("---------------------------------------\n\n"
             "List and filter restarts if needed\n\n")
lrestarts = []
logger.debug("Initialize 'lrestarts' to %s" % lrestarts)
if outof > 1:
    logger.debug("Process restart selection")
    for r in rep_restarts:
        logger.debug("List the restarts contained in %s directory" % r)
        # Ecriture d'un fichier de commandes ftp pour lister les fichiers restart
        fic_cmd = 'list_restart'
        fic_result = 'the_restarts'
        with open(fic_cmd, 'w') as o:
            # o.write('prompt off\n') # nuisible depuis que ftp est appele avec '-i'
            o.write('ls ' + r + '\n')
        subprocess.check_call("ftp %s < %s | grep -E -v -e 'Interactive' > %s" % (archive, fic_cmd, fic_result),
                              shell=True)
        os.remove(fic_cmd)
        logger.debug("Read the list of the restarts in %s directory" % r)
        # Lecture du resultat
        with open(fic_result) as g:
            restarts = g.readlines()
        os.remove(fic_result)
        # Ajout dans la liste des fichiers a detruire de tous les restarts sauf 1 tous les outof
        logger.debug("Process the list of restarts, delete all except 1 on %d" % outof)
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
                        logger.debug("Append %s to 'lrestarts'" % lastword)
                        # logger.info("un: %s, n=%d, n modulo %d=%d" % (lastword, n, n, outof))


# ---------------------------------------------------------------
# Recherche du repertoire racine commun aux différentes variables
# ---------------------------------------------------------------
logger.debug("---------------------------------------\n\n"
             "Find the common root directory to all variables\n\n")
racine = os.path.commonprefix(listreparch)
# Calcul des niveaux de repertoires a considerer
rcsplit = [elt for elt in racine.split(os.sep) if len(elt) > 0]
niveau_racine = len(rcsplit)
logger.debug("The root directory is %s (level %d)" % (racine, niveau_racine))


rep_to_erase = []
logger.debug("Initialize 'rep_to_erase' to %s" % rep_to_erase)
if len(listreparch) > 0:
    niveau_max = max([len(elt.split(os.sep)) for elt in listreparch])
    logger.debug("Compute max level: %d" % niveau_max)
    # Liste des repertoires a traiter (inclut les peres dans le cas 'delete')
    if action in ["prestage", ]:
        dernier_niveau = niveau_max
    elif action in ["delete", "tar"]:
        dernier_niveau = niveau_racine + 1
    else:
        raise CMFilesError("Unknown action %s" % action)
    logger.debug("Last level to be treated: %d" % dernier_niveau)
    for n in range(niveau_max, dernier_niveau - 1, -1):
        for rep in listreparch:
            elt = os.sep.join(rep.split(os.sep)[:n])
            if elt not in rep_to_erase:
                rep_to_erase.append(elt)
                logger.debug("Add %s to 'rep_to_treat'" % elt)


# -------------------------------------------------------
# Ecriture d'un fichier de commandes ftp pour les actions
# -------------------------------------------------------
logger.debug("---------------------------------------\n\n"
             "Write the file containing ftp directives or commands\n\n")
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
            logger.debug("Add mail directive to %s" % mail)
        else:
            logger.info("No RUNMAIL in .conf file -> you won't get a mail when migration is done")
    if action in ["prestage", ]:
        o.write('#RECURSIF=1\n')
        logger.debug("Add recursive directive to 1")
    elif action in ["tar", ]:
        o.write("#TARFILE=%s.tar\n" % racine.rstrip(os.sep))
        logger.debug("Add tarfile directive to %s" % racine.rstrip(os.sep))

    for rep in rep_to_erase:
        if action in ['delete', ]:
            o.write('mdel %s/*\n' % rep)
            o.write('del %s\n' % rep)
            o.write('rmdir %s\n' % rep)
            logger.debug("Add 'mdel %s' directive" % rep)
            logger.debug("Add 'del %s' directive" % rep)
            logger.debug("Add 'rmdir %s' directive" % rep)
        elif action in ["tar", ]:
            o.write('%s/*\n' % rep)
            logger.debug("Add '%s/*' directive" % rep)
        else:
            o.write('%s\n' % rep)
            logger.debug("Add '%s' directive" % rep)
    for r in lrestarts:
        if action in ['delete', ]:
            o.write('del ' + r + '\n')
            logger.debug("Add 'del %s' directive" % r)
        elif action in ["tar", ]:
            o.write(os.sep.join([r, "*"]) + '\n')
            logger.debug("Add '%s' directive" % os.sep.join([r, "*"]))
        else:
            o.write(r + '\n')
            logger.debug("Add '%s' directive" % r)
# Si on ne fait que tester, on s'arrête ici
if testonly:
    logger.info("Test only, stop here")
    sys.exit()
# Détermination de l'identifiant unique
if args.realms is None:
    R = "none"
else:
    R = "".join(args.realms)
if LISTDIR:
    L = "-".join(LISTDIR)
else:
    L = "none"
if PATT:
    P = PATT
else:
    P = "none"
uniqueident = EXPE + '_R' + R + '_L' + L + '_P' + P + '_F' + repr(outof)
logger.debug("Build the unique identifier %s\n" % uniqueident)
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
    logger.debug("Final unique identifier %s" % uniqueident)
    logger.debug("Target directory for demand %s" % target_directory)
    subprocess.check_call("echo 'put %s /DemandeMig/%s/%s' | ftp %s " % (fic_cmd, target_directory, uniqueident,
                                                                         archive), shell=True)
    logger.info("Migration command file uploaded on /DemandeMig/%s/%s" % (target_directory, uniqueident))
elif action in ["delete", ]:
    # S'il s'agit d'une demande de suppression
    subprocess.check_output("ftp -i %s < %s| grep -E -v -e '(operation failed|Interactive)'" % (archive, fic_cmd),
                            shell=True, stderr=sys.stdout)
    logger.debug("Delete asked...")
else:
    raise CMFilesError("Unknown action %s" % action)
# Copie de la requête si demandé
if copy_request is not None:
    migrations_dir = os.sep.join([HOME, ".migrations"])
    if not os.path.isdir(migrations_dir):
        os.makedirs(migrations_dir)
    copy_filename = os.sep.join([migrations_dir, "%s_%s" % (action, uniqueident)])
    shutil.copy(fic_cmd, copy_filename)
    logger.info("Command built and copied at %s" % copy_filename)

os.remove(fic_cmd)


# -----------------------------------------------------------------------------------------------
# Dans le cas d'un nettoyage partiel, on ne nettoie pas le fichier de relance et le fichier .conf
# -----------------------------------------------------------------------------------------------
logger.debug("---------------------------------------\n\n"
             "Stop if partial delete\n\n")
if partial_delete:
    sys.exit()

# --------------------------------------
# Nettoyage du fichier relanrc si besoin
# --------------------------------------
logger.debug("---------------------------------------\n\n"
             "Clean relanrc\n\n")
if rep_relance_in_relanrc is True:
    with open(relanrc, 'w') as f:
        for ln in lines_relan:
            lnls = ln.split()
            if len(lnls) > 1 and lnls[0] != 'PLUGINS':
                logger.info("erreur cas non prevu (%s)" % ln)
            else:
                lnls = lnls[0].split('=')
            if lnls[0] != EXPE:
                f.write(ln)


# ------------------------------------------------------------------
# Nettoyage du repertoire de relance et du FTDIR si effacement total
# ------------------------------------------------------------------
logger.debug("---------------------------------------\n\n"
             "Clean relance and ftdir directories\n\n")
if (rep_relance not in [None, "."]) and ".exp_conf" not in rep_relance:
    shutil.rmtree(rep_relance, ignore_errors=True)
if ftexp is not None:
    try:
        shutil.rmtree(ftexp)
    except:
        pass
