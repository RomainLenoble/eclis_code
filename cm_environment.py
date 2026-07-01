#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Configure the environment for mtool
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import os
import glob


def set_eclis_environment():
    # Find out the name of the current server
    host_name = os.uname()[1]
    eclis = os.environ["ECLIS"]

    os.environ["MTOOL_NODE"] = host_name
    if os.environ.get("WORKDIR", None) is None:
        os.environ["WORKDIR"] = os.path.expanduser("~/tmp")
    os.environ["MTOOL_PYTHON_INTERPRETER"] = "/usr/bin/env python"
    os.environ["MTOOL_PYTHON_OPTIONS"] = ""

    # Specific treatment according to the server
    if host_name.startswith("beaufixlogin") or host_name.startswith("beaufixtransfer") or \
        host_name.startswith("prolixlogin") or host_name.startswith("prolixtransfer") or \
            host_name.startswith("eponalogin") or host_name.startswith("eponatransfer") or \
            host_name.startswith("taranislogin") or host_name.startswith("taranistransfer") or \
            host_name.startswith("belenoslogin") or host_name.startswith("belenostransfer") :
        # Case of beaufix and prolix, login and transfer partitions
        if host_name.startswith("beaufix"):
            mtool_root = "/home/mf/dp/marp/verolive/public/mtool"
            mtool_host = "beaufix"
            # Python interpreter
            # The suffix _-u is used to pass the -u option to the interpreter, no other way to do so...
            os.environ["MTOOL_PYTHON_INTERPRETER"] = "/opt/softs/python/2.7.5/bin/python_-u"
            # Efficient 'ls' on Lustre file system
            os.environ["LS"] = "lfs ls"
            os.environ["ECLIS_PING_NODE"] = "beaufixtransfert7"
        elif host_name.startswith("prolix"):
            mtool_root = "/home/mf/dp/marp/verolive/public/mtool"
            mtool_host = "prolix"
            # Python interpreter
            # The suffix _-u is used to pass the -u option to the interpreter, no other way to do so...
            os.environ["MTOOL_PYTHON_INTERPRETER"] = "/opt/softs/python/2.7.5/bin/python_-u"
            # Efficient 'ls' on Lustre file system
            os.environ["LS"] = "lfs ls"
            os.environ["ECLIS_PING_NODE"] = "prolixtransfert7"
        elif host_name.startswith("epona"):
            mtool_root = "/home/mf/dp/marp/verolive/public/mtool"
            mtool_host = "epona"
            # Python interpreter
            # The suffix _-u is used to pass the -u option to the interpreter, no other way to do so...
            os.environ["MTOOL_PYTHON_INTERPRETER"] = "/opt/softs/anaconda3/envs/Python27/bin/python_-u"
            # Efficient 'ls' on Lustre file system
            os.environ["LS"] = "ls"
            os.environ["ECLIS_PING_NODE"] = "eponatransfert0"
        elif host_name.startswith("belenos"):
            mtool_root = "/home/mf/dp/marp/verolive/public/mtool"
            mtool_host = "belenos"
            # Python interpreter
            # The suffix _-u is used to pass the -u option to the interpreter, no other way to do so...
            os.environ["MTOOL_PYTHON_INTERPRETER"] = "/opt/softs/anaconda3/envs/Py37nomkl/bin/python_-u"
            # Efficient 'ls' on Lustre file system
            os.environ["LS"] = "ls"
            os.environ["ECLIS_PING_NODE"] = "belenostransfert2"
        elif host_name.startswith("taranis"):
            mtool_root = "/home/mf/dp/marp/verolive/public/mtool"
            mtool_host = "taranis"
            # Python interpreter
            # The suffix _-u is used to pass the -u option to the interpreter, no other way to do so...
            os.environ["MTOOL_PYTHON_INTERPRETER"] = "/opt/softs/anaconda3/envs/Py37nomkl/bin/python_-u"
            # Efficient 'ls' on Lustre file system
            os.environ["LS"] = "ls"
            os.environ["ECLIS_PING_NODE"] = "taranistransfert2"
        else:
            raise ValueError("Unknown host_name %s" % host_name)
        os.environ["MTOOL_ROOT"] = mtool_root
        # Use for install
        os.environ["MTOOL_HOST"] = mtool_host
        # Avoid issue with beaufixtransfer
        cm_submit_method_host = " --host={host}".format(host=mtool_host)
        if "CM_SUBMIT_METHOD" in os.environ and os.environ["CM_SUBMIT_METHOD"] is not None:
            if cm_submit_method_host not in os.environ["CM_SUBMIT_METHOD"]:
                os.environ["CM_SUBMIT_METHOD"] += cm_submit_method_host
        else:
            os.environ["CM_SUBMIT_METHOD"] = cm_submit_method_host
        # Server used to archive model outputs
        os.environ["CM_ARCHIVE"] = "hendrix.meteo.fr"
        # Use of system-cleaned FTDIR and RUNDIR
        os.environ["CM_KEEPTMP"] = "1"
        # Everybody can tune the accounting command. But end it with '-j'
        # os.environ["CCM_ACCT"] = "sacct -j"
        # Dedicate place on the servers
        os.environ["MTOOLDIR"] = os.sep.join(["/scratch", "mtool", os.environ["USER"]])
        # Efficient 'ls' on Lustre file system
        os.environ["LFS"] = "lfs ls"
    elif host_name.startswith("ada"):
        # The current machine has a full ECLIS package, with mtool sources
        # Version of Mtool adequate for CNRM-CM
        mtool_root = glob.glob1(os.sep.join([eclis, "Ext_tools"]), "mtool-*")
        mtool_root = [d for d in mtool_root if os.path.isdir(d)]
        mtool_root = sorted(mtool_root)
        os.environ["MTOOL_ROOT"] = mtool_root[-1]
        # Generic name of the nodes for mtool
        mtool_host = "ada"
        os.environ["MTOOL_HOST"] = mtool_host
        if "CM_SUBMIT_METHOD" in os.environ:
            os.environ["CM_SUBMIT_METHOD"] += " --host={}".format(mtool_host)
        else:
            os.environ["CM_SUBMIT_METHOD"] = " --host={}".format(mtool_host)
        # because RUNDIR is on WORKDIR, and not cleaned by system
        os.environ["CM_KEEPTMP"] = "0"
        # CNRM-CM needs a semi-permanent location
        ftdir = os.sep.join([os.environ["WORKDIR", "ftdir"]])
        if not os.path.isdir(ftdir):
            os.makedirs(ftdir)
        os.environ["FTDIR"] = ftdir
        os.environ["CM_ARCHIVE"] = "ergon"
    elif host_name.startswith("login"):
        # Assuming this is neptune@cerfacs
        # The current machine has a full ECLIS package, with mtool sources
        # Version of Mtool adequate for CNRM-CM
        os.environ["MTOOL_ROOT"] = os.sep.join([eclis, "Ext_tools", "mtool"])
        # Generic name of the nodes for mtool
        mtool_host = "neptune"
        os.environ["MTOOL_HOST"] = mtool_host
        # machine used for archiving model outputs
        os.environ["CM_ARCHIVE"] = "globull"
        # Mtool must know how to submit jobs on $MTOOL_HOST
        os.environ["CM_SUBMIT_METHOD"] = "--submitcmd=qsub --submitmethod=pbs --host={}".format(mtool_host)
        # If =1, RUNDIR content is kept after simulation ends ...
        os.environ["CM_KEEPTMP"] = "1"
        # CNRM-CM needs a semi-permanent location
        workdir = os.sep.join(["/scratch", "globc", os.environ["USER"], "workdir"])
        if not os.path.isdir(workdir):
            os.makedirs(workdir)
        os.environ["WORKDIR"] = workdir
        # CNRM-CM needs a semi-permanent location
        ftdir = os.sep.join(["/scratch", "globc", os.environ["USER"], "ftdir"])
        if not os.path.isdir(ftdir):
            os.makedirs(ftdir)
        os.environ["FTDIR"] = ftdir
        # CNRM-CM needs a semi-permanent location
        tmpdir = os.sep.join(["/scratch", "globc", os.environ["USER"], "tmpdir"])
        if not os.path.isdir(tmpdir):
            os.makedirs(tmpdir)
        os.environ["TMPDIR"] = tmpdir
        # used in mtoolrc/include/cnrm-cm.ftndrhmpi.neptunecn
        os.environ["user"] = os.environ["USER"]
    elif host_name.startswith("nemo") and len(host_name) < 6:
        # Assuming this is nemo@cerfacs
        # The current machine has a full ECLIS package, with mtool sources
        # Version of Mtool adequate for CNRM-CM
        os.environ["MTOOL_ROOT"] = os.sep.join([eclis, "Ext_tools", "mtool"])
        # Generic name for of the nodes for mtool
        mtool_host = "nemolenovo"
        os.environ["MTOOL_HOST"] = mtool_host
        # machine used for archiving model outputs
        os.environ["CM_ARCHIVE"] = "nemo"
        # Mtool must know how to submit jobs on $MTOOL_HOST
        os.environ["CM_SUBMIT_METHOD"] = "--submitcmd=sbatch --submitmethod=sbatch --host={}".format(mtool_host)
        # If =1, RUNDIR content is kept after simulation ends ...
        os.environ["CM_KEEPTMP"] = "1"
        # CNRM-CM needs a semi-permanent location
        workdir = os.sep.join(["/scratch", "globc", os.environ["USER"], "CNRM-CM6_BR", "workdir"])
        if not os.path.isdir(workdir):
            os.makedirs(workdir)
        os.environ["WORKDIR"] = workdir
        # CNRM-CM needs a semi-permanent location
        ftdir = os.sep.join(["/scratch", "globc", os.environ["USER"], "CNRM-CM6_BR", "ftdir"])
        if not os.path.isdir(ftdir):
            os.makedirs(ftdir)
        os.environ["FTDIR"] = ftdir
        # CNRM-CM needs a semi-permanent location
        tmpdir = os.sep.join(["/scratch", "globc", os.environ["USER"], "CNRM-CM6_BR", "tmpdir"])
        if not os.path.isdir(tmpdir):
            os.makedirs(tmpdir)
        os.environ["TMPDIR"] = tmpdir
        os.environ["user"] = os.environ["USER"]
    else:
        # Assuming this is a PC or server at CNRM, or a standalone PC (without an archive machine)
        if os.environ.get("ARCHIVE_ROOT", None) is not None:
            os.environ["ARCHIVE_ROOT"] = "none"
            # drives mtool include for defing ftget/ftput
            os.environ["ARCHIVE_METHOD"] = "cp"
        else:
            os.environ["ARCHIVE_ROOT"] = "hendrix.meteo.fr"
            # drives mtool include for defing ftget/ftput
            os.environ["ARCHIVE_METHOD"] = "ftput"
            if not(host_name.startswith("sx") or host_name.startswith("lx")):
                raise Exception("Environment variable ARCHIVE_ROOT must be set")
        if "VGN" in host_name:
            # This is my own VAIO PC
            os.environ["MPI_METHOD"] = "intel"
            os.environ["TMPDIR"] = os.path.expanduser("~/tmp/eclis")
            os.environ["LON_ANETO"] = "no"
            # because no built-in house-keeping
            os.environ["CM_KEEPTMP"] = "0"
        else:
            os.environ["MPI_METHOD"] = "openmpi"
            # If =1, RUNDIR content is kept after simulation ends ...
            os.environ["CM_KEEPTMP"] = "1"
        # Check if the user wants to use cluster Aneto or its PC (or server)
        if os.environ.get("LON_ANETO", "yes") == "yes":
            # Generic name of the nodes for mtool
            mtool_host = "aneto"
            # for a modified sbatch
            os.environ["PATH"] = os.pathsep.join([os.sep.join([eclis, "scripts", "local"]), os.environ["PATH"]])
            os.environ["CM_SUBMIT_METHOD"] = "--submitcmd=sbatch --submitmethod=slurm --host={}".format(mtool_host)
            # Aneto Specifics : must give a root location like /scratch/utmp/ftdir/$USER/eclis on beaufix
            # This can be done once for all in ~/.bash_profile
            # Eclis ensures some house-keeping there (no more than 5 days of data for each experiment)
            scratch = os.environ.get("ECLIS_SCRATCH", None)
            if scratch is None:
                raise Exception("Must set ECLIS_SCRATCH to a location for semi-permanent files on Lustre /cnrm")
            reldir = os.environ.get("RELDIR", None)
            if reldir is not None and not(reldir.startswith("/cnrm/")):
                raise Exception("RELDIR must be set on /cnrm")
        else:
            # The current machine has a full ECLIS package, with mtool sources
            # Generic name of the nodes for mtool
            mtool_host = "local"
            # We use a fake llsubmit as submit method, because Mtool does not provide much choices
            os.environ["PATH"] = os.pathsep.join([os.sep.join([eclis, "scripts"]), os.environ["PATH"]])
            os.environ["CM_SUBMIT_METHOD"] = "--submitcmd=llsubmit --submitmethod=llsubmit --host={}".format(mtool_host)
            scratch = os.sep.join([os.environ["TMPDIR", "scratch"]])
        os.environ["MTOOL_HOST"] = mtool_host
        if not os.path.isdir(scratch):
            os.makedirs(scratch)
        # The current machine must have a full ECLIS package, with mtool sources
        # Version of Mtool adequate for CNRM-CM
        os.environ["MTOOL_ROOT"] = os.sep.join([eclis, "Ext_tools", "mtool"])
        # CNRM-CM needs a semi-permanent location
        workdir = os.sep.join([scratch, "work", os.environ["USER"]])
        if not os.path.isdir(workdir):
            os.makedirs(workdir)
        os.environ["WORKDIR"] = workdir
        # a semi-permanent location for file transfer :
        ftdir = os.sep.join([scratch, "utmp", "ftdir", os.environ["USER"]])
        if not os.path.isdir(ftdir):
            os.makedirs(ftdir)
        os.environ["FTDIR"] = ftdir
    # Mtool stores jobs steps there
    if os.environ.get("MTOOLDIR", None) is None:
        os.environ["MTOOLDIR"] = os.sep.join([os.environ["FTDIR"], "mtool"])
    # Mtool writes its counters in $MTOOL_RC. Do not put it on Lustre (may cause troubles re. flushing delays)
    mtoolrc = os.path.expanduser("~/.mtoolrc")
    mtoolrc_sto = os.sep.join([mtoolrc, "sto"])
    if not os.path.exists(mtoolrc_sto):
        os.makedirs(mtoolrc_sto)
    os.environ["MTOOL_RC"] = mtoolrc
    # Mtool config files for CNRM-CM in python
    eclis_mtool = os.sep.join([eclis, "mtoolrc_python"])
    os.environ["ECLIS_MTOOL"] = os.environ.get("ECLIS_MTOOL", eclis_mtool)
    os.environ["MTOOL_LANGUAGE"] = "python"
    os.environ["MTOOL_SHELL"] = "python"
    # Mtool seeks ECLIS-relevant definitions there :
    os.environ["MTOOL_INCPATH"] = os.pathsep.join([os.sep.join([eclis, "scripts"]),
                                                   eclis_mtool,
                                                   os.sep.join([eclis_mtool, "include"]),
                                                   os.sep.join([eclis_mtool, "include", "python"]),
                                                   os.sep.join([eclis_mtool, "profile"]),
                                                   ".",
                                                   os.environ.get("MTOOL_ALT_ROOT", ""),
                                                   os.environ.get("MTOOL_INCPATH", "")
                                                   ])
    # Put Mtool root into the PATH
    os.environ["PATH"] = os.pathsep.join([os.environ["PATH"], os.sep.join([os.environ["MTOOL_ROOT"], "bin"])])
    # Must have a TMPDIR. Use WORKDIR if needed
    tmpdir = os.environ.get("TMPDIR", None)
    if tmpdir is None:
        tmpdir = os.sep.join([os.environ["WORKDIR", "tmp"]])
        if not os.path.isdir(tmpdir):
            os.makedirs(tmpdir)
        os.environ["TMPDIR"] = tmpdir

    # Mtool do use ~/tmp (really true ?). If must create it, actually link to TMPDIR
    home_tmpdir = os.path.expanduser("~/tmp")
    if not os.path.exists(home_tmpdir):
        os.symlink(tmpdir, home_tmpdir)
