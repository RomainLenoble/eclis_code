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


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sender", default=os.environ["USER"], help="Person who sends the email")
    parser.add_argument("--dest", help="Person who receives the email")
    parser.add_argument("--subject", help="Subject of the email")
    parser.add_argument("--text", help="Text of the email")
    return parser.parse_args()


def change_node(function):

    def changed_function(sender=os.environ["USER"], dest=None, subject=None, text=None):
        ssh_tunnel = subprocess.Popen("ssh {}".format(target), stdin=subprocess.PIPE, shell=True)
        command = 'module load python/2 ; {} --sender="{}" --dest="{}" --subject="{}" --text="{}"'.format(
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
        target = "belenostransfert7"
    elif sys_name.startswith("taranis") and not(sys_name.startswith("taranistransfert")
                                               or sys_name.startswith("taranislogin")):
        target = "taranistransfert7"
    else:
        target = None
    if target is None:
        return function
    else:
        return changed_function


@change_node
def send_mail(sender=os.environ["ECLIS_DEFAULT_SENDER"], dest=None, subject=None, text=None):
    if dest is not None and bool(os.environ.get("ECLIS_SEND_MAIL", True)):
        msg = "From: {}\nSubject: {}\n\n{}".format(sender, subject, text)
        smtp = smtplib.SMTP(os.environ["ECLIS_SMTP"])
        smtp.sendmail(sender, dest, msg)
        smtp.close()


if __name__ == "__main__":
    send_mail(**parse_args().__dict__)
