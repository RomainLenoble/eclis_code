"""
Perform assemble and QC.
"""
#MTOOL set bangline=${MTOOL_PYTHON_INTERPRETER}
#MTOOL set pycoding=utf-8
#MTOOL set eclis=${ECLIS}

#MTOOL set logfile=${LOG}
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
#MTOOL set ntasks_per_node=${TASKSPN_AQC}
#MTOOL set cpus_per_task=${maxproc}
#MTOOL set elaps=${ELAPS_AQC}
#MTOOL set mem=${MEM_AQC}
#MTOOL set queue=${QUEUE_AQC}
#MTOOL set qos=${QOS_AQC}

#MTOOL configure submitcmd=sbatch


#MTOOL common


import os
import shutil
import sys
import glob

import six

#MTOOL include files=mail_env.[this:host]
#MTOOL include files=node_env.[this:host]

sys.path.append("[this:eclis]")

from toolbox.assemble_and_QC.archive_tools import add_to_transfer_file, add_content_to_transfer_file
from toolbox.assemble_and_QC.mail_sender import send_mail
from toolbox.assemble_and_QC.post_processing import perform_post_processing
from toolbox.assemble_and_QC.archive_get import get_datafiles_from_archive, check_data_on_run_server_and_archive
from toolbox.assemble_and_QC.transpose import do_transpose
from toolbox.assemble_and_QC.ncrcat import ncrcat
from toolbox.assemble_and_QC.archive_put import do_transfer
from toolbox.assemble_and_QC.logger import change_log_level, change_log_file
from toolbox.assemble_and_QC.utilities import glob_re_regexp

#MTOOL include files=prolog.step

#
########################################################################################
# Common step: Initialize variables
########################################################################################
#
logger = change_log_file(default=True)
logger.info("Initialize useful variables that will be used...")
verbose = ${verbose}  # Active verbose mode?
if verbose:
    change_log_level("debug")
logger.debug("verbose: %s" % verbose)

input_dir = ${input_dir} # Input dir for data
logger.debug("input_dir: %s" % input_dir)

from_archive = ${from_archive} # Should input data be taken from archive?
if not os.path.isdir(input_dir):
    from_archive = True
logger.debug("from_archive: %s" % from_archive)

maxproc = ${maxproc}  # Assemble and quality control max proc
logger.debug("maxproc: %s" % maxproc)
maxproc_ftput = ${maxproc_ftput}  # Assemble and quality control max proc for ftput
logger.debug("maxproc_ftput: %s" % maxproc_ftput)
hdl = ${HDL}  #
logger.debug("hdl: %s" % hdl)
geom = ${GEOM} # The geometry of the files
logger.debug("geom: %s" % geom)
project = ${PROJECT}  # The project for which the data files are produced
logger.debug("project: %s" % project)
testing = ${testing}  # Do not do the job, just write what would have been done
logger.debug("testing: %s" % testing)
on_fly = ${on_fly}  # Is post-processing launched on the fly?
logger.debug("on_fly: %s" % on_fly)
max_trials = ${max_trials}  # Max trials for ftput
logger.debug("max_trials: %s" % max_trials)
log = ${OUTPUTLOG}  # Output file
logger.debug("log: %s" % log)

user = ${user}  # User who does the post-processing
logger.debug("user: %s" % user)
ftserv_user = ${ftserv_user}  # User to be used on the archive server, if different from user
logger.debug("ftserv_user: %s" % ftserv_user)
archive_server = ${archive_server}  # Archive server to be used
logger.debug("archive_server: %s" % archive_server)
archive_server_protocol = ${archive_server_protocol}  # Protocol to be used to access to archive server
logger.debug("archive_server_protocol: %s" % archive_server_protocol)
init_mail = ${RUNMAIL}  # Mail to which info on the run of assemble and QC should be sent
logger.debug("init_mail: %s" % init_mail)

