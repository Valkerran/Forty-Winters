#!/usr/bin/env python3
"""Puts the finished demo into release/forty-winters: the program, its settings file, its data and
the readme. Called at the end of tools/build.py; everything in the folder is made by the build."""
import os, re, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "forty-winters"


def release(frames):
    out = os.path.join(ROOT, "release", NAME)
    os.makedirs(out, exist_ok=True)
    for ext in ("prg", "cfg", "reu"):
        shutil.copyfile(os.path.join(ROOT, "build", f"{NAME}.{ext}"), os.path.join(out, f"{NAME}.{ext}"))
    sec = round(frames * 63 * 312 / 985248)
    text = open(os.path.join(ROOT, "src", "readme.txt"), encoding="ascii").read()
    text = text.replace("@MINUTES@", f"{sec // 60} minutes and {sec % 60} seconds, all of it").replace("@REU@", str(round(os.path.getsize(os.path.join(out, NAME + ".reu")) / 2 ** 20)))
    assert "@" not in text, re.findall(r"@\w*@?", text)
    assert max(map(len, text.splitlines())) <= 72, [l for l in text.splitlines() if len(l) > 72]
    with open(os.path.join(out, "readme.txt"), "w", newline="\r\n", encoding="ascii") as f:
        f.write(text.lstrip("\n"))
    return out
