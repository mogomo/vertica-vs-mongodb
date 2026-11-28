"""Hebrew SRT for YouTube from segments_en.json (film times of the voice) and he_text.py.

    python segments.py > segments_en.json          # after any change to the takes or the timeline
    python build_srt.py ../manim/output/Vertica_vs_MongoDB_Measured.he.srt

A cue starts with its first spoken word and stays until shortly after its last one. Cues too short to
read are joined with their neighbour of the same take. A line never mixes the two scripts: code and
acronyms in Latin letters get their own line. Every line is wrapped in direction marks, so players show
Hebrew right to left and the Latin lines left to right.
"""
import json
import re
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from he_text import CHAPTERS, DISCLAIMER, END_CARD, HE, TITLE  # noqa: E402

RLM, LRM = "‏", "‎"
LINE = 42                 # characters per line (YouTube shows about 42 comfortably)
MIN_S, LEAD, TAIL, GAP = 1.2, 0.10, 0.35, 0.08
HEB = re.compile("[֐-׿]")
LAT = re.compile("[A-Za-z]")

d = json.load(open(HERE / "segments_en.json", encoding="utf-8"))
segs = d["segments"]
assert len(HE) == len(segs), (len(HE), len(segs))
for s, h in zip(segs, HE):
    s["he"] = h

# join cues that are too short to read with a neighbour of the same take
merged = []
for s in segs:
    short = s["end"] - s["start"] < 1.3 or len(s["he"]) < 14
    if merged and merged[-1]["take"] == s["take"] and (short or merged[-1].get("_short")) \
            and s["end"] - merged[-1]["start"] <= 8.0 and len(merged[-1]["he"]) + len(s["he"]) <= 2 * LINE + 8:
        m = merged[-1]
        m["end"], m["he"], m["en"] = s["end"], m["he"] + " " + s["he"], m["en"] + " " + s["en"]
        m["_short"] = False
    else:
        merged.append(dict(s, _short=short))

t = d["takes"]
cues = [(d["c0"] - 6.0, d["c0"] - 0.6, TITLE)]                      # the landing page of the cold open
for tid, name in CHAPTERS.items():
    cues.append((t[tid]["chapter_at"] + 0.4, t[tid]["start"] - 0.45, name))
for s in merged:
    cues.append((s["start"] - LEAD, s["end"] + TAIL, s["he"]))
cues.append((d["end_card"] + 0.6, d["end_bumper"] - 0.5, END_CARD))
# the disclaimer in two cues (its parts), each wrapped to the line length
t0, t1 = d["disclaimer"] + 0.4, d["total"] - 0.5
w = [len(x) for x in DISCLAIMER]
mid = t0 + (t1 - t0) * w[0] / sum(w)
cues.append((t0, mid, "\n".join(textwrap.wrap(DISCLAIMER[0], LINE + 4))))
cues.append((mid + GAP, t1, "\n".join(textwrap.wrap(DISCLAIMER[1], LINE + 4))))
cues.sort(key=lambda c: c[0])

# no overlaps, a minimum length
out = []
for i, (a, b, txt) in enumerate(cues):
    nxt = cues[i + 1][0] if i + 1 < len(cues) else d["total"]
    b = min(max(b, a + MIN_S), nxt - GAP)
    assert b - a >= 0.8, (a, b, txt)
    out.append((a, b, txt))


def runs(para):
    """Split a line into runs of one script: Latin-only words (code, acronyms) become their own line;
    numbers and punctuation stay with their neighbours."""
    res = []
    for w in para.split(" "):
        kind = "en" if LAT.search(w) and not HEB.search(w) else "he"
        if res and res[-1][0] == kind:
            res[-1][1].append(w)
        else:
            res.append((kind, [w]))
    return [(k, " ".join(ws)) for k, ws in res]


def wrap_he(para):
    if len(para) <= LINE + 4:
        return [para]
    mid = len(para) // 2                         # two balanced lines, cut at the space nearest the middle
    spaces = [i for i, ch in enumerate(para) if ch == " "]
    cut = min(spaces, key=lambda i: abs(i - mid))
    a_, b_ = para[:cut], para[cut + 1:]
    return [a_, b_] if max(len(a_), len(b_)) <= LINE + 10 else textwrap.wrap(para, LINE)


def wrap(txt):
    lines = []
    for para in txt.split("\n"):
        for kind, part in runs(para):
            lines += [LRM + part + LRM] if kind == "en" else [RLM + ln + RLM for ln in wrap_he(part)]
    return "\n".join(lines)


def ts(x):
    ms = int(round(x * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


srt = "\n".join(f"{i}\n{ts(a)} --> {ts(b)}\n{wrap(txt)}\n" for i, (a, b, txt) in enumerate(out, 1))
Path(sys.argv[1]).write_text(srt, encoding="utf-8")
lines = [ln for c in out for ln in wrap(c[2]).split("\n")]
print(f"{len(out)} cues, longest line {max(len(ln) - 2 for ln in lines)} chars, "
      f"max lines {max(wrap(c[2]).count(chr(10)) + 1 for c in out)}, last cue ends {ts(out[-1][1])}")