expid = ${EXPID}  # Id of the experiment
logger.debug("expid: %s" % expid)
begin_date = ${begin_date}  # Begin date of the data to post-process
logger.debug("begin_date: %s" % begin_date)
end_date = ${end_date}  # End date of the data to post-process
logger.debug("end_date: %s" % end_date)
patterns = ${patterns}  # Patterns to be treated
logger.debug("patterns: %s" % patterns)

raw_input = ${raw_input} # Are raw input archived?
logger.debug("raw_input: %s" % raw_input)
raw_input_dir = ${raw_input_dir} # Directory in which raw input can be found on archive
logger.debug("raw_input_dir: %s" % raw_input_dir)
raw_list_dir = ${raw_list_dir} # Directory on local server where listings of raw files can be found
logger.debug("raw_list_dir: %s" % raw_list_dir)
raw_list_archdir = ${raw_list_archdir} # Directory on archive server where listings of raw files can be found
logger.debug("raw_list_archdir: %s" % raw_list_archdir)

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
logger.debug("dont_save_list: %s" % dont_save_list)
dont_save_dir = ${DONT_SAVE_DIR}  # Directory in which files not to save will be moved
logger.debug("dont_save_dir: %s" % dont_save_dir)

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
concatenation_max_files_at_once = ${concatenation_max_files_at_once}
logger.debug("concatenation_max_files_at_once: %d" % concatenation_max_files_at_once)
upostpro = ${upostpro}  # Script implementing datafiles post-processing
logger.debug("upostpro: %s" % upostpro)
pre_upostpro = ${pre_upostpro}  # Script implementing datafiles post-processing before ncrcatting
logger.debug("pre_upostpro: %s" % pre_upostpro)
leap = ${LEAP} # Should the simulation take into account leap years?
logger.debug("leap: %s" % leap)

output_dir = ${output_dir} # Directory on archive where outputs will be put (if not None)
logger.debug("output_dir: %s" % output_dir)


sji = "[this:count]"
logger.debug("sji: %s" % sji)

listings = ${listings_dir}
logger.debug("listings: %s" % listings)

tmp_ftput_dir = os.sep.join([os.environ["FTDIR"], "{}_{}".format(expid, sji)])
logger.debug("tmp_ftput_dir: %s" % tmp_ftput_dir)
listings_arch_dir = ${listings_output_dir}
logger.debug("listings_arch_dir: %s" % listings_arch_dir)
tmp_originals_ftput_dir = os.sep.join([tmp_ftput_dir, "output_originals"])
logger.debug("tmp_originals_ftput_dir: %s" % tmp_originals_ftput_dir)
output_originals_archive_dir = ${originals_output_dir}
logger.debug("output_originals_archive_dir: %s" % output_originals_archive_dir)


files_to_save = os.sep.join([listings, "files_to_save.{}".format(sji)])
logger.debug("files_to_save: %s" % files_to_save)
listings_to_save = os.sep.join([listings, "listings_to_save.{}".format(sji)])
logger.debug("listings_to_save: %s" % listings_to_save)

datadir = ${DATADIR}  # Directory in which the data will be placed on the current server
logger.debug("datadir: %s" % datadir)

vtdirs_file = os.sep.join([datadir, "vtdirs_list_{}".format(sji)])
logger.debug("vtdirs_file: %s" % vtdirs_file)

# Define if the quality check is blocking
QC_is_blocking = ${QC_is_blocking}  # Should the quality control check be blocking or not?
logger.debug("QC_is_blocking: %s" % QC_is_blocking)

compressed = ${compressed} # Should the final outputs be compressed before being sent to archive server
if compressed is True:
    compressed_final = "_".join([expid, "final", "outputs.tar"])
    compressed_original = "_".join([expid, "original", "outputs.tar"])
elif isinstance(compressed, six.string_types) and len(compressed) > 0:
    compressed_final = "_".join(["final", compressed])
    compressed_original = "_".join(["original", compressed])
