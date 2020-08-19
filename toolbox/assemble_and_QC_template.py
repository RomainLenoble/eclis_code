"""
Perform assemble and QC.
"""
#MTOOL set bangline=${MTOOL_PYTHON_INTERPRETER}
#MTOOL set pycoding=utf-8
#MTOOL set eclis=${ECLIS}

#MTOOL autolog
#MTOOL autoclean
#MTOOL setconf files=targets.[this:host]
#MTOOL set jobname=${EXPID}_postpro
#MTOOL set jobtag=[this:jobname]
#MTOOL set use_other_account=${USE_OTHER_ACCOUNT}
#MTOOL set other_account=${ACCOUNT}

#MTOOL set elapsfront=${ELAPSFRONT_AQC}
#MTOOL set memfront=${MEMFRONT_AQC}
#MTOOL set nn=${NN_AQC}
#MTOOL set nprocs=${NPROC_AQC}
#MTOOL set nprocs_per_node=${NNP_AQC}
#MTOOL set ntasks_per_core=${TASKSPN_AQC}
#MTOOL set elaps=${ELAPS_AQC}
#MTOOL set mem=${MEM_AQC}
#MTOOL set queue=${QUEUE_AQC}
#MTOOL set qos=${QOS_AQC}

#MTOOL configure submitcmd=sbatch


#MTOOL common


import os
import shutil
import six
import sys

sys.path.append(${ECLIS})

from toolbox.assemble_and_QC.utilities import add_to_transfer_file, add_content_to_transfer_file
from toolbox.assemble_and_QC.mail_sender import send_mail
from toolbox.assemble_and_QC.quality_control_checker import perform_nctime, perform_prepare, perform_PNQC
from toolbox.assemble_and_QC.post_processing import perform_post_processing
from toolbox.assemble_and_QC.archive_get import get_datafiles_from_archive
from toolbox.assemble_and_QC.transpose import do_transpose
from toolbox.assemble_and_QC.ncrcat import ncrcat
from toolbox.assemble_and_QC.archive_put import do_transfer
from toolbox.assemble_and_QC.logger import change_log_level, change_log_file


########################################################################################
# Initialize variables
########################################################################################
logger = change_log_file(default=True)
logger.info("Initialize useful variables that will be used...")
verbose = ${verbose}  # Active verbose mode?
if verbose:
    change_log_level("debug")
logger.debug("verbose: %s" % verbose)
maxproc = ${maxproc}  # Assemble and quality control max proc
logger.debug("maxproc: %s" % maxproc)
maxproc_ftput = ${maxproc_ftput}  # Assemble and quality control max proc for ftput
logger.debug("maxproc_ftput: %s" % maxproc_ftput)
hdl = ${HDL}  #
logger.debug("hdl: %s" % hdl)
project = ${PROJECT}  # The project for which the data files are produced
logger.debug("project: %s" % project)
testing = ${testing}  # Do not do the job, just write what would have been done
logger.debug("testing: %s" % testing)
on_fly = ${on_fly}  # Is post-processing launched on the fly?
logger.debug("on_fly: %s" % on_fly)
max_trials = ${max_trials}  # Max trials for ftput
logger.debug("max_trials: %s" % max_trials)
log = ${LOG}  # Output file
logger.debug("log: %s" % log)

user = ${user}  # User who does the post-processing
logger.debug("user: %s" % user)
archive_user = ${archive_user}  # User to be used on the archive server, if different from user
if archive_user is None:
    archive_user = user
logger.debug("archive_user: %s" % archive_user)
ftserv_user = ${ftserv_user}  # User to be used on the archive server, if different from user
if ftserv_user is None:
    ftserv_user = user
logger.debug("ftserv_user: %s" % ftserv_user)
archive_server = ${archive_server}  # Archive server to be used
logger.debug("archive_server: %s" % archive_server)
init_mail = ${RUNMAIL}  # Mail to which info on the run of assemble and QC should be sent
if len(init_mail) == 0:
    init_mail = None
logger.debug("init_mail: %s" % init_mail)

expid = ${EXPID}  # Id of the experiment
logger.debug("expid: %s" % expid)
begin_date = ${begin_date}  # Begin date of the data to post-process
end_date = ${end_date}  # End date of the data to post-process
# Correct input dates if needed
if isinstance(begin_date, six.string_types) and (len(begin_date) == 0 or begin_date == "None"):
    begin_date = None
if isinstance(end_date, six.string_types) and (len(end_date) == 0 or end_date == "None"):
    end_date = None
