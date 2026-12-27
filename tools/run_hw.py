#!/usr/bin/env python3
"""Runs the built show on the C64 Ultimate: settings, REU upload, program."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from u64 import U64, DEMO
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
u = U64()
u.reset()                                                  # nothing may play from the REU while it is being filled
time.sleep(1)
u.apply(DEMO)
reu = open(os.path.join(root, "build/forty-winters.reu"), "rb").read()
u.reu_write(reu, progress=True)
u.run_prg(open(os.path.join(root, "build/forty-winters.prg"), "rb").read())
print("running on", u.host)