else:
    compressed_final = False
    compressed_original = False


__PLUGIN_POSTPRO_INIT__

# Get the conf file and add it to tar of files to save
conf_file = ${CONF}
add_to_transfer_file(current_file=conf_file, archive_dir=listings_arch_dir, transfert_file=listings_to_save)


#---------------------------------------------------------------------------------------
# From this part, the script is launched on a transfer node
#---------------------------------------------------------------------------------------
#MTOOL step id=ftget target=[this:frontend] proftag=assemble-qc

# Link the depot in the reldir
steps_link = os.sep.join([reldir, "steps_postpro"])
if os.path.exists(steps_link) or os.path.islink(steps_link):
    os.remove(steps_link)
os.symlink("[this:depot]", steps_link)

########################################################################################
# Create the different directories
########################################################################################
logger.info("Create useful directories...")
if os.path.exists(tmp_ftput_dir):
    shutil.rmtree(tmp_ftput_dir)
if os.path.exists(tmp_originals_ftput_dir):
    shutil.rmtree(tmp_originals_ftput_dir)
os.makedirs(tmp_ftput_dir)
os.makedirs(tmp_originals_ftput_dir)

if (from_archive or (must_ncrcat and not carry_on_ncrcat)) and os.path.exists(datadir):
    shutil.move(datadir, datadir + "_0")
    logger.info("Move %s to %s_0" % (datadir, datadir))

########################################################################################
# Get data from the archive server
########################################################################################
#MTOOL include files=POSTPRO_GET
if from_archive:
    logger.info("Get data from the archive server...")
    ftget_log = os.sep.join([listings, "ftget.out.{}".format(sji)])
    logger.info("See dedicated log file for more information: %s" % ftget_log)
    change_log_file(ftget_log)
    get_datafiles_from_archive(datadir=datadir, ioxoutarch=input_dir, archive_server=archive_server,
                               ftuser=ftserv_user, patterns=patterns, raz_datadir=raz_datadir,
                               verbose=verbose, max_trials=max_trials, max_procs=maxproc_ftput)
    change_log_file(default=True)
    add_to_transfer_file(current_file=ftget_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

########################################################################################
# Data are already on the current server and no ncrcat is needed
# Should be the case of purely incremental runs, or of a provided args.datadir holding already assembled files
# If datadir != input_dir, copy the files from one to the other
# If args.l_save_originals, save the originals file on the archive server
########################################################################################
elif not must_ncrcat:
    logger.info("Data is already on the current server and don't need to be concatenate...")
    if input_dir != datadir:
        logger.info("Copy input files from %s to %s" % (input_dir, datadir))
        list_files = list()
        for p in patterns:
            list_files.extend(glob_re_regexp(pattern=p, input_dir=input_dir))
        for f in list_files:
            shutil.copy2(f, datadir)
    if l_save_originals:
        add_content_to_transfer_file(directory=datadir, archive_dir=output_originals_archive_dir,
                                     transfert_file=files_to_save, patterns=patterns)

########################################################################################
# Data are already on the current server and ncrcat must be done
# Check that all elements are present, get them from archive if not
# On transfer node, only assembling and fix fields treatment will be done
########################################################################################
else:
    if raw_input and not carry_on_ncrcat:
        raw_log = os.sep.join([listings, "raw_check.out.{}".format(sji)])
        logger.info("Check that all data are on the current server, else get them from archive if they exist")
        logger.info("See dedicated log file for more information: %s" % raw_log)
        change_log_file(raw_log)
        tmp_input_dir = os.sep.join([datadir, "raw"])
        check_data_on_run_server_and_archive(input_dir=input_dir, raw_input_dir=raw_input_dir, raw_list_dir=raw_list_dir,
                                             raw_list_archdir=raw_list_archdir, datadir=tmp_input_dir, patterns=patterns,
                                             archive_server=archive_server, ftuser=ftserv_user,
                                             protocol_archive_server=archive_server_protocol,
                                             max_trials=max_trials, max_procs=maxproc_ftput, mail=mail, expid=expid,
                                             step="raw_check", verbose=verbose, on_fly=on_fly, begin_date=begin_date,
                                             end_date=end_date)
        on_fly = False
        begin_date = None
        end_date = None
        change_log_file(default=True)
        add_to_transfer_file(current_file=raw_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)
        input_dir = tmp_input_dir
    logger.info("Data is already on the current server and concatenation is needed...")
    if not os.path.isdir(datadir):
        os.makedirs(datadir)
    transpose_log = os.sep.join([listings, "transpose.out.{}".format(sji)])
    logger.info("See dedicated log file for more information: %s" % transpose_log)
    change_log_file(transpose_log)
    vtdirs = do_transpose(input_dir=input_dir, output_dir=datadir, log=transpose_log, carry_on=carry_on_ncrcat,
                          raz=raz_datadir, on_fly=on_fly, sji=sji, patterns=patterns, begin_date=begin_date,
                          end_date=end_date, maxproc=maxproc, postpros=upostpro, project=project, verbose=verbose)
    change_log_file(default=True)
    add_to_transfer_file(current_file=transpose_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)
    if not carry_on_ncrcat and os.path.isfile(vtdirs_file):
        os.remove(vtdirs_file)
    with open(vtdirs_file, "a") as vtdirs_fic:
        vtdirs_fic.write("\n".join(vtdirs))


########################################################################################
# If there are files to be stored on the archive server, do it
########################################################################################
#MTOOL include files=POSTPRO_PUT1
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
                    verbose=verbose, max_procs=maxproc_ftput, remove_files=not(not from_archive and not must_ncrcat),
                    compressed=compressed_original, protocol_archive_server=archive_server_protocol)
        add_to_transfer_file(current_file=transfer_1_files_log, archive_dir=listings_arch_dir,
                             transfert_file=listings_to_save)