logger.debug("begin_date: %s" % begin_date)
logger.debug("end_date: %s" % end_date)
patterns = ${patterns}  # Patterns to be treated
logger.debug("patterns: %s" % patterns)

dont_send = ${DONT_SEND}  # For the rare case one doesn't want to archive post-processed files
logger.debug("dont_send: %s" % dont_send)
if dont_send:
    mail = None
else:
    mail = init_mail
logger.debug("mail: %s" % mail)
l_save_originals = ${LSAVEORIGINALS}  # If working with data from local dir, default is to save a copy after assembling (if any) and before post-pro
logger.debug("l_save_originals: %s" % l_save_originals)
dont_save_list = ${DONT_SAVE_LIST}  # File containing the list of files not to save
if dont_save_list == "None":
    dont_save_list = None
logger.debug("dont_save_list: %s" % dont_save_list)
dont_save_dir = ${DONT_SAVE_DIR}  # Directory in which files not to save will be moved
if dont_save_dir == "None":
    dont_save_dir = None
logger.debug("dont_save_dir: %s" % dont_save_dir)

ioxkeepdir = ${IOXKEEPDIR}  # Local dir containing simulation output (can be "" -> get data from IOXOUTARCH)
if ioxkeepdir is not None and (not os.path.isdir(ioxkeepdir) or len(os.listdir(ioxkeepdir)) == 0):
    ioxkeepdir = None
logger.debug("ioxkeepdir: %s" % ioxkeepdir)
ioxoutarch = ${IOXOUTARCH}  # Archive server input dir (if IOXKEEPDIR is empty) and default output dir
altoutarch = ${ALTOUTARCH}  # Archive server output dir (optional, default is IOXOUTARCH)
logger.debug("altoutarch: %s" % altoutarch)
if altoutarch is None:
    outarch = ioxoutarch
else:
    outarch = altoutarch
logger.debug("outarch: %s" % outarch)
workdir = ${WORKDIR}  # Directory in which the treatment will be done
logger.debug("workdir: %s" % workdir)
reldir = ${RELDIR}  # Relance directory
logger.debug("reldir: %s" % reldir)
raz_datadir = ${RAZ_DATADIR}  # When getting files from hendrix, default is to re-use already dowloaded data
logger.debug("raz_datadir: %s" % raz_datadir)
can_erase_datadir = ${CAN_ERASE_DATADIR}  # Can the data directory be deleted once assemble and QC is finished?
logger.debug("can_erase_datadir: %s" % can_erase_datadir)

must_ncrcat = ${must_ncrcat}  # Should we assemble data from subdirs before any other task?
logger.debug("must_ncrcat: %s" % must_ncrcat)
carry_on_ncrcat = ${carry_on_ncrcat}  # Should a begun ncr-catting be carried on?
logger.debug("carry_on_ncrcat: %s" % carry_on_ncrcat)
split_freq = ${split_freq}  # Either a file telling which split duration per (variable,table) or a MAXSIZE (Mbytes)
logger.debug("split_freq: %s" % split_freq)
upostpro = ${upostpro}  # Script implementing datafiles post-processing
logger.debug("upostpro: %s" % upostpro)
pre_upostpro = ${pre_upostpro}  # Script implementing datafiles post-processing before ncrcatting
logger.debug("pre_upostpro: %s" % pre_upostpro)

QC_is_blocking = ${QC_is_blocking}  # Should the quality control check be blocking or not?
logger.debug("QC_is_blocking: %s" % QC_is_blocking)
NCTIME = ${NCTIME}  # NCTIME quality control script to be used
logger.debug("NCTIME: %s" % NCTIME)
nctime_excluded_files = ${nctime_excluded_files}  # Files that should be excluded from nctime launch
logger.debug("nctime_excluded_files: %s" % nctime_excluded_files)
nctime_max_proc = ${nctime_max_proc}  # Max proc number for NCTIME
logger.debug("nctime_max_proc: %s" % nctime_max_proc)
PrePARE = ${PrePARE}  # PrePARE script to be used
logger.debug("PrePARE: %s" % PrePARE)
prepare_excluded_files = ${prepare_excluded_files}  # Files that should be excluded from prepare launch
logger.debug("prepare_excluded_files: %s" % prepare_excluded_files)
lfix_stdnames = ${lfix_stdnames}  #
logger.debug("lfix_stdnames: %s" % lfix_stdnames)
PNQC = ${PNQC}  # PNQC script to be used
logger.debug("PNQC: %s" % PNQC)


