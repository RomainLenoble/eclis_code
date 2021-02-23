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

from toolbox.assemble_and_QC.parser_utilities import check_none_or_other


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sender", type=check_none_or_other, help="Person who sends the email")
    parser.add_argument("--dest", type=check_none_or_other, help="Person who receives the email")
    parser.add_argument("--subject", type=check_none_or_other, help="Subject of the email")
    parser.add_argument("--text", type=check_none_or_other, help="Text of the email")
    return parser.parse_args()


def change_node(function):

    def changed_function(sender=None, dest=None, subject=None, text=None):
        if sender is None:
            sender = os.environ["ECLIS_DEFAULT_SENDER"]
        ssh_tunnel = subprocess.Popen("ssh {}".format(target), stdin=subprocess.PIPE, shell=True)
        command = 'module load python ; {} --sender="{}" --dest="{}" --subject="{}" --text="{}"'.format(
            os.path.abspath(__file__), sender, dest, subject, text)
        subprocess.check_call(command, stdin=ssh_tunnel, shell=True)

    sys_name = os.uname()[1]
    if sys_name.startswith("beaufix") and not(sys_name.startswith("beaufixtransfert")
                                              or sys_name.startswith("beaufixlogin")):
        target = "beaufixtransfert7"
    elif sys_name.startswith("prolix") and not(sys_name.startswith("prolixtransfert")
                                               or sys_name.startswith("prolixlogin")):
        target = "prolixtransfert7"
    if sys_name.startswith("belenos") and not(sys_name.startswith("belenostransfert")
                                              or sys_name.startswith("belenoslogin")):
        target = "belenostransfert2"
    elif sys_name.startswith("taranis") and not(sys_name.startswith("taranistransfert")
                                               or sys_name.startswith("taranislogin")):
        target = "taranistransfert2"
    else:
        target = None
    if target is None:
        return function
    else:
        return changed_function


@change_node
def send_mail(sender=None, dest=None, subject=None, text=None):
    if sender is None:
        sender = os.environ["ECLIS_DEFAULT_SENDER"]
    if dest is not None and bool(os.environ.get("ECLIS_SEND_MAIL", True)):
        msg = "From: {}\nSubject: {}\n\n{}".format(sender, subject, text)
        smtp = smtplib.SMTP(os.environ["ECLIS_SMTP"])
        smtp.connect()
        smtp.sendmail(sender, dest, msg)
        smtp.close()


if __name__ == "__main__":
    send_mail(**parse_args().__dict__)
