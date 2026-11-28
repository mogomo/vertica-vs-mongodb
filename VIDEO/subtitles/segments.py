"""English subtitle segments with film times, from the voice timeline (manim/timeline.py).

    python segments.py > segments_en.json

A segment is a sentence of the narration, or a part of it cut at , ; : when it is too long to read
at once. Its start and end are the film times of its first and last spoken word.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "manim"))
import timeline as T  # noqa: E402

MAX_S, MAX_C = 7.0, 88


def pieces(sentence):
    """A sentence, or its parts split at , ; : when it is too long."""
    parts = re.split(r"(?<=[,;:])\s+", sentence)
    out, cur = [], ""
    for p in parts:
        if cur and len(cur) + 1 + len(p) > MAX_C:
            out.append(cur)
            cur = p
        else:
            cur = f"{cur} {p}".strip()
    if cur:
        out.append(cur)
    return out


b = T.build()
segs = []
for tk in b["takes"]:
    sents = re.split(r"(?<=[.?!])\s+", tk["text"].strip())
    i = 0
    for s in sents:
        for p in pieces(s):
            n = len(T.words_of(p))
            if n == 0:
                continue
            st, en = tk["start"] + tk["times"][i], tk["start"] + tk["ends"][i + n - 1]
            segs.append({"take": tk["id"], "start": round(st, 3), "end": round(en, 3), "en": p})
            i += n
    assert i == len(tk["tokens"]), (tk["id"], i, len(tk["tokens"]))
long = [s for s in segs if s["end"] - s["start"] > MAX_S + 1.5]
json.dump({"takes": {tk["id"]: {"start": tk["start"], "end": tk["end"], "chapter_at": tk.get("chapter_at")}
                     for tk in b["takes"]},
           "c0": b["c0"], "end_card": b["end_card"], "end_bumper": b["end_bumper"], "disclaimer": b["disclaimer"],
           "total": b["total"], "segments": segs}, sys.stdout, ensure_ascii=False, indent=1)
print(f"{len(segs)} segments, {len(long)} longer than {MAX_S + 1.5} s", file=sys.stderr)
for s in long:
    print(f"  {s['end'] - s['start']:.1f}s {s['en']}", file=sys.stderr)
