# -*- coding: utf-8 -*-
"""Start the local static server on port 8765 only if it is not already running.
Idempotent: safe to call multiple times (e.g. at every login)."""
import os
import socket
import subprocess
import sys

PORT = 8765
HERE = os.path.dirname(os.path.abspath(__file__))
PYTHONW = r"D:\conda\conda\pythonw.exe"


def port_open():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", PORT)) == 0
    finally:
        s.close()


if port_open():
    print("already running on port %d, skip" % PORT)
    sys.exit(0)

args = [PYTHONW, "-m", "http.server", str(PORT), "--bind", "127.0.0.1", "--directory", HERE]
# DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP -> no console window, outlives launcher
flags = 0x00000008 | 0x00000200
subprocess.Popen(args, creationflags=flags,
                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
print("started static server on port %d (dir=%s)" % (PORT, HERE))