change_log_file(default=True)

#---------------------------------------------------------------------------------------
# From this part, the script is launched on a compute node
#---------------------------------------------------------------------------------------
#MTOOL step id=compute target=[this:cpunodes] proftag=assemble-qc

#MTOOL include files=POSTPRO_PRE_CONCATENATE

if not from_archive and must_ncrcat:
    logger.info("Read the file containing the list of directories to be treated...")
    if os.path.isfile(vtdirs_file):
        with open(vtdirs_file, "r") as vtdirs_fic:
            vtdirs = vtdirs_fic.read()
            vtdirs = vtdirs.split("\n")
            vtdirs = [d for d in vtdirs if len(d) > 0]
        os.remove(vtdirs_file)
    else:
        logger.error("Could not find vtdirs: %s" % vtdirs_file)
        raise Exception("Could not find vtdirs: %s" % vtdirs_file)

########################################################################################
# Concatenate the originals files if needed
# The files are directly produced in tmp_ftput_dir
########################################################################################
if not from_archive and must_ncrcat and pre_upostpro is not None and l_save_originals:
    logger.info("Concatenate the original files...")
    originals_ncrcat_log = os.sep.join([listings, "ncrcat.out.{}".format(sji)])
    logger.info("See dedicated log file for more information: %s" % originals_ncrcat_log)
    change_log_file(originals_ncrcat_log)
    ncrcat(input_dirs=vtdirs, output_dir=tmp_originals_ftput_dir, log=originals_ncrcat_log, sji=sji,
           split_freqs=split_freq, patterns=patterns, hdl=hdl, testing=testing, maxproc=maxproc, verbose=verbose,
           mail=mail, expid=expid, concatenation_max_files_at_once=concatenation_max_files_at_once)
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
    if not from_archive and must_ncrcat:
        for vtdir in vtdirs:
            perform_post_processing(upostpro=pre_upostpro, datadir=vtdir, expid=expid, listings=listings,
                                    maxproc=maxproc, sji=sji, log=pre_upostpro_log, geom=geom, hdl=hdl)
    else:
        perform_post_processing(upostpro=pre_upostpro, datadir=datadir, expid=expid, listings=listings, maxproc=maxproc,
                                    sji=sji, log=pre_upostpro_log, geom=geom, hdl=hdl)
    change_log_file(default=True)
    add_to_transfer_file(current_file=pre_upostpro_log, archive_dir=listings_arch_dir,
                         transfert_file=listings_to_save)

