#!/usr/bin/env python3
"""Checks the score (music21) and its rendered sound (librosa, pyloudnorm). Needs those three:
    python3 -m venv --system-site-packages V && V/bin/pip install music21 librosa pyloudnorm
    V/bin/python tools/check_music.py [build/music_sp.wav]"""
import collections, os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from music21 import chord, interval, key, note, pitch, stream, voiceLeading
from music import CUE, compose
from player import DRUM, FPS, Player
import samples

SECT = [("prologue", 36), ("house", 36), ("room", 24), ("tv", 20), ("tunnel", 20), ("years", 30), ("attic", 42), ("flight", 18), ("door", 36), ("type", 24), ("joy", 24), ("wish", 20)]
UNPITCHED = {"sleigh", "crash", "swell", "kick", "snare", "wind", "fire", "boom", "whistle", "shimmer", "key", "tvon", "timp"}
p = compose(Player(CUE["end"]))
allnotes = []                                              # start, end, midi, who
for (c, v), lst in p.v.items():
    lst = sorted(lst, key=lambda q: q[0])
    for i, (f, d, m, inst, vel, det, arp, sl) in enumerate(lst):
        if inst in DRUM: continue
        e = min(f + d, lst[i + 1][0] if i + 1 < len(lst) else CUE["end"])
        for a in (arp or [0]):
            allnotes.append((f, e, int(m + a), f"sid{c}.{v} {inst}"))
for f, name, m, vol, pan, dur, *_ in p.smp:
    if name in UNPITCHED: continue
    root = samples.BANK[name][2]
    allnotes.append((f, f + (dur or 25), int(m if m is not None else root), "smp " + name))
allnotes.sort()
names = [s for s, _ in SECT]
print(f"{'section':9s} {'key (music21)':14s} {'r':>5s}  clashes  worst")
for i, (s, beat) in enumerate(SECT):
    a, b = CUE[s], CUE[names[i + 1]] if i + 1 < len(names) else CUE["coda"]
    ns = [q for q in allnotes if a <= q[0] < b]
    st = stream.Stream()
    for f, e, m, w in ns:
        n = note.Note(m); n.quarterLength = max(.05, (e - f) / beat); st.insert((f - a) / beat, n)
    k = st.analyze("key")
    # semitones and minor ninths that really sound together for half a beat or more
    clash = collections.Counter(); tot = 0; ex = {}
    for x in range(len(ns)):
        for y in range(x + 1, len(ns)):
            if ns[y][0] >= ns[x][1]: 
                if ns[y][0] > ns[x][0] + 400: break
                continue
            ov = min(ns[x][1], ns[y][1]) - ns[y][0]
            if ov < beat * .5: continue
            tot += 1
            d = abs(ns[x][2] - ns[y][2])
            if d % 12 in (1, 11) and d < 14:
                q = tuple(sorted((ns[x][3], ns[y][3]))); clash[q] += 1
                ex.setdefault(q, (round((ns[y][0] - a) / beat, 2), pitch.Pitch(ns[x][2]).nameWithOctave, pitch.Pitch(ns[y][2]).nameWithOctave))
    n = sum(clash.values())
    print(f"{s:9s} {str(k):14s} {k.correlationCoefficient:5.2f}  {n:4d} of {tot} ({100*n/max(1,tot):.1f}%)")
    for q, c in clash.most_common(4):
        print(f"            {c:4d}  {q[0]} / {q[1]}, e.g. beat {ex[q][0]}: {ex[q][1]} with {ex[q][2]}")
    # melody (sid0.0) against the second voice (sid0.1)
    mel = {q[0]: q[2] for q in ns if q[3].startswith("sid0.0")}; sec = {q[0]: q[2] for q in ns if q[3].startswith("sid0.1")}
    t = sorted(set(mel) & set(sec))
    par = cross = 0
    for u, v in zip(t, t[1:]):
        if mel[u] == mel[v]: continue
        vl = voiceLeading.VoiceLeadingQuartet(note.Note(mel[u]), note.Note(mel[v]), note.Note(sec[u]), note.Note(sec[v]))
        par += vl.parallelFifth() or vl.parallelOctave() or vl.parallelUnison()
        cross += sec[v] > mel[v]
    if t: print(f"            second voice: {len(t)} notes, {par} parallel fifths/octaves, {cross} crossings, melody {pitch.Pitch(min(mel.values()))}-{pitch.Pitch(max(mel.values()))}")

if len(sys.argv) > 1:
    import librosa, pyloudnorm
    y, sr = librosa.load(sys.argv[1], sr=44100, mono=False)
    meter = pyloudnorm.Meter(sr)
    print(f"\nwhole: {meter.integrated_loudness(y.T):.1f} LUFS, peak {20*np.log10(np.abs(y).max()):.1f} dBFS")
    maj, mnr = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]), np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    N = "C C# D Eb E F F# G Ab A Bb B".split()
    print(f"{'section':9s} {'LUFS':>6s} {'crest':>6s} {'tempo':>6s} {'wanted':>6s}  key heard      onsets/s  centroid  stereo")
    for i, (s, beat) in enumerate(SECT):
        a, b = CUE[s], CUE[names[i + 1]] if i + 1 < len(names) else CUE["coda"]
        z = y[:, int(a / FPS * sr):int(b / FPS * sr)]; m = z.mean(0)
        ch = librosa.feature.chroma_cqt(y=librosa.effects.harmonic(m), sr=sr).mean(1)
        c = [(np.corrcoef(np.roll(t, r), ch)[0, 1], N[r] + q) for r in range(12) for t, q in ((maj, " major"), (mnr, " minor"))]
        on = librosa.onset.onset_detect(y=m, sr=sr)
        tm = float(np.atleast_1d(librosa.feature.tempo(y=m, sr=sr, start_bpm=60 * FPS / beat))[0])
        side = np.sqrt(((z[0] - z[1]) ** 2).mean() / ((z[0] + z[1]) ** 2).mean())
        print(f"{s:9s} {meter.integrated_loudness(z.T):6.1f} {20*np.log10(np.abs(z).max()/np.sqrt((z**2).mean())):6.1f} {tm:6.1f} {60*FPS/beat:6.1f}  {max(c)[1]:9s} {max(c)[0]:.2f} {len(on)/(z.shape[1]/sr):8.1f} {librosa.feature.spectral_centroid(y=m, sr=sr).mean():9.0f} {side:7.2f}")
