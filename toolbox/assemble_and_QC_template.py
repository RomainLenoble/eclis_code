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
#MTOOL set use_other_account=no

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

sys.path.append("${ECLIS}")

from toolbox.assemble_and_QC.utilities import add_to_transfer_file, add_content_to_transfer_file, add_to_log
from toolbox.assemble_and_QC.mail_sender import send_mail
from toolbox.assemble_and_QC.quality_control_checker import perform_nctime, perform_prepare, perform_PNQC
from toolbox.assemble_and_QC.post_processing import perform_post_processing
from toolbox.assemble_and_QC.archive_get import get_datafiles_from_archive
from toolbox.assemble_and_QC.transpose import do_transpose
from toolbox.assemble_and_QC.ncrcat import ncrcat
from toolbox.assemble_and_QC.archive_put import do_transfer


########################################################################################
# Initialize variables
########################################################################################
verbose = ${verbose}  # Active verbose mode?
add_to_log("verbose:", verbose, verbose=verbose)
maxproc = ${maxproc}  # Assemble and quality control max proc
add_to_log("maxproc:", maxproc, verbose=verbose)
hdl = "${HDL}"  #
add_to_log("hdl:", hdl, verbose=verbose)
project = "${PROJECT}"  # The project for which the data files are produced
add_to_log("project:", project, verbose=verbose)
testing = ${testing}  # Do not do the job, just write what would have been done
add_to_log("testing:", testing, verbose=verbose)
on_fly = ${on_fly}  # Is post-processing launched on the fly?
add_to_log("on_fly:", on_fly, verbose=verbose)
max_trials = ${max_trials}  # Max trials for ftput
add_to_log("max_trials:", max_trials, verbose=verbose)
log = "${LOG}"  # Output file
add_to_log("log:", log, verbose=verbose)

user = "${user}"  # User who does the post-processing
add_to_log("user:", user, verbose=verbose)
archive_user = "${archive_user}"  # User to be used on the archive user, if different from user
if archive_user is None:
    archive_user = user
add_to_log("archive_user:", archive_user, verbose=verbose)
archive_server = "${archive_server}"  # Archive server to be used
add_to_log("archive_server:", archive_server, verbose=verbose)
init_mail = "${RUNMAIL}"  # Mail to which info on the run of assemble and QC should be sent
if len(init_mail) == 0:
    init_mail = None
add_to_log("init_mail:", init_mail, verbose=verbose)

expid = "${EXPID}"  # Id of the experiment
add_to_log("expid:", expid, verbose=verbose)
begin_date = "${begin_date}"  # Begin date of the data to post-process
end_date = "${end_date}"  # End date of the data to post-process
# Correct input dates if needed
if isinstance(begin_date, six.string_types) and (len(begin_date) == 0 or begin_date == "None"):
    begin_date = None
if isinstance(end_date, six.string_types) and (len(end_date) == 0 or end_date == "None"):
    end_date = None
add_to_log("begin_date:", begin_date, verbose=verbose)
add_to_log("end_date:", end_date, verbose=verbose)
patterns = ${patterns}  # Patterns to be treated
add_to_log("patterns:", patterns, verbose=verbose)

dont_send = ${DONT_SEND}  # For the rare case one doesn't want to archive post-processed files
add_to_log("dont_send:", dont_send, verbose=verbose)
if dont_send:
    mail = None
else:
    mail = init_mail
add_to_log("mail:", mail, verbose=verbose)
l_save_originals = ${LSAVEORIGINALS}  # If working with data from local dir, default is to save a copy after assembling (if any) and before post-pro
add_to_log("l_save_originals:", l_save_originals, verbose=verbose)
dont_save_list = "${DONT_SAVE_LIST}"  # File containing the list of files not to save
if dont_save_list == "None":
    dont_save_list = None
add_to_log("dont_save_list:", dont_save_list, verbose=verbose)
dont_save_dir = "${DONT_SAVE_DIR}"  # Directory in which files not to save will be moved
if dont_save_dir == "None":
    dont_save_dir = None
add_to_log("dont_save_dir:", dont_save_dir, verbose=verbose)

ioxkeepdir = "${IOXKEEPDIR}"  # Local dir containing simulation output (can be "" -> get data from IOXOUTARCH)
if ioxkeepdir is not None and (not os.path.isdir(ioxkeepdir) or len(os.listdir(ioxkeepdir)) == 0):
    ioxkeepdir = None
