#!/usr/bin/env python3
"""subtitles.py - English subtitles for the video: the story, what is typed on the screen, and the music.

    python3 tools/subtitles.py [OUT without extension]

Story and BASIC lines come from the build itself (SAID in tools/build.py), so words and times are the
show's own. The music is described here, next to the cues of tools/music.py. Two files, same words:
  .vtt  puts the subtitles at the top, clear of the story text in the picture (at the bottom while a
        BASIC screen is up, whose own text is at the top). For YouTube.
  .srt  has no positions; for everything that does not read the other one
"""
import os, re, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, "tools"))
FPS, WIDE, GAP = 985248 / 19656, 42, 4                     # pictures a second, letters in a line, frames between two subtitles


def music(C):
    """(first frame, last frame or None = until the next text, words)"""
    at = lambda name, beat=0, length=0, off=0: C[name] + off + round(beat * length)
    return [
        (20, 320, "[Wind. A music box plays “Silent Night”]"),
        (at("house"), None, "[A flute takes up the melody]"),
        (1524, 1722, "[Soft bells shimmer underneath]"),
        (2196, None, "[A choir hums softly]"),
        (at("room"), None, "[Crackling fire, sleigh bells]"),
        (at("room", 16, 24), None, "[“Deck the Halls” on flute and glockenspiel, over plucked strings]"),
        (3504, 3740, "[The tune repeats, fuller, in two-part harmony]"),
        (4036, 4250, "[Harp and flute dance on]"),
        (4334, 4506, "[Glowing chords and a wordless choir]"),
        (at("tv", off=24), None, "[A television clicks on]"),
        (4760, 4915, "[“Jingle Bells” on one SID chip]"),
        (5061, at("tunnel") - 2, "[The music rises to a drum roll]"),
        (at("tunnel"), None, "[The full band bursts in: “Jingle Bells” with drums and bass]"),
        (6116, None, "[Choir and glockenspiel join in]"),
        (6536, None, "[The verse of “Jingle Bells” follows]"),
        (7262, 7530, "[“Auld Lang Syne” on piano and flute]"),
        (at("years", 32, 30, 30), at("years", 32, 30, 30) + 270, "[The melody climbs higher as the accompaniment thins out]"),
        (at("years", 56, 30, 30), 9092, "[A music box finishes the tune]"),
        (at("attic"), None, "[Cold wind. A lonely music box]"),
        (9596, None, "[“Silent Night”, slow and in a minor key]"),
        (C["star"], None, "[A shimmer as a star falls]"),
        (at("flight"), None, "[“Carol of the Bells” begins]"),
        (at("flight", 24, 18), None, "[A deep melody descends beneath the bells]"),
        (11516, None, "[Drums and sleigh bells pick up the pace]"),
        (12036, 12320, "[The tune climbs higher, driven on by strings and drums]"),
        (12776, None, "[Full band and choir at their loudest]"),
        (at("flight", 156, 18), at("door") - 2, "[The bell melody one last time, fading away]"),
        (at("door"), None, "[“Silent Night” on piano and flute]"),
        (14300, None, "[A warm choir joins in]"),
        (14950, None, "[A music box joins the choir]"),
        (15608, None, "[One SID chip pulses softly]"),
        (16310, at("joy") - 2, "[The band returns and builds to a drum roll]"),
        (at("joy"), None, "[“Joy to the World”: full band, choir and bells]"),
        (16694, 17001, "[Fireworks whistle and burst]"),
        (at("wish"), 18606, "[“We Wish You a Merry Christmas”]"),
        (19904, 20211, "[The last verse, one tone higher]"),
        (20536, 20676, "[The final chord fades away]"),
        (at("wish", off=2200), at("wish", off=2200) + 230, "[A music box plays the first notes of “Silent Night”]"),
    ]


def signs(C):
    """Other words in the picture that belong to the story."""
    return [(400, 536, "FORTY WINTERS"), (16152, 16304, "MERRY CHRISTMAS 2026 MERRY CHRISTMAS 2026 …"), (C["wish"] + 2436, C["end"] - 20, "READY.")]