sji = "[this:count]"
logger.debug("sji: %s" % sji)

if os.path.isdir(reldir):
    listings = os.sep.join([reldir, "listings"])
else:
    listings = reldir
logger.debug("listings: %s" % listings)

tmp_ftput_dir = os.sep.join([os.environ["FTDIR"], "{}_{}".format(expid, sji)])
logger.debug("tmp_ftput_dir: %s" % tmp_ftput_dir)
listings_arch_dir = os.sep.join([outarch, ".."])
logger.debug("listings_arch_dir: %s" % listings_arch_dir)
tmp_originals_ftput_dir = os.sep.join([tmp_ftput_dir, "output_originals"])
logger.debug("tmp_originals_ftput_dir: %s" % tmp_originals_ftput_dir)
output_originals_archive_dir = os.sep.join([outarch, "..", "output_originals"])
logger.debug("output_originals_archive_dir: %s" % output_originals_archive_dir)


files_to_save = os.sep.join([listings, "files_to_save.{}".format(sji)])
logger.debug("files_to_save: %s" % files_to_save)
listings_to_save = os.sep.join([listings, "listings_to_save.{}".format(sji)])
logger.debug("listings_to_save: %s" % listings_to_save)

if ioxoutarch.startswith("~"):
    ioxoutarch = ioxoutarch.replace("~", "/home/{}".format(archive_user), 1)
logger.debug("ioxoutarch: %s" % ioxoutarch)

datadir = ${DATADIR}  # Directory in which the data will be placed on the current server
if ioxkeepdir is None and datadir is None:
    datadir = os.sep.join([workdir, "postpro{}".format(ioxoutarch.replace(os.sep, "%"))])
elif ioxkeepdir is not None and datadir is None and not must_ncrcat:
    datadir = ioxkeepdir
elif ioxkeepdir is not None and datadir is None and must_ncrcat:
    datadir = os.sep.join([ioxkeepdir, "assembled"])
logger.debug("datadir: %s" % datadir)

vtdirs_file = os.sep.join([datadir, "vtdirs_list_{}".format(sji)])
logger.debug("vtdirs_file: %s" % vtdirs_file)

# Define the output file
os.environ["MTOOL_STEP_LOGFILE"] = os.sep.join([listings, "assemble_and_QC.out"])


#---------------------------------------------------------------------------------------
# From this part, the script is launched on a transfer node
#---------------------------------------------------------------------------------------
#MTOOL step id=ftget target=[this:frontend] proftag=cnrm-cm
########################################################################################
# Create the different directories
########################################################################################
logger.info("Create useful directories...")
os.makedirs(tmp_ftput_dir)
os.makedirs(tmp_originals_ftput_dir)