add_to_log("ioxkeepdir:", ioxkeepdir, verbose=verbose)
ioxoutarch = "${IOXOUTARCH}"  # Archive server input dir (if IOXKEEPDIR is empty) and default output dir
add_to_log("ioxoutarch:", ioxoutarch, verbose=verbose)
altoutarch = "${ALTOUTARCH}"  # Archive server output dir (optional, default is IOXOUTARCH)
add_to_log("altoutarch:", altoutarch, verbose=verbose)
if altoutarch is None:
    outarch = ioxoutarch
else:
    outarch = altoutarch
add_to_log("outarch:", outarch, verbose=verbose)
workdir = "${WORKDIR}"  # Directory in which the treatment will be done
add_to_log("workdir:", workdir, verbose=verbose)
reldir = "${RELDIR}"  # Relance directory
add_to_log("reldir:", reldir, verbose=verbose)
raz_datadir = ${RAZ_DATADIR}  # When getting files from hendrix, default is to re-use already dowloaded data
add_to_log("raz_datadir:", raz_datadir, verbose=verbose)
can_erase_datadir = ${CAN_ERASE_DATADIR}  # Can the data directory be deleted once assemble and QC is finished?
add_to_log("can_erase_datadir:", can_erase_datadir, verbose=verbose)

must_ncrcat = ${must_ncrcat}  # Should we assemble data from subdirs before any other task?
add_to_log("must_ncrcat:", must_ncrcat, verbose=verbose)
carry_on_ncrcat = ${carry_on_ncrcat}  # Should a begun ncr-catting be carried on?
add_to_log("carry_on_ncrcat:", carry_on_ncrcat, verbose=verbose)
split_freq = "${split_freq}"  # Either a file telling which split duration per (variable,table) or a MAXSIZE (Mbytes)
add_to_log("split_freq:", split_freq, verbose=verbose)
upostpro = "${upostpro}"  # Script implementing datafiles post-processing
if upostpro in ["no", "None"]:
    upostpro = None
add_to_log("upostpro:", upostpro, verbose=verbose)
pre_upostpro = "${pre_upostpro}"  # Script implementing datafiles post-processing before ncrcatting
if pre_upostpro in ["no", "None"]:
    pre_upostpro = None
add_to_log("pre_upostpro:", pre_upostpro, verbose=verbose)

QC_is_blocking = ${QC_is_blocking}  # Should the quality control check be blocking or not?
add_to_log("QC_is_blocking:", QC_is_blocking, verbose=verbose)
NCTIME = "${NCTIME}"  # NCTIME quality control script to be used
if NCTIME in ["no", "None"]:
    NCTIME = None
add_to_log("NCTIME:", NCTIME, verbose=verbose)
nctime_excluded_files = "${nctime_excluded_files}"  # Files that should be excluded from nctime launch
add_to_log("nctime_excluded_files:", nctime_excluded_files, verbose=verbose)
nctime_max_proc = ${nctime_max_proc}  # Max proc number for NCTIME
add_to_log("nctime_max_proc:", nctime_max_proc, verbose=verbose)
PrePARE = "${PrePARE}"  # PrePARE script to be used
if PrePARE in ["no", "None"]:
    PrePARE = None
add_to_log("PrePARE:", PrePARE, verbose=verbose)
prepare_excluded_files = "${prepare_excluded_files}"  # Files that should be excluded from prepare launch
add_to_log("prepare_excluded_files:", prepare_excluded_files, verbose=verbose)
lfix_stdnames = ${lfix_stdnames}  #
add_to_log("lfix_stdnames:", lfix_stdnames, verbose=verbose)
PNQC = "${PNQC}"  # PNQC script to be used
if PNQC in ["no", "None"]:
    PNQC = None
add_to_log("PNQC:", PNQC, verbose=verbose)


sji = "[this:count]"
add_to_log("sji:", sji, verbose=verbose)

if os.path.isdir(reldir):
    listings = os.sep.join([reldir, "listings"])
else:
    listings = reldir
add_to_log("listings:", listings, verbose=verbose)

