#!/usr/bin/env python3
"""Talks to a C64 Ultimate: settings, programs, REU, and its video/audio streams.

Everything goes through the machine's own published network services (REST on
port 80 and the DMA service on port 64). Settings changed here are volatile:
nothing is ever written to flash, so a power cycle undoes them.
"""
import json, os, socket, struct, sys, threading, time, urllib.parse, urllib.request

HOST = os.environ.get("U64_HOST", "192.168.40.10")
q = lambda s: urllib.parse.quote(s, safe="")


class U64:
    def __init__(self, host=HOST):
        self.host = host

    # --- REST -------------------------------------------------------------
    def req(self, method, path, data=None, tries=6):
        r = urllib.request.Request(f"http://{self.host}{path}", data=data, method=method)
        if data is not None:
            r.add_header("Content-Type", "application/octet-stream")
        last = None
        for _ in range(tries):
            try:
                with urllib.request.urlopen(r, timeout=15) as f:
                    return f.read()
            except urllib.error.HTTPError as e:
                raise SystemExit(f"{method} {path}: {e.code} {e.read()[:200]}")
            except OSError as e:
                last = e
                time.sleep(1)
        raise SystemExit(f"{method} {path}: {last}")

    def get(self, cat, item):
        v = json.loads(self.req("GET", f"/v1/configs/{q(cat)}/{q(item)}"))[cat][item]
        return v["current"] if isinstance(v, dict) else v

    def set(self, cat, item, value):
        e = json.loads(self.req("PUT", f"/v1/configs/{q(cat)}/{q(item)}?value={q(str(value))}"))
        if e.get("errors"):
            raise SystemExit(f"set {cat}/{item}={value}: {e['errors']}")

    def apply(self, settings):
        """Sets {(category, item): value}, touching only what differs. Returns the old values."""
        old = {}
        for (c, i), v in settings.items():
            cur = self.get(c, i)
            if str(cur).strip() != str(v).strip():
                old[(c, i)] = cur
                self.set(c, i, v)
        return old

    def read(self, addr, n):
        return self.req("GET", f"/v1/machine:readmem?address={addr:04X}&length={n}")

    def write(self, addr, data):
        for at in range(0, len(data), 128):
            self.req("PUT", f"/v1/machine:writemem?address={addr+at:04X}&data={bytes(data[at:at+128]).hex()}")

    def run_prg(self, prg):
        return self.req("POST", "/v1/runners:run_prg", prg)

    def reset(self):
        self.req("PUT", "/v1/machine:reset")

    def reboot(self):
        self.req("PUT", "/v1/machine:reboot")
        time.sleep(5)

    # --- DMA service: REU upload -------------------------------------------
    def reu_write(self, data, addr=0, progress=False):
        CH = 32768
        s = socket.create_connection((self.host, 64), timeout=30)
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        t = time.time()
        for at in range(0, len(data), CH):
            block = data[at:at + CH]
            a = addr + at
            pkt = struct.pack("<HH", 0xFF07, len(block) + 3) + bytes((a & 255, a >> 8 & 255, a >> 16 & 255)) + block
            s.sendall(pkt)
            if progress and at % (CH * 16) == 0:
                print(f"\r  REU {at/1048576:5.1f} / {len(data)/1048576:.1f} MB", end="", flush=True)
        # identify = a round trip, so everything before it has been written
        s.sendall(struct.pack("<HH", 0xFF0E, 0))
        s.recv(64)
        s.close()
        if progress:
            print(f"\r  REU {len(data)/1048576:.1f} MB in {time.time()-t:.1f}s            ")

    # --- streams ------------------------------------------------------------
    def myip(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as p:
            p.connect((self.host, 80))
            return p.getsockname()[0]

    def capture_frames(self, n=1, skip=2, timeout=8.0):
        """n frames as numpy arrays (lines x 384) of colour indices, from the VIC stream."""
        import numpy as np
        frames = []
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 23)
            s.bind(("0.0.0.0", 11000))
            s.settimeout(1.0)
            self.req("PUT", f"/v1/streams/video:start?ip={self.myip()}")
            try:
                cur, got, end, seen = None, 0, time.time() + timeout, 0
                while len(frames) < n and time.time() < end:
                    try:
                        p = s.recv(2048)
                    except socket.timeout:
                        continue
                    if len(p) != 780:
                        continue
                    seq, fr, line, w, h, bpp, enc = struct.unpack("<HHHHBBH", p[:12])
                    last, line = line >> 15, line & 0x7FFF
                    if line == 0:
                        cur, got = np.zeros((272 + 40, 384), np.uint8), 0
                    if cur is None or line + h > cur.shape[0]:
                        continue
                    b = np.frombuffer(p[12:], np.uint8).reshape(h, w // 2)
                    cur[line:line + h, 0::2] = b & 15
                    cur[line:line + h, 1::2] = b >> 4
                    got += h
                    if last:
                        seen += 1
                        if seen > skip and got == line + h:
                            frames.append((fr, cur[:line + h].copy()))
                        cur = None
            finally:
                self.req("PUT", "/v1/streams/video:stop")
        return frames

    def capture_audio(self, seconds, path=None):
        """Stereo int16 samples from the audio stream (47983 Hz on PAL)."""
        import numpy as np
        pcm, lost, last = bytearray(), 0, None
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 22)
            s.bind(("0.0.0.0", 11001))
            s.settimeout(1.0)
            self.req("PUT", f"/v1/streams/audio:start?ip={self.myip()}")
            try:
                end = time.time() + seconds
                while time.time() < end:
                    try:
                        p = s.recv(2048)
                    except socket.timeout:
                        continue
                    if len(p) != 770:
                        continue
                    num = p[0] | p[1] << 8
                    if last is not None:
                        gap = (num - last - 1) & 0xFFFF
                        lost += gap
                        pcm += bytes(768 * min(gap, 50))
                    last = num
                    pcm += p[2:]
            finally:
                self.req("PUT", "/v1/streams/audio:stop")
        a = np.frombuffer(bytes(pcm), "<i2").reshape(-1, 2)
        if path:
            import wave
            with wave.open(path, "wb") as w:
                w.setnchannels(2); w.setsampwidth(2); w.setframerate(47983)
                w.writeframes(a.tobytes())
        return a, lost


