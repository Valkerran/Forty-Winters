#!/usr/bin/env python3
"""video_from_hw.py TAKE OUT.mp4 [plan|encode] - the show as a video, from a take of record_video.sh.

Nothing is drawn or replaced: every picture and all the sound is what came out of the machine's HDMI
socket. Three things are undone, all of them the capture's doing:
  - the stick takes 60 pictures a second of the machine's 50.125: the repeats are dropped
  - 576p shows a C64 pixel 1.875 wide and 2 high: each one is read out and drawn as a 9 x 9 block
  - the machine makes 47983 sound samples a second and the stick calls them 48000: the sound gets its
    true speed, and with it its true pitch, back
"""
import os, subprocess, sys
import numpy as np
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS, FRAMES, W, H = 985248 / 19656, 21164, 352, 240
REF = os.path.join(root, "release/forty-winters-preview.mp4")
FF = ["nice", "ffmpeg", "-v", "fatal", "-nostdin"]


def packets(f):
    """time and checksum of every picture the stick sent, without decoding"""
    a = [l.split(",") for l in subprocess.run(FF + ["-i", f, "-map", "0:v", "-c", "copy", "-f", "framemd5", "-"],
         capture_output=True, text=True).stdout.splitlines() if not l.startswith("#")]
    return np.array([int(x[1]) for x in a]) / 1000, [x[5].strip() for x in a]


def numbers(new):
    """machine frame number of every captured picture: a straight line that never puts a change on a repeat"""
    n = np.flatnonzero(new); i = np.arange(len(new)); best = (len(n) + 1,)
    for ppm in range(-1500, 1501, 5):
        r = FPS / 60 * (1 + ppm * 1e-6); f = (n * r) % 1        # a change at n needs floor(n r + p) > floor((n-1) r + p)
        for p in np.arange(0, 1, 1 / 256):
            bad = int(((f + p) % 1 >= r).sum())
            if bad < best[0]: best, tie = (bad, ppm, p), [(ppm, p)]
            elif bad == best[0]: tie.append((ppm, p))
    t = np.array(tie); ppm = np.median(t[:, 0]); p = np.median(t[t[:, 0] == t[np.abs(t[:, 0] - ppm).argmin(), 0], 1])
    num = np.floor(i * FPS / 60 * (1 + ppm * 1e-6) + p).astype(int)
    # where a repeat falls right on the edge, the stick may put it one picture earlier or later: exchange the two
    step = np.r_[True, np.diff(num) > 0]; left = 0
    for x in np.flatnonzero(new & ~step):
        if step[x - 1] and not new[x - 1]: num[x - 1] -= 1
        elif x + 1 < len(new) and step[x + 1] and not new[x + 1]: num[x] += 1
        else: left += 1
    return num, left, ppm, p