def screens(said):
    """BASIC lines: each stays until the next one; what would be too short to read joins the next."""
    q = sorted(x for x in said if x[2] != "story"); out, wait = [], None
    for i, (a, b, _, t) in enumerate(q):
        nxt = q[i + 1][0] if i + 1 < len(q) else 1 << 30
        end = nxt if nxt - b < 75 else b + 60
        if wait: a, t, wait = wait[0], wait[1] + "\n" + t, None
        if end - a < 50 and end == nxt: wait = (a, t)
        else: out.append((a, end, t))
    return out


def fold(t):
    """One line if it fits, else two: about the same length, rather after a comma, never inside a title."""
    if len(t) <= WIDE or "\n" in t: return t
    w = (re.sub("“[^”]*”", lambda m: m[0].replace(" ", "\0"), t) if t[0] == "[" else t).split(" ")
    cost = lambda i: max(len(" ".join(w[:i])), len(" ".join(w[i:]))) + (0 if w[i - 1][-1] in ",:.;" else 12 if w[i - 1] in ("a", "the", "of", "to", "and") else 6)
    i = min(range(1, len(w)), key=cost)
    return (" ".join(w[:i]) + "\n" + " ".join(w[i:])).replace("\0", " ")


def cues(said, C):
    """[(first, last, text)] in order, none over another: where the music is told during a text, it is a line below it."""
    text = sorted([(a, b, t) for a, b, k, t in said if k == "story"] + screens(said) + signs(C)); notes = []
    for x, y in zip(text, text[1:]): assert x[1] <= y[0], ("texts overlap", x, y)
    for a, b, t in music(C):
        b = min([x[0] for x in text if x[0] > a] + [C["end"]]) if b is None else b
        near = lambda f: min((e for x in text for e in x[:2]), key=lambda e: abs(e - f))      # no scraps of a few frames:
        a, b = [near(f) if abs(near(f) - f) < 40 and any(x[0] < f < x[1] for x in text) else f for f in (a, b)]     # inside a text, but close to its edge
        notes.append((a, b, t))
    for x, y in zip(notes, notes[1:]): assert x[1] <= y[0], ("music overlaps", x, y)
    edges = sorted({e for a, b, _ in text + notes for e in (a, b)}); out = []
    for a, b in zip(edges, edges[1:]):
        now = [fold(t) for q in (text, notes) for x, y, t in q if x <= a and y >= b]
        if now: out.append((a, b, "\n".join(now)))
    assert all(b - a >= 50 for a, b, _ in out), [q for q in out if q[1] - q[0] < 50]
    return [(a, b - GAP if i + 1 < len(out) and out[i + 1][0] - b < GAP else b, t) for i, (a, b, t) in enumerate(out)]


def clock(f, dot):
    ms = round(f / FPS * 1000); return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}{dot}{ms % 1000:03}"


def write(out, said, C):
    q = cues(said, C); basic = [(C["tv"] + 296, C["tunnel"]), (C["type"] + 296, C["joy"]), (C["wish"] + 2200, C["end"])]
    with open(out + ".srt", "w", encoding="utf-8", newline="\n") as f:
        for i, (a, b, t) in enumerate(q, 1): f.write(f"{i}\n{clock(a, ',')} --> {clock(b, ',')}\n{t}\n\n")
    with open(out + ".vtt", "w", encoding="utf-8", newline="\n") as f:
        f.write("WEBVTT\n\n")
        for a, b, t in q:
            low = any(a < y and b > x for x, y in basic)
            f.write(f"{clock(a, '.')} --> {clock(b, '.')}{'' if low else ' line:5%'}\n{t.replace('&', '&amp;').replace('<', '&lt;')}\n\n")
    return q


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, "release", "forty-winters-real-hardware.en")
    sys.argv[1:] = []
    import build                                           # makes the whole show once more; its files come out the same
    q = write(out, build.SAID, build.C)
    print(f"{len(q)} subtitles in {out}.vtt and .srt")
    for a, b, t in q:                                      # reading speed: about 20 letters a second is the limit
        cps, s = len(t.replace("\n", " ")) / ((b - a) / FPS), (b - a) / FPS
        if cps > 20 or s < 1 or t.count("\n") > 1 or max(map(len, t.split("\n"))) > WIDE + 2: print(f"  look at {clock(a, '.')}: {s:.2f} s, {cps:.0f} letters a second: {t!r}")