# the settings the demo needs
DEMO = {
    ("U64 Specific Settings", "System Mode"): "PAL",
    ("U64 Specific Settings", "Turbo Control"): "C64U Turbo Registers",
    ("U64 Specific Settings", "Badline Timing"): "Enabled",
    ("C64 and Cartridge Settings", "RAM Expansion Unit"): "Enabled",
    ("C64 and Cartridge Settings", "REU Size"): "16 MB",
    ("C64 and Cartridge Settings", "Map Ultimate Audio $DF20-DFFF"): "Enabled",
    ("C64 and Cartridge Settings", "Command Interface"): "Enabled",
    ("SID Addressing", "UltiSID 1 Address"): "$D400",
    ("SID Addressing", "UltiSID 2 Address"): "$D420",
    ("SID Addressing", "UltiSID Range Split"): "1/4 (A7,A8)",
    ("SID Addressing", "Auto Address Mirroring"): "Disabled",
    ("UltiSID Configuration", "UltiSID 1 Combined Waveforms"): "8580",
    ("UltiSID Configuration", "UltiSID 2 Combined Waveforms"): "8580",
    # adds a constant to each SID, times its volume: every change of volume is then a thump
    ("UltiSID Configuration", "UltiSID 1 Digis Level"): "Off",
    ("UltiSID Configuration", "UltiSID 2 Digis Level"): "Off",
    # eight SIDs and seven sampler channels together: this keeps them in balance, and from clipping
    ("Audio Mixer", "Vol UltiSid 1"): "-6 dB",
    ("Audio Mixer", "Vol UltiSid 2"): "-6 dB",
    ("Audio Mixer", "Vol Sampler L"): " 0 dB",
    ("Audio Mixer", "Vol Sampler R"): " 0 dB",
    ("Audio Mixer", "Pan UltiSID 1"): "Left 2",
    ("Audio Mixer", "Pan UltiSID 2"): "Right 2",
    ("LED Strip Settings", "LedStrip Mode"): "Programmatic",
    # Never set "Keyboard Lighting" to Programmatic: on firmware 1.2.1 one machine's
    # firmware stopped driving the key LEDs for good after such a session.
}
