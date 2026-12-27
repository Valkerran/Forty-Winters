#!/usr/bin/env python3
"""Tests on the machine what happens when the demo is started from its own file browser: are the
settings taken from the .cfg, is the data found and loaded? Uses the RAM disk /Temp only (1 MB,
gone when the machine is switched off), so of the .reu just the first 512 KB are read there; the
rest is what tools/run_hw.py has put into the REU before.
loadtest_hw.py full | nocfg | noreu"""
import ftplib, io, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from u64 import U64, DEMO, q
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rel = os.path.join(root, "release", "forty-winters")
mode = sys.argv[1] if len(sys.argv) > 1 else "full"
orig = json.load(open(os.path.join(root, "build", "original-machine-config.json")))
u = U64()
u.reset(); time.sleep(2)
u.apply(DEMO)                                              # so that the REU can be written
time.sleep(1)
u.reu_write(bytes(512), 0)                                 # no signature: the program has to load its data
u.apply({k: orig[k[0]][k[1]] for k in DEMO})               # the owner's own settings again
f = ftplib.FTP(u.host, timeout=20); f.login()
f.cwd("/Temp")
try:
    f.mkd("forty-winters")
except ftplib.error_perm:
    pass
f.cwd("/Temp/forty-winters")
for n in f.nlst():
    if n not in (".", ".."):
        try: f.delete(n)
        except ftplib.error_perm: pass
files = {"forty-winters.prg": None, "forty-winters.cfg": None, "forty-winters.reu": 512 * 1024}
if mode == "nocfg": del files["forty-winters.cfg"]
if mode == "noreu": del files["forty-winters.reu"]
for n, most in files.items():
    f.storbinary("STOR " + n, io.BytesIO(open(os.path.join(rel, n), "rb").read()[:most]))
print("on the RAM disk:", f.nlst())
print("before: turbo", u.get("U64 Specific Settings", "Turbo Control"), "| REU", u.get("C64 and Cartridge Settings", "RAM Expansion Unit"), u.get("C64 and Cartridge Settings", "REU Size"))
print("run:", u.req("PUT", "/v1/runners:run_prg?file=" + q("/Temp/forty-winters/forty-winters.prg")))
time.sleep(12)
wrong = {k: u.get(*k) for k, v in DEMO.items() if str(u.get(*k)).strip() != str(v).strip()}
print("settings that are not as in the .cfg:", wrong or "none")
fr = [int.from_bytes(u.read(6, 2), "little")]; time.sleep(2); fr.append(int.from_bytes(u.read(6, 2), "little"))
print("show frame", fr, "- running" if 90 < fr[1] - fr[0] < 130 else "- NOT running")