########################################################################################
# Concatenate the post-processed files if needed
########################################################################################
#MTOOL include files=POSTPRO_CONCATENATE
if not from_archive and must_ncrcat:
    logger.info("Concatenate the files...")
    ncrcat_log = os.sep.join([listings, "ncrcat.out.{}".format(sji)])
    logger.info("See dedicated log file for more information: %s" % ncrcat_log)
    change_log_file(ncrcat_log)
    ncrcat(input_dirs=vtdirs, output_dir=datadir, log=ncrcat_log, sji=sji, split_freqs=split_freq, patterns=patterns,
           hdl=hdl, testing=testing, maxproc=maxproc, verbose=verbose, mail=mail, expid=expid,
           concatenation_max_files_at_once=concatenation_max_files_at_once, leap=leap)
    change_log_file(default=True)
    add_to_transfer_file(current_file=ncrcat_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

########################################################################################
# Perform post-processing (after ncrcat)
########################################################################################
#MTOOL include files=POSTPRO_POST_CONCATENATE
if upostpro is not None:
    logger.info("Perform post-processing...")
    upostpro_log = os.sep.join([listings, "postpro.out.{}".format(sji)])
    logger.info("See dedicated log file for more information: %s" % upostpro_log)
    change_log_file(upostpro_log)
    perform_post_processing(upostpro=upostpro, datadir=datadir, expid=expid, listings=listings, maxproc=maxproc,
                            sji=sji, log=upostpro_log, geom=geom, hdl=hdl)
    change_log_file(default=True)
    add_to_transfer_file(current_file=upostpro_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

########################################################################################
# QC steps
########################################################################################
logger.info("Perform Quality Control check...")

#MTOOL include files=POSTPRO_QC

#---------------------------------------------------------------------------------------
# From this part, the script is launched on a transfer node
#---------------------------------------------------------------------------------------
#MTOOL step id=ftput   target=[this:frontend] proftag=assemble-qc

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
    add_content_to_transfer_file(directory=datadir, archive_dir=output_dir, transfert_file=files_to_save,
                                 patterns=patterns)
    fixed_fields_dir = os.sep.join([datadir, "fixed_fields"])
    if os.path.isdir(fixed_fields_dir):
        add_content_to_transfer_file(directory=fixed_fields_dir, archive_dir=output_dir,
                                     transfert_file=files_to_save, patterns=patterns)

########################################################################################
# If there are files to be stored on the archive server, do it
########################################################################################
#MTOOL include files=POSTPRO_PUT2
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
                    verbose=verbose, max_procs=maxproc_ftput, remove_files=can_erase_datadir,
                    compressed=compressed_final, protocol_archive_server=archive_server_protocol)
        add_to_transfer_file(current_file=transfer_2_files_log, archive_dir=listings_arch_dir,
                             transfert_file=listings_to_save)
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
if not from_archive:
    subject = "Experiment {} - final steps succeeded".format(expid)
    text = "See post_processing output in {}".format(log)
    text += "\nSee detailed listings in {}".format(listings)
else:
    subject = "Experiment {} - reprocessing succeeded for {} with patterns ".format(expid, input_dir) + \
              " ".join(patterns)
    text = "See detailed listings in {}".format(listings)
if not can_erase_datadir:
    text += "\nYou have to perform house_keeping in {}".format(datadir)
send_mail(dest=init_mail, subject=subject, text=text)

#MTOOL common
#MTOOL include files=epilog_start.step
