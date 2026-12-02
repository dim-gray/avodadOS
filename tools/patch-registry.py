#!/usr/bin/env python3
"""Make the avocados shell the default desktop by adding a Winlogon Shell value to ReactOS's
registry.inf (UTF-16). Applied by the installer itself, so no restart and no helper script.

usage: patch-registry.py registry.inf registry.patched.inf
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
text = open(src, "rb").read().decode("utf-16")  # the BOM is consumed here

block = (
    "\r\n; avocados: use the avocados shell instead of explorer\r\n"
    'HKLM,"SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Winlogon","Shell",0x00020000,'
    '"%SystemRoot%\\avocados\\avocados-shell.exe"\r\n'
)
idx = text.find("[AddReg]")
if idx < 0:
    sys.exit("registry.inf has no [AddReg] section")
eol = text.find("\n", idx) + 1
patched = text[:eol] + block + text[eol:]
open(dst, "wb").write(b"\xff\xfe" + patched.encode("utf-16-le"))
print("patched", dst)
