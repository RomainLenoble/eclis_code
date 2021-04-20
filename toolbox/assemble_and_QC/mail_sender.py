#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Functions to ncrcat the different files.
"""

from __future__ import unicode_literals, print_function, absolute_import, division

import argparse
import smtplib
import os
import subprocess

from toolbox.assemble_and_QC.parser_utilities import check_none_or_other, check_bool
from toolbox.assemble_and_QC.logger import get_logger


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sender", type=check_none_or_other, help="Person who sends the email")
    parser.add_argument("--dest", type=check_none_or_other, help="Person who receives the email")
    parser.add_argument("--subject", type=check_none_or_other, help="Subject of the email")
    parser.add_argument("--text", type=check_none_or_other, help="Text of the email")
    parser.add_argument("--eclis_smtp", type=check_none_or_other, help="Which smtp server should be used")
    parser.add_argument("--perform", type=check_bool, help="Should mail be sent?")
    return parser.parse_args()


def change_node(function):

    def changed_function(sender=None, dest=None, subject=None, text=None, eclis_smtp=None, perform=None):
        if sender is None:
            sender = os.environ["ECLIS_DEFAULT_SENDER"]
        if eclis_smtp is None:
            eclis_smtp = os.environ["ECLIS_SMTP"]
        if perform is None:
            perform = bool(os.environ.get("ECLIS_SEND_MAIL", True))
        current_script = os.path.abspath(__file__)
        eclis_path = os.path.dirname(os.path.dirname(os.path.dirname(current_script)))
        command = 'ssh {} \'module load {} ; export PYTHONPATH=$PYTHONPATH:{} ; ' \
                  'python {} --sender="{}" --dest="{}" --subject="{}" --text="{}" ' \
                  '--perform="{}" --eclis_smtp="{}"\''.format(target, python_version, eclis_path, current_script,
                                                              sender, dest, subject, text, perform, eclis_smtp)
        subprocess.check_call(command, shell=True)

    logger = get_logger()
    sys_name = os.uname()[1]
    if sys_name.startswith("beaufix") and not(sys_name.startswith("beaufixtransfert")
                                              or sys_name.startswith("beaufixlogin")):
        target = os.environ.get("ECLIS_PING_NODE", "beaufixtransfert7")
        python_version = "python/2.7.17"
    elif sys_name.startswith("prolix") and not(sys_name.startswith("prolixtransfert")
                                               or sys_name.startswith("prolixlogin")):
        target = os.environ.get("ECLIS_PING_NODE", "prolixtransfert7")
        python_version = "python/2.7.17"
    if sys_name.startswith("belenos") and not(sys_name.startswith("belenostransfert")
                                              or sys_name.startswith("belenoslogin")):
        target = os.environ.get("ECLIS_PING_NODE", "belenostransfert2")
        python_version = "python/3.7.6nomkl"
    elif sys_name.startswith("taranis") and not(sys_name.startswith("taranistransfert")
                                                or sys_name.startswith("taranislogin")):
        target = os.environ.get("ECLIS_PING_NODE", "taranistransfert2")
        python_version = "python/3.7.6nomkl"
    else:
        target = None
        python_version = "python"
    if target is None:
        logger.debug("Send mail on current node %s" % sys_name)
        return function
    else:
        logger.debug("Send mail on target node %s" % target)
        return changed_function


@change_node
def send_mail(sender=None, dest=None, subject=None, text=None, eclis_smtp=None, perform=None):
    logger = get_logger()
    if sender is None:
        sender = os.environ["ECLIS_DEFAULT_SENDER"]
    logger.debug("eclis sender: %s" % sender)
    if eclis_smtp is None:
        eclis_smtp = os.environ["ECLIS_SMTP"]
    logger.debug("eclis smtp: %s" % eclis_smtp)
    if perform is None:
        perform = bool(os.environ.get("ECLIS_SEND_MAIL", True))
    logger.debug("eclis send mail: %s" % perform)
    if dest is not None and perform:
        msg = "From: {}\nSubject: {}\n\n{}".format(sender, subject, text)
        logger.debug("Initialize smtp")
        smtp = smtplib.SMTP(eclis_smtp)
        logger.debug("Connect to smtp server")
        smtp.connect(host=eclis_smtp)
        logger.debug("Send mail")
        smtp.sendmail(sender, dest, msg)
        logger.debug("Close smtp connection")
        smtp.close()


if __name__ == "__main__":
    send_mail(**parse_args().__dict__)
