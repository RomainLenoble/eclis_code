#!/usr/bin/env python
# -*- coding: utf-8 -*-

from __future__ import print_function, unicode_literals, division, absolute_import

import os
import sys
import re
from argparse import ArgumentParser
import subprocess
from datetime import datetime
from datetime import timedelta

sys.path.append("/home/gmgec/mrgu/rigoudyg/eclis/V6.45")


from toolbox.assemble_and_QC.logger import get_logger, change_log_file, change_log_level

description = """
     Compare Restarts of two twin experiments to check that they are identical
"""


parser = ArgumentParser(description=description)
parser.add_argument("expid1", type=str, help="Name of reference simulation")
parser.add_argument("expid2", type=str, help="Name of repro tested simulation")
parser.add_argument("-u", "--user", type=str, help="User name which has done all simulations")
parser.add_argument("-u1", "--user1", type=str, help="User name which has done ref simulation (in case different from test simulation)")
parser.add_argument("-u2", "--user2", type=str, help="User name which has done tested simulation (in case different from ref simulation)")
parser.add_argument("-v", "--verbose", help="Use verbose mode", action="store_true")
parser.add_argument("-r", "--restart", type=int, help="Test restart 0/1 default 1", default=1)
parser.add_argument("-o", "--output", type=int, help="Test output 0/1 default 1", default=1)
parser.add_argument("-d", "--output_dir", type=str, help="ECLIS key where to find output files to be tested, default is IOXOUTARCH", default="IO.OUTARCH")
parser.add_argument("-s", "--summarize", help="Summarize tests by a simple integer 1 for high similarity 0 if not", action="store_true", default=False)

class CMFilesError(Exception):
    def __init__(self, value):
        self.value = value

    def __str__(self):
        logger = get_logger()
        logger.error(self.value)
        return "\n\n ERROR in compare_run: " + repr(self.value) + "\n\n"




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
if args.summarize :
    change_log_level("critical")
logger = get_logger()


logger.info("------------------------------------------------\n"
            "You are using the ECLIS reproductibility checker\n"
            "------------------------------------------------\n")
archive_default="hendrix.meteo.fr"
# Nom de l'expérience
EXPE1 = args.expid1
logger.debug("expid1: %s" % EXPE1)
# Nom de l'expérience
EXPE2 = args.expid2
logger.debug("expid2: %s" % EXPE2)
# Nom de l'utilisateur sur le serveur courant (dans le cas d'un déplacement, nom de l'utilisateur vers lequel
# l'expérience sera déplacée)
USER = args.user
if USER is None:
    USER = os.environ.get("USER")
    HOME = os.path.expanduser("~%s" % USER)
USER1 = args.user
USER2 = args.user
if USER1 is None:
    USER1 = USER 
if USER2 is None:
    USER2 = USER 
logger.debug("---------------------------------------\n\n"
             "Find HOME directory on current server and archive"
             "\n\n")

HOME = os.path.expanduser("~%s" % USER)

logger.debug("---------------------------------------\n\n"
             "Find the relance directory\n\n")
test_restart=args.restart
#if test_restart is None : test_restart=1 

test_output=args.output
#if test_output is None : test_output=1 


# Read the relanrc file
def find_ref_rep(EXPE, HOME) :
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
  return rep_relance

def find_conf(EXPE, HOME, name=".conf") :
  """ Find conf or his file"""
  rep_relance = find_ref_rep(EXPE, HOME)
  logger.debug("---------------------------------------\n\n"
             "Find configuration file\n\n")
  logger.debug("Check if relance directory %s exists..." % rep_relance)
  if os.path.exists(rep_relance):
      # Si le répertoire de relance existe, vérification de la disponibilité du fichier de configuration ici
      logger.debug("... Yes")
      file_conf = os.sep.join([rep_relance, EXPE + name])
      logger.debug("Check if configuration file %s exists..." % file_conf)
      if os.path.exists(file_conf):
          logger.debug("...Yes")
      else:
          logger.debug("... No")
          raise CMFilesError("Le fichier de %s (%s) n'existe pas, pas de nettoyage automatique possible" %( name[1:], file_conf))
  else:
      # Sinon, recherche du fichier de configuration en local
      logger.debug("... No")
      logger.warning("Je ne trouve pas le repertoire de relance dans relanrc, je cherche le fichier %s en local"%name[1:])
      rep_relance = '.'
      file_conf = os.sep.join([rep_relance, EXPE + name])
      logger.debug("Check if configuration file %s exists..." % file_conf)
      if os.path.exists(file_conf):
          logger.debug("... Yes")
      else:
          logger.debug("... No")
          # Sinon, recherche dans $HOME/.exp_conf
          rep_relance = os.sep.join([HOME, ".exp_conf"])
          logger.info("Je ne trouve pas le fichier %s en local, je cherche dans %s" % (name[1:],rep_relance))
          file_conf = os.sep.join([rep_relance, EXPE + name])
          logger.debug("Check if configuration file %s exists..." % file_conf)
          if os.path.exists(file_conf):
              logger.debug("... Yes")
          else:
              logger.debug("... No")
              raise CMFilesError("Le fichier de %s (%s) n'existe pas, pas de nettoyage automatique possible" % (name[1:],file_conf))
  return file_conf