tmp_ftput_dir = os.sep.join([os.environ["FTDIR"], "{}_{}".format(expid, sji)])
add_to_log("tmp_ftput_dir:", tmp_ftput_dir, verbose=verbose)
listings_arch_dir = os.sep.join([outarch, ".."])
add_to_log("listings_arch_dir:", listings_arch_dir, verbose=verbose)
tmp_originals_ftput_dir = os.sep.join([tmp_ftput_dir, "output_originals"])
add_to_log("tmp_originals_ftput_dir:", tmp_originals_ftput_dir, verbose=verbose)
output_originals_archive_dir = os.sep.join([ioxoutarch, "..", "output_originals"])
add_to_log("output_originals_archive_dir:", output_originals_archive_dir, verbose=verbose)


files_to_save = os.sep.join([listings, "files_to_save.{}".format(sji)])
add_to_log("files_to_save:", files_to_save, verbose=verbose)
listings_to_save = os.sep.join([listings, "listings_to_save.{}".format(sji)])
add_to_log("listings_to_save:", listings_to_save, verbose=verbose)

if ioxoutarch.startswith("~"):
    ioxoutarch = ioxoutarch.replace("~", "/home/{}".format(archive_user), 1)
add_to_log("ioxoutarch:", ioxoutarch, verbose=verbose)

datadir = "${DATADIR}"  # Directory in which the data will be placed on the current server
if ioxkeepdir is None:
    datadir = os.sep.join([workdir, "postpro{}".format(ioxoutarch.replace(os.sep, "%"))])
elif not must_ncrcat and datadir is None:
    datadir = ioxkeepdir
elif must_ncrcat and datadir is None:
    datadir = os.sep.join([ioxkeepdir, "assembled"])
add_to_log("datadir:", datadir, verbose=verbose)

vtdirs_file = os.sep.join([datadir, "vtdirs_list_{}".format(sji)])
add_to_log("vtdirs_file:", vtdirs_file, verbose=verbose)


#---------------------------------------------------------------------------------------
# From this part, the script is launched on a transfer node
#---------------------------------------------------------------------------------------
#MTOOL step id=ftget target=[this:frontend] proftag=cnrm-cm

########################################################################################
# Create the different directories
########################################################################################
os.makedirs(tmp_ftput_dir)
os.makedirs(tmp_originals_ftput_dir)