def pixels(f, ss=0, n=None):
    """the C64's own pixels, W x H, of every captured picture"""
    p = subprocess.Popen(FF + ["-ss", str(ss), "-i", f] + (["-frames:v", str(n)] if n else []) +
                         ["-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=1 << 24)
    xs = np.floor((np.arange(16, 16 + W) + .5) * 1.875 - 1.5).astype(int); y = np.arange(24, 24 + H) * 2
    while len(b := p.stdout.read(720 * 576 * 3)) == 720 * 576 * 3:
        yield np.frombuffer(b, np.uint8).reshape(576, 720, 3), xs, y


def small(take, num):
    """a small grey copy of every machine frame of the take (0: none), and of every frame of the reference"""
    def grey(args, n):
        b = subprocess.run(FF + args + ["-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        return np.frombuffer(b, np.uint8).reshape(-1, 40, 44)[:n].astype(np.int16)
    from concurrent.futures import ThreadPoolExecutor as T
    with T(2) as t:
        a = t.submit(grey, ["-i", take, "-vf", "crop=660:480:28:48,scale=44:40:flags=area"], len(num))
        b = t.submit(grey, ["-i", REF, "-vf", "scale=44:40:flags=area"], FRAMES)
        a, b = a.result(), b.result()
    first = np.unique(num, return_index=True)
    m = np.zeros((num[-1] + 1, 40, 44), np.int16); have = np.zeros(num[-1] + 1, bool)
    m[first[0]], have[first[0]] = a[first[1]], True
    return m, have, b


def begin(m, ref):
    """the machine frame on which show frame 0 appears, found separately at places where a lot moves"""
    lo = range(0, 600); out = []
    mv = np.abs(np.diff(ref, axis=0)).mean((1, 2)); at = [s + int(mv[s:s + 900].argmax()) for s in range(300, 20400, 900)]
    for s in at:
        s = max(20, min(s, len(ref) - 40))
        if s + 12 + lo[-1] > len(m): continue
        r = ref[s - 12:s + 12]
        e = np.array([np.abs(m[s - 12 + k:s + 12 + k] - r).mean() for k in lo]); out.append((s, int(e.argmin()), e.min(), np.partition(e, 3)[3]))
    return out


def sound(wav, mix, rough, hop=48):
    """how the take's sound lies against the score: seconds of the take = a + b * seconds of the show"""
    import scipy.io.wavfile as wf, scipy.signal as sg
    def onsets(f):                                          # rise of the level in eight bands, 1000 times a second
        r, w = wf.read(f); w = w.astype(np.float32).mean(1) / 32768
        if r != 48000: w = sg.resample_poly(w, 160, 147)
        q, _, z = sg.stft(w, 48000, nperseg=1024, noverlap=1024 - hop, boundary=None); z = np.abs(z)
        e = np.array([np.log(z[(q >= a) & (q < b)].sum(0) + 1e-3) for a, b in zip((60, 150, 300, 600, 1200, 2400, 4800, 8000), (150, 300, 600, 1200, 2400, 4800, 8000, 14000))])
        return np.maximum(e[:, 5:] - e[:, :-5], 0)
    a, b = onsets(wav), onsets(mix); pts = []
    for t in np.arange(4, 408, 8.0):
        x = b[:, int(t * 1000):int(t * 1000) + 8000]; o = int((t + rough) * 1000) - 600; y = a[:, o:o + 9200]
        if x.shape[1] < 8000 or y.shape[1] < 9200: continue
        x = x - x.mean(1, keepdims=True); y = y - y.mean(1, keepdims=True); n = 1 << 15
        c = np.fft.irfft((np.fft.rfft(y, n) * np.conj(np.fft.rfft(x, n))).sum(0), n)[:1200]
        pts.append((t + 4, (o + c.argmax()) / 1000 + 4, c.max() / np.sqrt((x ** 2).sum() * (y ** 2).sum())))
    p = np.array(pts); ok = p[:, 2] > .3; slope = np.median(np.diff(p[ok, 1]) / np.diff(p[ok, 0])); r = p[:, 1] - slope * p[:, 0]; ok &= np.abs(r - np.median(r[ok])) < .05
    for _ in range(4):
        q = np.polyfit(p[ok, 0], p[ok, 1], 1); r = p[:, 1] - np.polyval(q, p[:, 0]); ok = np.abs(r) < .012
    return q[1], q[0], ok.mean(), np.abs(r[ok]).max(), np.c_[p, r]


def part(job):
    """one stretch of the show, picture only"""
    take, out, use = job; TAG = "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
    v = subprocess.Popen(FF + ["-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "985248/19656", "-i", "-", "-an", "-vf",
        f"scale={W*9}:{H*9}:flags=neighbor:out_color_matrix=bt709:out_range=tv,format=yuv420p,pad=3840:2160:(ow-iw)/2:0:black,{TAG}",
        "-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "16", "-b:v", "0", "-maxrate", "120M", "-bufsize", "240M",
        "-g", "100", "-bf", "2", "-spatial-aq", "1", "-profile:v", "high", out], stdin=subprocess.PIPE)
    ss = max(0, use[0] / 60 - 1); cur = -1; have = packets(take)[0]; base = int((have < ss - .0005).sum()) if ss else 0
    it = pixels(take, ss); cur = base - 1
    for u in use:
        while cur < u: f, xs, y = next(it); cur += 1
        g = f[:, xs].astype(np.uint16); v.stdin.write(((g[y] + g[y + 1] + 1) >> 1).astype(np.uint8).tobytes())
    v.stdin.close(); return v.wait()


def encode(take, out, num, k0, a, b, frames=FRAMES, parts=3):
    want = {}
    for n, k in enumerate(num): want.setdefault(int(k) - k0, n)
    use = [want.get(s) for s in range(frames)]; lost = sum(u is None for u in use)
    for s in range(1, frames): use[s] = use[s - 1] if use[s] is None else use[s]          # a lost picture: the one before stays
    from multiprocessing import Pool
    cut = [frames * i // parts // 100 * 100 for i in range(parts)] + [frames]; names = [f"{out}.{i}.mp4" for i in range(parts)]
    with Pool(parts) as pool: assert not any(pool.map(part, [(take, n, use[x:y]) for n, x, y in zip(names, cut, cut[1:])]))
    with open(out + ".txt", "w") as f: f.writelines(f"file '{os.path.abspath(n)}'\n" for n in names)
    r = subprocess.run(FF + ["-y", "-f", "concat", "-safe", "0", "-i", out + ".txt", "-ss", f"{a:.6f}", "-i", take[:-4] + ".wav", "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-af", f"asetrate={round(48000 * b)},aresample=48000:filter_size=128:cutoff=0.98", "-c:a", "aac", "-b:a", "384k",
        "-t", f"{frames / FPS:.6f}", "-movflags", "+faststart", out])
    for n in names + [out + ".txt"]: os.remove(n)
    assert not r.returncode; return lost


if __name__ == "__main__":
    take, out = sys.argv[1], sys.argv[2]
    t, h = packets(take); new = np.array([True] + [x != y for x, y in zip(h, h[1:])])
    gap = np.diff(t); num, bad, ppm, p = numbers(new)
    print(f"{len(t)} pictures, longest gap {gap[60:].max() * 1000:.0f} ms, mean rate {(len(t) - 61) / (t[-1] - t[60]):.4f}; "
          f"{ppm:+.0f} ppm; {bad} changes fall on a repeat; machine frames without a picture: {(np.diff(num) > 1).sum()}")
    m, have, ref = small(take, num); at = begin(m, ref); k0 = int(np.median([x[1] for x in at]))
    print("show frame 0 is machine frame", k0, "; found at each place:", " ".join(f"{s}:{k - k0:+d}" for s, k, e, e2 in at))
    a, b, ok, r, pts = sound(take[:-4] + ".wav", os.path.join(root, "build/music_sp.wav"), k0 / FPS)
    print(f"sound: starts {a:.3f} s into the take (picture: about {t[np.argmax(num >= k0)]:.3f} s), {(b - 1) * 1e6:+.0f} ppm, {ok * 100:.0f} % of places agree within {r * 1000:.0f} ms")
    np.savez(take[:-4] + ".npz", num=num, k0=k0, a=a, b=b)
    if len(sys.argv) > 3 and sys.argv[3] == "plan": raise SystemExit
    print("frames missing in the take:", encode(take, out, num, k0, a, b))
