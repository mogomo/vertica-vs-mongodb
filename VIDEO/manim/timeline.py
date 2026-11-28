"""
timeline.py - the one clock of the film.

    0              opening Rocket Software mark (the music starts with the track's 0:00)
    BUMPER         cold open, music only: the two systems and the five workloads, then the title
    then           chapter card (music only), take, take, ... chapter card, take ...
    end card       "Same data. Same queries. Measured." over the Rocket Software / Vertica lockup
    end_bumper     the closing Rocket Software mark; the music ends as it fades out
    disclaimer     the disclaimer card, in silence, the last frame of the film

The voice is the master clock: every picture event is addressed by what is said (take + phrase),
never by a typed second. The music (audio.py music) is the track from 0:00 to its own ending, with
sections played again through seams where it sounds alike on both sides; its length is the film up to
the closing mark, and the cold open absorbs the fit.

    python timeline.py     # print the clock
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from difflib import SequenceMatcher
from pathlib import Path

from narration import CHAPTERS, LABELS, TAKES


def _local_env() -> None:
    """KEY=VALUE lines of local.env (this machine's paths, not in the repository) into the environment."""
    f = Path(__file__).resolve().parent / "local.env"
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


_local_env()

ROOT = Path(__file__).resolve().parent
PROD = ROOT.parent                                   # VIDEO/
OUT = ROOT / "output"
AUDIO = OUT / "audio"
VOICE = PROD / "AUDIO"                               # voice_01.mp3 ... voice_12.mp3
WORDS = PROD / "work" / "voice_words.json"           # words.py
MUSIC_INFO = AUDIO / "music.json"
MUSIC_SRC = Path(os.environ.get("MUSIC_SRC", PROD / "music" / "music.wav"))   # the music track (local.env; not in the repository)

BUMPER = 3.0             # opening Rocket Software mark
OPEN_NOM = 12.0          # cold open, nominal (the music fit moves it)
OPEN_MIN, OPEN_MAX = 9.5, 17.0
CHAPTER = 3.4            # a music-only chapter card
GAP = 1.2                # between two takes
HOLD_AFTER = {"01": 0.6, "02": 0.8, "03": 0.6, "04": 0.8, "05": 0.6, "06": 0.8, "07": 0.8, "08": 0.8,
              "09": 0.8, "10": 0.8, "11": 1.2}
TAIL = 0.9               # after the last word, before the end card
END_CARD = 5.6           # "Same data. Same queries. Measured." with the lockup drawn under it
END_BUMPER = 3.2         # the closing Rocket Software mark (the music ends with it)
DISCLAIMER_LEN = 7.0     # silent
FPS_GRID = 60


def _dur(p: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout)


def words_of(s: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", s.lower().replace("’", "'"))


def _word_times(script_text: str, heard: list) -> tuple[list[float], list[float]]:
    """Start and end of every script word (seconds into the take): matched to the words the
    transcription heard; words heard differently (numbers as digits, V-F-T-S said as Vertica Full Text
    Search) are interpolated between their neighbours."""
    sw = words_of(script_text)
    hw, hs, he = [], [], []
    for w in heard:
        for tok in words_of(w["w"]):
            hw.append(tok); hs.append(w["s"]); he.append(w["e"])
    st: list = [None] * len(sw)
    en: list = [None] * len(sw)
    for i0, j0, n in SequenceMatcher(None, sw, hw, autojunk=False).get_matching_blocks():
        for k in range(n):
            st[i0 + k], en[i0 + k] = hs[j0 + k], he[j0 + k]
    for arr in (st, en):
        known = [(i, t) for i, t in enumerate(arr) if t is not None]
        for i in range(len(arr)):
            if arr[i] is None:
                before = [(j, t) for j, t in known if j < i]
                after = [(j, t) for j, t in known if j > i]
                if before and after:
                    (j0, t0), (j1, t1) = before[-1], after[0]
                    arr[i] = t0 + (t1 - t0) * (i - j0) / (j1 - j0)
                else:
                    arr[i] = before[-1][1] if before else after[0][1] if after else 0.0
    return st, en


def build() -> dict:
    heard = json.loads(WORDS.read_text())
    chap_of = dict(CHAPTERS)
    takes = []
    for tid, title, text in TAKES:
        wav = AUDIO / f"v{tid}.wav"
        src = wav if wav.exists() else VOICE / f"voice_{tid}.mp3"
        tk = {"id": tid, "scene": int(tid), "title": title, "label": LABELS[tid], "text": text,
              "len": _dur(src), "tokens": words_of(text), "chapter": chap_of.get(tid)}
        tk["times"], tk["ends"] = _word_times(text, heard[tid]["words"])
        takes.append(tk)

    def layout(t0: float) -> None:
        t = t0                                       # t0: the first chapter card starts here
        for i, tk in enumerate(takes):
            if tk["chapter"]:
                if i:
                    t += 0.5                         # a breath before the card
                tk["chapter_at"] = round(t * FPS_GRID) / FPS_GRID
                t += CHAPTER
            tk["start"] = round(t * FPS_GRID) / FPS_GRID
            tk["end"] = tk["start"] + tk["len"]
            t = tk["end"] + GAP + HOLD_AFTER.get(tk["id"], 0.0)

    layout(0.0)
    to_mark_end = takes[-1]["end"] + TAIL + END_CARD + END_BUMPER       # seconds after the first card
    music = json.loads(MUSIC_INFO.read_text()) if MUSIC_INFO.exists() else None
    c0 = music["length"] - to_mark_end if music else BUMPER + OPEN_NOM
    if not OPEN_MIN - 0.01 <= c0 - BUMPER <= OPEN_MAX + 0.01:
        print(f"  !! cold open {c0 - BUMPER:.2f} s is outside {OPEN_MIN}-{OPEN_MAX} s: run audio.py music again")
    layout(c0)
    end_card = takes[-1]["end"] + TAIL
    end_bumper = end_card + END_CARD
    return {"open": c0 - BUMPER, "c0": c0, "v0": takes[0]["start"], "takes": takes,
            "fixed": to_mark_end, "end_card": end_card, "end_bumper": end_bumper,
            "music_end": end_bumper + END_BUMPER, "disclaimer": end_bumper + END_BUMPER,
            "total": end_bumper + END_BUMPER + DISCLAIMER_LEN}


def cue_in(tk: dict, phrase: str, end: bool = False, nth: int = 1) -> float:
    """Film second at which `phrase` is spoken in take tk (start of its first word;
    end=True: end of its last word; nth: the nth occurrence)."""
    target = words_of(phrase)
    toks = tk["tokens"]
    seen = 0
    for i in range(len(toks) - len(target) + 1):
        if toks[i:i + len(target)] == target:
            seen += 1
            if seen < nth:
                continue
            if end:
                return tk["start"] + tk["ends"][i + len(target) - 1]
            return tk["start"] + tk["times"][i]
    raise ValueError(f"'{phrase}' is not in take {tk['id']}")


_CACHE: dict | None = None


def load() -> dict:
    global _CACHE
    if _CACHE is None:
        _CACHE = build()
    return _CACHE


def fmt(t: float) -> str:
    return f"{int(t // 60)}:{t % 60:05.2f}"


if __name__ == "__main__":
    t = load()
    print(f"bumper      0:00.00 - {fmt(BUMPER)}")
    print(f"cold open   {fmt(BUMPER)} - {fmt(t['c0'])}  ({t['open']:.2f} s)")
    for tk in t["takes"]:
        if tk["chapter"]:
            print(f"  chapter   {fmt(tk['chapter_at'])}  {tk['chapter']}")
        print(f"take {tk['id']:4s} {fmt(tk['start'])} - {fmt(tk['end'])}  ({tk['len']:6.2f} s)  {tk['title']}")
    m = json.loads(MUSIC_INFO.read_text()) if MUSIC_INFO.exists() else {}
    print(f"end card {fmt(t['end_card'])}  closing mark {fmt(t['end_bumper'])}  music ends {fmt(t['music_end'])}  "
          f"film {fmt(t['total'])}  (music {m.get('length', 0):.2f} s, {m.get('passes', 0)} passes)")