def expand_dir(DIR, USER) :
  """ expand directory name correctly """
  archive_home = "~%s" %USER
  tmp_rep = DIR.strip().strip("'").strip('"').strip("'")
  if tmp_rep.startswith("~/"): tmp_rep = tmp_rep[2:]
  if len(tmp_rep) > 0:
     if not tmp_rep.startswith(os.sep) and not tmp_rep.startswith("~"):
          tmp_rep = os.sep.join([archive_home, tmp_rep])
  return tmp_rep
 
def read_rest_in_conf (EXPE, USER) :
  """ Read restart names in conf"""
  HOME = os.path.expanduser("~%s" % USER)
  file_conf = find_conf(EXPE, HOME)
  logger.debug("---------------------------------------\n\n"
             "Read the configuration file\n\n")
  with open(file_conf) as f:
      lines = f.readlines()
  rep_restarts = []
  dict_rest = dict()
  for ln in lines:
    lnls = ln.split()
    if len(lnls) < 1:
        pass
    elif len(lnls) > 1 and lnls[0][0] != '#':
        # logger.info("Nota: syntaxe non geree sur la ligne : %s" % lnls)
        pass
    else :
        resgen_pattern = re.compile(r"^(?P<key>\w*RESGEN)=(?P<value>.*)$")
        test_resgen = resgen_pattern.match(ln.strip())
        if test_resgen:
           key = test_resgen.groupdict()["key"]
           value = test_resgen.groupdict()["value"]
           logger.debug("Find key %s and value %s" % (key, value))
           realm_name = key[:3]
           for lm in lines:
               if re.match("^" + realm_name + r'.*RESARCH', lm):
                     lin = lm.split()
                     tmp_rep = lin[0].split('=')[1]
                     tmp_rep = expand_dir(tmp_rep, USER)
                     dict_rest[key]=(value,tmp_rep)
  return dict_rest

def read_in_conf(EXPE,USER,PATTERN) :
  """ Read elt PATTERN in conf"""
  HOME = os.path.expanduser("~%s" % USER)
  ARCHIVE_HOME = "~%s" % USER
  file_conf = find_conf(EXPE, HOME)
  logger.debug("---------------------------------------\n\n"
             "Read the configuration file\n\n")
  with open(file_conf) as f:
      lines = f.readlines()
  result = []
  for ln in lines:
    lnls = ln.split("=")
    if len(lnls) < 1:
        pass
    elif len(lnls) > 1 and lnls[0][0] != '#':
        # logger.info("Nota: syntaxe non geree sur la ligne : %s" % lnls)
        if re.match(PATTERN+"=", lnls[0]+"=") : result.append(lnls[1].split('\n')[0])
  if len(result) > 1 :
     result=list(elt for elt in result if elt not in  ['""','" "'])
  if len(result) > 1 :
     print(result)
     print("there a several keys correponding to %s: please clarify"%PATTERN)
  if len(result) == 0 : results=['']
  return result[0]

def read_final_date(EXPE, USER) :
  """ Read date reached by experiment in his"""
  final_date = None
  HOME = os.path.expanduser("~%s" % USER)
  file_his = find_conf(EXPE, HOME, name='_his')
  f = open(file_his)
  for ln in f.readlines() :
     lnls = ln.split()
     if len(lnls) < 1:
         pass
     elif len(lnls) > 1 and lnls[0][0] != '#':
         if lnls[0] == 'DAFC' :
            final_date = lnls[1]
            final_date = datetime.strptime(final_date,"%Y%m%d")
  return final_date

