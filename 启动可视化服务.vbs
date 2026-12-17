' Start (or skip if already running) the local static server, no console window.
' Locates start_server.py next to this script: no hardcoded path, no non-ASCII text.
Set ws = CreateObject("WScript.Shell")
dir = Left(WScript.ScriptFullName, InStrRev(WScript.ScriptFullName, "\") - 1)
py = """" + dir + "\start_server.py"""
cmd = """D:\conda\conda\pythonw.exe""" & " " & py
ws.Run cmd, 0, False