########################################################################################
# Get data from the archive server
########################################################################################
if ioxkeepdir is None:
    logger.info("Get data from the archive server...")
    ftget_log = os.sep.join([listings, "ftget.out.{}".format(sji)])
    logger.info("See dedicated log file for more information: %s" % ftget_log)
    change_log_file(ftget_log)
    get_datafiles_from_archive(datadir=datadir, ioxoutarch=ioxoutarch, archive_server=archive_server,
                               ftuser=ftserv_user, patterns=patterns, raz_datadir=raz_datadir,
                               verbose=verbose, max_trials=max_trials, max_procs=maxproc_ftput,
                               archive_user=archive_user)
    change_log_file(default=True)
    add_to_transfer_file(current_file=ftget_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

########################################################################################
# Data are already on the current server and no ncrcat is needed
# Should be the case of purely incremental runs, or of a provided args.datadir holding already assembled files
# If args.l_save_originals, save the originals file on the archive server
########################################################################################
elif not must_ncrcat:
    logger.info("Data is already on the current server and don't need to be concatenate...")
    if l_save_originals:
        add_content_to_transfer_file(directory=datadir, archive_dir=output_originals_archive_dir,
                                     transfert_file=files_to_save, patterns=patterns)

########################################################################################
# Data are already on the current server and ncrcat must be done
# On transfer node, only assembling and fix fields treatment will be done
########################################################################################
else:
    logger.info("Data is already on the current server and concatenation is needed...")
    if not os.path.isdir(datadir):
        os.makedirs(datadir)
    transpose_log = os.sep.join([listings, "transpose.out.{}".format(sji)])
    logger.info("See dedicated log file for more information: %s" % transpose_log)
    change_log_file(transpose_log)
    vtdirs = do_transpose(input_dir=ioxkeepdir, output_dir=datadir, log=transpose_log, carry_on=carry_on_ncrcat,
                          raz=raz_datadir, on_fly=on_fly, sji=sji, patterns=patterns, begin_date=begin_date,
                          end_date=end_date, maxproc=maxproc, postpros=upostpro, project=project, verbose=verbose)
    change_log_file(default=True)
    add_to_transfer_file(current_file=transpose_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)
    add_content_to_transfer_file(directory=os.sep.join([datadir, "fixed_fields"]), archive_dir=outarch,
                                 transfert_file=files_to_save, patterns=patterns)
    if not carry_on_ncrcat and os.path.isfile(vtdirs_file):
        os.remove(vtdirs_file)
    with open(vtdirs_file, "a") as vtdirs_fic:
        vtdirs_fic.write("\n".join(vtdirs))


########################################################################################
# If there are files to be stored on the archive server, do it
########################################################################################
logger.info("Transfer files to the archive server if needed...")
transfer_1_files_log = os.sep.join([listings, "ftput_1_files.out.{}".format(sji)])
logger.info("See dedicated log file for more information: %s" % transfer_1_files_log)
change_log_file(transfer_1_files_log)
if os.path.exists(files_to_save):
    with open(files_to_save, "r") as files_to_save_fic:
        content = files_to_save_fic.readlines()
        content = [line for line in content if len(line.strip()) > 0]
    anything_to_transfer = len(content) > 0
    if anything_to_transfer:
        do_transfer(files_list=files_to_save, mail=mail, max_trials=max_trials, ftuser=ftserv_user,
                    ftarchive=archive_server, expid=expid, step="save originals", log=transfer_1_files_log,
                    verbose=verbose, max_procs=maxproc_ftput, archive_user=archive_user,
                    remove_files=not(ioxkeepdir is not None and not must_ncrcat))
        add_to_transfer_file(current_file=transfer_1_files_log, archive_dir=listings_arch_dir,
                             transfert_file=listings_to_save)
change_log_file(default=True)
transfer_1_listings_log = os.sep.join([listings, "ftput_1_listings.out.{}".format(sji)])
logger.info("See dedicated log file for more information: %s" % transfer_1_listings_log)
change_log_file(transfer_1_listings_log)
if os.path.isfile(listings_to_save):
    with open(listings_to_save, "r") as listings_to_save_fic:
        content = listings_to_save_fic.readlines()
        content = [line for line in content if len(line.strip()) > 0]
    anything_to_transfer = len(content) > 0
    if anything_to_transfer:
        do_transfer(files_list=listings_to_save, mail=mail, max_trials=max_trials, ftuser=ftserv_user,
                    ftarchive=archive_server, expid=expid, step="save originals", log=transfer_1_listings_log,
                    remove_files=False, verbose=verbose, archive_user=archive_user, max_procs=maxproc_ftput)
        add_to_transfer_file(current_file=transfer_1_listings_log, archive_dir=listings_arch_dir,
                             transfert_file=listings_to_save)
change_log_file(default=True)

#---------------------------------------------------------------------------------------
# From this part, the script is launched on a compute node
#---------------------------------------------------------------------------------------
#MTOOL step id=compute target=[this:cpunodes] proftag=cnrm-cm

if ioxkeepdir is not None and must_ncrcat:
    logger.info("Read the file containing the list of directories to be treated...")
    if os.path.isfile(vtdirs_file):
        with open(vtdirs_file, "r") as vtdirs_fic:
            vtdirs = vtdirs_fic.read()
            vtdirs = vtdirs.split("\n")
            vtdirs = [d for d in vtdirs if len(d) > 0]
        os.remove(vtdirs_file)
    else:
        logger.error("Could not find vtdirs: %s" % vtdirs)
        raise Exception("Could not find vtdirs: %s" % vtdirs)

########################################################################################
# Concatenate the originals files if needed
# The files are directly produced in tmp_ftput_dir
########################################################################################
if ioxkeepdir is not None and must_ncrcat and pre_upostpro is not None and l_save_originals:
    logger.info("Concatenate the original files...")
    originals_ncrcat_log = os.sep.join([listings, "ncrcat.out.{}".format(sji)])
    logger.info("See dedicated log file for more information: %s" % originals_ncrcat_log)
    change_log_file(originals_ncrcat_log)
    ncrcat(input_dirs=vtdirs, output_dir=tmp_originals_ftput_dir, log=originals_ncrcat_log, sji=sji,
           split_freqs=split_freq, patterns=patterns, hdl=hdl, testing=testing, maxproc=maxproc, verbose=verbose,
           mail=mail, expid=expid)
    change_log_file(default=True)
    add_content_to_transfer_file(directory=tmp_originals_ftput_dir, archive_dir=output_originals_archive_dir,
                                 transfert_file=files_to_save, patterns=patterns)
    add_to_transfer_file(current_file=originals_ncrcat_log, archive_dir=listings_arch_dir,
                         transfert_file=listings_to_save)

########################################################################################
# Perform post-processing (before ncrcat)
########################################################################################
if pre_upostpro is not None:
    logger.info("Perform pre-ncrcat post-processing...")
    pre_upostpro_log = os.sep.join([listings, "pre_postpro.out.{}".format(sji)])
    logger.info("See dedicated log file for more information: %s" % pre_upostpro_log)
    change_log_file(pre_upostpro_log)
    if ioxkeepdir is not None and must_ncrcat:
        for vtdir in vtdirs:
            perform_post_processing(upostpro=pre_upostpro, datadir=vtdir, expid=expid, listings=listings,
                                    maxproc=maxproc, sji=sji, log=pre_upostpro_log)
    else:
        perform_post_processing(upostpro=pre_upostpro, datadir=datadir, expid=expid, listings=listings, maxproc=maxproc,
                                    sji=sji, log=pre_upostpro_log)
    change_log_file(default=True)
    add_to_transfer_file(current_file=pre_upostpro_log, archive_dir=listings_arch_dir,
                         transfert_file=listings_to_save)

########################################################################################
# Concatenate the post-processed files if needed
########################################################################################
if ioxkeepdir is not None and must_ncrcat:
    logger.info("Concatenate the files...")
    ncrcat_log = os.sep.join([listings, "ncrcat.out.{}".format(sji)])
    logger.info("See dedicated log file for more information: %s" % ncrcat_log)
    change_log_file(ncrcat_log)
    ncrcat(input_dirs=vtdirs, output_dir=datadir, log=ncrcat_log, sji=sji, split_freqs=split_freq, patterns=patterns,
           hdl=hdl, testing=testing, maxproc=maxproc, verbose=verbose, mail=mail, expid=expid)
    change_log_file(default=True)
    add_to_transfer_file(current_file=ncrcat_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

########################################################################################
# Perform post-processing (after ncrcat)
########################################################################################
if upostpro is not None:
    logger.info("Perform post-processing...")
    upostpro_log = os.sep.join([listings, "postpro.out.{}".format(sji)])
    logger.info("See dedicated log file for more information: %s" % upostpro_log)
    change_log_file(upostpro_log)
    perform_post_processing(upostpro=upostpro, datadir=datadir, expid=expid, listings=listings, maxproc=maxproc,
                            sji=sji, log=upostpro_log)
    change_log_file(default=True)
    add_to_transfer_file(current_file=upostpro_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

########################################################################################
# QC steps
########################################################################################
logger.info("Perform Quality Control check...")

if NCTIME is not None:
    logger.info("Perform NCTIME check...")
    nctime_log = os.sep.join([listings, "nctime.out.{}".format(sji)])
    logger.info("See dedicated log file for more information: %s" % nctime_log)
    change_log_file(nctime_log)
    perform_nctime(nctime=NCTIME, datadir=datadir, log=nctime_log, nctime_excluded_files=nctime_excluded_files,
                   nctime_max_proc=nctime_max_proc, maxproc=maxproc, process_axis_ckeck=must_ncrcat,
                   fatal=QC_is_blocking)
    change_log_file(default=True)
    add_to_transfer_file(current_file=nctime_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

if PrePARE is not None:
    logger.info("Perform PrePARE check...")
    prepare_log = os.sep.join([listings, "prepare.out.{}".format(sji)])
    logger.info("See dedicated log file for more information: %s" % prepare_log)
    change_log_file(prepare_log)
    perform_prepare(prepare=PrePARE, datadir=datadir, log=prepare_log, maxproc=maxproc,
                    prepare_excluded_files=prepare_excluded_files, lfix_stdnames=lfix_stdnames, fatal=QC_is_blocking)
    change_log_file(default=True)
    add_to_transfer_file(current_file=prepare_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

if PNQC is not None:
    logger.info("Perform PNQC check...")
    pnqc_log = os.sep.join([listings, "pnqc.out.{}".format(sji)])
    logger.info("See dedicated log file for more information: %s" % pnqc_log)
    change_log_file(pnqc_log)
    perform_PNQC(PNQC=PNQC, datadir=datadir, log=pnqc_log, maxproc=10)
    change_log_file(default=True)
    add_to_transfer_file(current_file=pnqc_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

#---------------------------------------------------------------------------------------
# From this part, the script is launched on a transfer node
#---------------------------------------------------------------------------------------
#MTOOL step id=ftput   target=[this:frontend] proftag=cnrm-cm

########################################################################################
# Discard erroneous files from transfer
########################################################################################
if dont_save_list is not None:
    logger.info("Discard erroneous files from transfer...")
    if dont_save_dir is None:
        dont_save_dir = os.sep.join([datadir, "NotSaved"])
    logger.info("Filtering out erroneous files list (from %s) towards dir %s" % (dont_save_list, dont_save_dir))
    with open(dont_save_list, "r") as fic:
        for line in fic.readlines():
            shutil.move(line, dont_save_dir)

########################################################################################
# Add output files to the list of files to transfer
########################################################################################
if not dont_send:
    logger.info("List files to be transfered...")
    add_content_to_transfer_file(directory=datadir, archive_dir=outarch, transfert_file=files_to_save, patterns=patterns)

########################################################################################
# If there are files to be stored on the archive server, do it
########################################################################################
logger.info("Transfer useful files...")
transfer_2_files_log = os.sep.join([listings, "ftput_2_files.out.{}".format(sji)])
logger.info("See dedicated log file for more information: %s" % transfer_2_files_log)
change_log_file(transfer_2_files_log)
if os.path.isfile(files_to_save):
    with open(files_to_save, "r") as files_to_save_fic:
        content = files_to_save_fic.readlines()
        content = [line for line in content if len(line.strip()) > 0]
        anything_to_transfer = len(content) > 0
    if anything_to_transfer:
        do_transfer(files_list=files_to_save, mail=mail, max_trials=max_trials, ftuser=ftserv_user,
                    ftarchive=archive_server, expid=expid, step="save post-processed", log=transfer_2_files_log,
                    verbose=verbose, max_procs=maxproc_ftput, remove_files=can_erase_datadir, archive_user=archive_user)
        add_to_transfer_file(current_file=transfer_2_files_log, archive_dir=listings_arch_dir,
                             transfert_file=listings_to_save)
change_log_file(default=True)
transfer_2_listings_log = os.sep.join([listings, "ftput_2_listings.out.{}".format(sji)])
logger.info("See dedicated log file for more information: %s" % transfer_2_listings_log)
change_log_file(transfer_2_listings_log)
if os.path.isfile(listings_to_save):
    with open(listings_to_save, "r") as listings_to_save_fic:
        content = listings_to_save_fic.readlines()
        content = [line for line in content if len(line.strip()) > 0]
        anything_to_transfer = len(content) > 0
    if anything_to_transfer:
        do_transfer(files_list=listings_to_save, mail=mail, max_trials=max_trials, ftuser=ftserv_user,
                    ftarchive=archive_server, expid=expid, step="save post-processed", log=transfer_2_listings_log,
                    remove_files=False, verbose=verbose, max_procs=maxproc_ftput, archive_user=archive_user)
        add_to_transfer_file(current_file=transfer_2_listings_log, archive_dir=listings_arch_dir,
                             transfert_file=listings_to_save)
        do_transfer(files_list=listings_to_save, max_trials=max_trials, ftuser=ftserv_user, ftarchive=archive_server,
                    expid=expid, step="save post-processed", remove_files=False, verbose=verbose,
                    archive_user=archive_user, max_procs=maxproc_ftput)
change_log_file(default=True)

########################################################################################
# Perform house keeping if needed
########################################################################################
logger.info("Perform some house keeping...")
if can_erase_datadir:
    os.chdir(os.sep)
    shutil.rmtree(datadir)
shutil.rmtree(tmp_ftput_dir)

########################################################################################
# Send the final mail
########################################################################################
logger.info("Send the final mail...")
if ioxkeepdir:
    subject = "Experiment {} - final steps succeeded".format(expid)
    text = "See post_processing output in {}".format(log)
    text += "\nSee detailed listings in {}".format(listings)
else:
    subject = "Experiment {} - reprocessing succeeded for {} with patterns ".format(expid, ioxoutarch) + \
              " ".join(patterns)
    text = "See detailed listings in {}".format(listings)
if not can_erase_datadir:
    text += "\nYou have to perform house_keeping in {}".format(datadir)
send_mail(dest=init_mail, subject=subject, text=text)