def replace_date_in_restart(dico, restart_date) :
    """ Replace patterns by date reached in restart names"""
    dico_rest = dict()
    for key, (patt, path) in dico.items() :
        rest_name = re.sub("_DDDD_", restart_date.strftime("%Y%m%d"), patt)
        rest_name = re.sub("_NUMPROC", "", rest_name)
        dico_rest[key] = (rest_name, path)
    return dico_rest

tmpdir = '%s/eclis_compare/%s_%s/'%(os.environ.get('TMPDIR'),EXPE1, EXPE2)
os.makedirs(tmpdir, exist_ok=True)

def get_last_restarts(EXPE, USER, fic_cmd='ftp.in') :
  """ retrieve last restarts on archive """
  dico = read_rest_in_conf(EXPE, USER)
  last_date = read_final_date(EXPE, USER)
  if last_date is not None : 
    restart_date = last_date+timedelta(days=1)
    dicto_rests = replace_date_in_restart(dico, restart_date)
    archive = read_in_conf(EXPE, USER, "ARCHIVE") 
    if archive is None : archive=archive_default
    tmpexp = "%s/%s"%(tmpdir, EXPE)
    os.makedirs(tmpexp, exist_ok=True)
    o = open("%s/%s"%(tmpexp,fic_cmd), 'w')
    for key in dicto_rests.keys() :
      file_name, path =  dicto_rests[key]
      o.write('get %s/%s %s/%s\n'%(path, file_name, tmpexp, file_name))
      dicto_rests[key] = "%s/%s"%(tmpexp, file_name)
    o.close()
    logger.debug("---------------------------------------\n\n"
             "Get restart files %s on %s\n\n"%(EXPE, archive))
    subprocess.check_output("ftp -i %s < %s/%s" % (archive, tmpexp, fic_cmd),
                          shell=True, stderr=sys.stdout)
    return  dicto_rests

def get_last_out(EXPE, USER, fic_cmd='ftp.in') :
   """ retrieve last output file on archive """
   outdir = read_in_conf(EXPE, USER, args.output_dir) 
   outdir = expand_dir(outdir, USER)
   archive = read_in_conf(EXPE, USER, "ARCHIVE")
   if archive is None : archive=archive_default
   # get last file listed name
   fic_ls = 'ftp.ls' ; fic_lsout='lsout'
   tmpexp = "%s/%s"%(tmpdir, EXPE)
   o = open("%s/%s"%(tmpexp,fic_ls), 'w')
   o.write('ls %s\n'%outdir)
   o.close()
   # get this last file
   output = subprocess.check_output('ftp -i %s < %s/%s > %s/%s'%(archive, tmpexp, fic_ls, tmpexp, fic_lsout),
                                     shell=True, stderr=sys.stdout)
   nbfilout = subprocess.check_output('wc -l %s/%s'%(tmpexp, fic_lsout), shell=True, stderr=sys.stdout)
   nbfilout = nbfilout.decode("utf-8")
   nbfilout = int(nbfilout.split(' ')[0])
   lastfile = subprocess.check_output('cat %s/%s |tail -1 | awk \' {printf($9)}\''%(tmpexp, fic_lsout),
                                     shell=True, stderr=sys.stdout)
   lastfile = lastfile.decode("utf-8")
   if len(lastfile) > 0:
     o = open("%s/%s"%(tmpexp,fic_cmd), 'w')
     o.write('get %s %s/%s\n'%(lastfile, tmpexp, os.path.basename(lastfile)))
     o.close()
     logger.debug("---------------------------------------\n\n"
             "Get output file %s for %s\n\n"%(os.path.basename(lastfile),EXPE))
     subprocess.check_output("ftp -i %s < %s/%s" % (archive, tmpexp, fic_cmd), shell=True, stderr=sys.stdout)
   else :
     sys.exit('ERROR : Output not available for %s on %s'%(EXPE, outdir))
   return nbfilout, "%s/%s"%(tmpexp,os.path.basename(lastfile))