########################################################################################
# Get data from the archive server
########################################################################################
if ioxkeepdir is None:
    add_to_log("Get data from the archive server", verbose=verbose)
    can_erase_datadir = True
    ftget_log = os.sep.join([listings, "ftget.out.{}".format(sji)])
    get_datafiles_from_archive(datadir=datadir, ioxoutarch=ioxoutarch, archive_server=archive_server,
                               archive_user=archive_user, log=ftget_log, patterns=patterns,
                               raz_datadir=raz_datadir, verbose=verbose)
    add_to_transfer_file(current_file=ftget_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

########################################################################################
# Data are already on the current server and no ncrcat is needed
# Should be the case of purely incremental runs, or of a provided args.datadir holding already assembled files
# If args.l_save_originals, save the originals file on the archive server
########################################################################################
elif not must_ncrcat:
    add_to_log("Data is already on the current server and don't need to be concatenate", verbose=verbose)
    if l_save_originals:
        add_content_to_transfer_file(directory=datadir, archive_dir=output_originals_archive_dir,
                                     transfert_file=files_to_save, patterns=patterns)

########################################################################################
# Data are already on the current server and ncrcat must be done
# On transfer node, only assembling and fix fields treatment will be done
########################################################################################
else:
    add_to_log("Data is already on the current server and concatenation is needed", verbose=verbose)
    if not os.path.isdir(datadir):
        os.makedirs(datadir)
    transpose_log = os.sep.join([listings, "transpose.out.{}".format(sji)])
    vtdirs = do_transpose(input_dir=ioxkeepdir, output_dir=datadir, log=transpose_log, carry_on=carry_on_ncrcat,
                          raz=raz_datadir, on_fly=on_fly, sji=sji, patterns=patterns, begin_date=begin_date,
                          end_date=end_date, maxproc=maxproc, postpros=upostpro, project=project, verbose=verbose)
    add_to_transfer_file(current_file=transpose_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)
    with open(vtdirs_file, "w") as vtdirs_fic:
        vtdirs_fic.writelines(vtdirs)


########################################################################################
# If there are files to be stored on the archive server, do it
########################################################################################
transfer_1_files_log = os.sep.join([listings, "ftput_1_files.out.{}".format(sji)])
if os.path.exists(files_to_save):
    with open(files_to_save, "r") as files_to_save_fic:
        content = files_to_save_fic.readlines()
        content = [line for line in content if len(line.strip()) > 0]
    anything_to_transfer = len(content) > 0
    if anything_to_transfer:
        do_transfer(files_list=files_to_save, mail=mail, max_trials=max_trials, ftuser=archive_user,
                    ftarchive=archive_server, expid=expid, step="save originals", log=transfer_1_files_log)
        add_to_transfer_file(current_file=transfer_1_files_log, archive_dir=listings_arch_dir,
                             transfert_file=listings_to_save)
transfer_1_listings_log = os.sep.join([listings, "ftput_1_listings.out.{}".format(sji)])
if os.path.isfile(listings_to_save):
    with open(listings_to_save, "r") as listings_to_save_fic:
        content = listings_to_save_fic.readlines()
        content = [line for line in content if len(line.strip()) > 0]
    anything_to_transfer = len(content) > 0
    if anything_to_transfer:
        do_transfer(files_list=listings_to_save, mail=mail, max_trials=max_trials, ftuser=archive_user,
                    ftarchive=archive_server, expid=expid, step="save originals", log=transfer_1_listings_log,
                    remove_files=False)
        add_to_transfer_file(current_file=transfer_1_listings_log, archive_dir=listings_arch_dir,
                             transfert_file=listings_to_save)

#---------------------------------------------------------------------------------------
# From this part, the script is launched on a compute node
#---------------------------------------------------------------------------------------
#MTOOL step id=compute target=[this:cpunodes] proftag=cnrm-cm

if ioxkeepdir is not None and must_ncrcat:
    if os.path.isfile(vtdirs_file):
        with open(vtdirs_file, "r") as vtdirs_fic:
            vtdirs = vtdirs_fic.readlines()
        os.remove(vtdirs_file)
    else:
        raise Exception("Could not find vtdirs:", vtdirs)

########################################################################################
# Concatenate the originals files if needed
# The files are directly produced in tmp_ftput_dir
########################################################################################
if ioxkeepdir is not None and must_ncrcat and pre_upostpro is not None and l_save_originals:
    originals_ncrcat_log = os.sep.join([listings, "ncrcat.out.{}".format(sji)])
    ncrcat(input_dirs=vtdirs, output_dir=tmp_originals_ftput_dir, log=originals_ncrcat_log, sji=sji,
           split_freqs=split_freq, patterns=patterns, hdl=hdl, testing=testing, maxproc=maxproc, verbose=verbose,
           mail=mail, expid=expid)
    add_content_to_transfer_file(directory=tmp_originals_ftput_dir, archive_dir=output_originals_archive_dir,
                                 transfert_file=files_to_save, patterns=patterns)
    add_to_transfer_file(current_file=originals_ncrcat_log, archive_dir=listings_arch_dir,
                         transfert_file=listings_to_save)

########################################################################################
# Perform post-processing (before ncrcat)
########################################################################################
if pre_upostpro is not None:
    pre_upostpro_log = os.sep.join([listings, "pre_postpro.out.{}".format(sji)])
    if ioxkeepdir is not None and must_ncrcat:
        for vtdir in vtdirs:
            perform_post_processing(upostpro=pre_upostpro, datadir=vtdir, expid=expid, listings=listings,
                                    maxproc=maxproc, sji=sji, log=pre_upostpro_log)
    else:
        perform_post_processing(upostpro=pre_upostpro, datadir=datadir, expid=expid, listings=listings, maxproc=maxproc,
                                    sji=sji, log=pre_upostpro_log)
    add_to_transfer_file(current_file=pre_upostpro_log, archive_dir=listings_arch_dir,
                         transfert_file=listings_to_save)

########################################################################################
# Concatenate the post-processed files if needed
########################################################################################
if ioxkeepdir is not None and must_ncrcat:
    ncrcat_log = os.sep.join([listings, "ncrcat.out.{}".format(sji)])
    ncrcat(input_dirs=vtdirs, output_dir=datadir, log=ncrcat_log, sji=sji, split_freqs=split_freq, patterns=patterns,
           hdl=hdl, testing=testing, maxproc=maxproc, verbose=verbose, mail=mail, expid=expid)
    add_to_transfer_file(current_file=ncrcat_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

########################################################################################
# Perform post-processing (after ncrcat)
########################################################################################
if upostpro is not None:
    upostpro_log = os.sep.join([listings, "postpro.out.{}".format(sji)])
    perform_post_processing(upostpro=upostpro, datadir=datadir, expid=expid, listings=listings, maxproc=maxproc,
                            sji=sji, log=upostpro_log)
    add_to_transfer_file(current_file=upostpro_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

########################################################################################
# QC steps
########################################################################################
if NCTIME is not None:
    nctime_log = os.sep.join([listings, "nctime.out.{}".format(sji)])
    perform_nctime(nctime=NCTIME, datadir=datadir, log=nctime_log, nctime_excluded_files=nctime_excluded_files,
                   nctime_max_proc=nctime_max_proc, maxproc=maxproc, process_axis_ckeck=must_ncrcat,
                   fatal=QC_is_blocking)
    add_to_transfer_file(current_file=nctime_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

if PrePARE is not None:
    prepare_log = os.sep.join([listings, "prepare.out.{}".format(sji)])
    perform_prepare(prepare=PrePARE, datadir=datadir, log=prepare_log, maxproc=maxproc,
                    prepare_excluded_files=prepare_excluded_files, lfix_stdnames=lfix_stdnames, fatal=QC_is_blocking)
    add_to_transfer_file(current_file=prepare_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

if PNQC is not None:
    pnqc_log = os.sep.join([listings, "pnqc.out.{}".format(sji)])
    perform_PNQC(PNQC=PNQC, datadir=datadir, log=pnqc_log, maxproc=10)
    add_to_transfer_file(current_file=pnqc_log, archive_dir=listings_arch_dir, transfert_file=listings_to_save)

#---------------------------------------------------------------------------------------
# From this part, the script is launched on a transfer node
#---------------------------------------------------------------------------------------
#MTOOL step id=ftput   target=[this:frontend] proftag=cnrm-cm

########################################################################################
# Discard erroneous files from transfer
########################################################################################
if dont_save_list is not None:
    if dont_save_dir is None:
        dont_save_dir = os.sep.join([datadir, "NotSaved"])
    print("Filtering out erroneous files list (from %s) towards dir %s" % (dont_save_list, dont_save_dir))
    with open(dont_save_list, "r") as fic:
        for line in fic.readlines():
            shutil.move(line, dont_save_dir)

########################################################################################
# Add output files to the list of files to transfer
########################################################################################
add_content_to_transfer_file(directory=datadir, archive_dir=output_originals_archive_dir, transfert_file=files_to_save,
                             patterns=patterns)

########################################################################################
# If there are files to be stored on the archive server, do it
########################################################################################
transfer_2_files_log = os.sep.join([listings, "ftput_2_files.out.{}".format(sji)])
if os.path.isfile(files_to_save):
    with open(files_to_save, "r") as files_to_save_fic:
        content = files_to_save_fic.readlines()
        content = [line for line in content if len(line.strip()) > 0]
        anything_to_transfer = len(content) > 0
    if anything_to_transfer:
        do_transfer(files_list=files_to_save, mail=mail, max_trials=max_trials, ftuser=archive_user,
                    ftarchive=archive_server, expid=expid, step="save post-processed", log=transfer_2_files_log)
        add_to_transfer_file(current_file=transfer_2_files_log, archive_dir=listings_arch_dir,
                             transfert_file=listings_to_save)
transfer_2_listings_log = os.sep.join([listings, "ftput_2_listings.out.{}".format(sji)])
if os.path.isfile(listings_to_save):
    with open(listings_to_save, "r") as listings_to_save_fic:
        content = listings_to_save_fic.readlines()
        content = [line for line in content if len(line.strip()) > 0]
        anything_to_transfer = len(content) > 0
    if anything_to_transfer:
        do_transfer(files_list=listings_to_save, mail=mail, max_trials=max_trials, ftuser=archive_user,
                    ftarchive=archive_server, expid=expid, step="save post-processed", log=transfer_2_files_log,
                    remove_files=False)
        add_to_transfer_file(current_file=transfer_2_files_log, archive_dir=listings_arch_dir,
                             transfert_file=listings_to_save)
        do_transfer(files_list=listings_to_save, max_trials=max_trials, ftuser=archive_user, ftarchive=archive_server,
                    expid=expid, step="save originals", remove_files=False)

########################################################################################
# Perform house keeping if needed
########################################################################################
if can_erase_datadir:
    os.chdir(os.sep)
    shutil.rmtree(datadir)
shutil.rmtree(tmp_ftput_dir)

########################################################################################
# Send the final mail
########################################################################################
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