def compar_nc(file1, file2) :
   import netCDF4
   logger.debug("Comparing %s and %s"%(file1, file2))
   differ = 0
   ncr1 = netCDF4.Dataset(file1)
   ncr2 = netCDF4.Dataset(file2)   
   var1 = ncr1.variables
   var2 = ncr2.variables
   listvar1 = var1.keys()
   listvar2 = var2.keys()
   if set(listvar1) != set(listvar2) :
      logger.info("Output file tested ----- List of variables different :\n")
      logger.info("%s list= %s"%(os.path.basename(file1), listvar1.join(" ")))
      logger.info("%s list= %s"%(os.path.basename(file2), listvar2.join(" ")))
      differ = 1
   else :
      logger.info("Output file tested : %s\n"%os.path.basename(file1))
      for var in list(listvar1) :
        try :
          diff = ncr2.variables[var][...] - ncr1.variables[var][...]
        except :
          logger.info("%s not checked"%var)
        else :
          if diff.min() != 0. and diff.max() != 0. : 
            logger.info("%s differ"%var)
            logger.debug("%s min=%f and max=%s"%(os.path.basename(file1), diff.min(), diff.max()))
            differ = 1
          else :
            logger.info("%s ok" %var)
   return differ

def compar_header_nc(file1, file2) :
    """compare the header as given by ncdump -h"""
    differ = 0
    file1_h=file1.replace('.nc','.head')
    file2_h=file2.replace('.nc','.head')
    subprocess.check_output("ncdump -h %s > %s"%(file1, file1_h),
                            shell=True, stderr=sys.stdout)
    subprocess.check_output("ncdump -h %s > %s"%(file2, file2_h),
                            shell=True, stderr=sys.stdout)
    nblinediff = subprocess.check_output('diff %s %s |grep "^>" |wc -l'%(file1_h,file2_h),
                            shell=True, stderr=sys.stdout)
    nblinediff = int(nblinediff.decode("utf-8"))
    nblineheader1 = subprocess.check_output('cat %s |wc -l'%file1_h,shell=True, stderr=sys.stdout)
    #nblineheader2 = subprocess.check_output('cat %s |wc -l'%file2_h,shell=True, stderr=sys.stdout)
    nblineheader1 = int(nblineheader1.decode("utf-8"))
    #nblineheader2 = int(nblineheader2.decode("utf-8"))
    percent_change = nblinediff*100./nblineheader1
    logger.info("%i lines differ in header of netcdf files over %i (%3.0f%%)"%(nblinediff,nblineheader1,percent_change))
    if percent_change > 5 : differ = 1
    return differ

#  Comparaison des restarts 2 à 2, il se peut que certains restarts n'aient pas ete recuperes, dans ce cas les 2 expe ne doivent pas  en voir pour que la comparaison soit ok
#   == Restarts comparison
#
# Recupere les restarts
differ = 0
if test_restart == 1 :
  rest1 = get_last_restarts(EXPE1, USER1)
  rest2 = get_last_restarts(EXPE2, USER2)
  for key, file1 in rest1.items() :
   if os.path.exists(file1) and os.path.isfile(file1) :
     if key not in rest2.keys() :
        sys.exit("%s does not have a file called %s"%(EXPE2, file1))
     else :
        file2 = rest2[key]
     if not(os.path.exists(file2)) : 
        sys.exit("Restarts file %s not present in %s whereas present in ref experiment %s"%(os.path.basename(file2),EXPE2,EXPE1)) 
     else :
      if file1[-3:] != "tar" :
        logger.debug("Compare %s and %s"%(file1, file2))
        output= subprocess.check_output('cmp -l %s %s | wc -l'%(file1,file2),
                          shell=True, stderr=sys.stdout)
        if int(output) > 10 : 
             logger.info("%s %i lines differ"%(os.path.basename(file1), int(output)))
        else :
             logger.info("%s %i = ok"%(os.path.basename(file1), int(output)))
             differ = 1
      else :
        logger.info("%s is a tarfile, not tested"%os.path.basename(file1))

#   == Output file comparisons
#   take the last file in iox/output (only read IOXOUTARCH in .conf file, nothing more)
#   normally should match 
if test_output == 1 :
  nbout1, lfile1 = get_last_out(EXPE1, USER1) 
  nbout2, lfile2 = get_last_out(EXPE2, USER2) 
  if nbout2 != nbout1 : 
     logger.info("Nb of output files different \n  %s produced %i\n  %s produced %i\n"%(EXPE1, nbout1, EXPE2, nbout2))
     differ = 1
  else :
     logger.info("Equal Nb of output files (%i)= ok"%nbout1)
  diff = compar_nc(lfile1, lfile2)
  differ = max(diff, differ)
  diff = compar_header_nc(lfile1, lfile2)
  differ = max(diff, differ)

if args.summarize :
  if differ != 0 : logger.critical("Experiments different")
