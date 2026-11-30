"""
film.py - the whole picture on one timeline.

    manim -ql film.py Film                               # draft, 480p15
    manim -qh --fps 60 --disable_caching film.py Film    # final, 1080p60
    ONLY=03,09 manim -ql film.py Film                    # preview some takes (also: ONLY=open, ONLY=end)

The picture only: audio.py mix adds the voice and the music. Every take is a `build(film, take)`
function in scenes/, started when its recording starts (timeline.py); its animations wait for the
words they show. The scene label (bottom left) stays; everything else is cleared between takes.
"""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import timeline as TL                    # noqa: E402
from kit import *                        # noqa: E402
from logo import lockup_vector, reveal_lockup, rocket_software_mark  # noqa: E402
from narration import LABELS             # noqa: E402

# manim encodes its pieces at x264 CRF 23, which softens thin lines and small type; this film asks for CRF 14
import av as _av                                     # noqa: E402
import manim.scene.scene_file_writer as _sfw        # noqa: E402


class _Container:
    def __init__(self, c):
        self._c = c

    def __getattr__(self, n):
        return getattr(self._c, n)

    def __enter__(self):
        self._c.__enter__()
        return self

    def __exit__(self, *a):
        return self._c.__exit__(*a)

    def add_stream(self, codec=None, rate=None, options=None, **kw):
        if codec == "libx264":
            options = {**(options or {}), "crf": "14", "preset": "medium"}
        return self._c.add_stream(codec, rate=rate, options=options, **kw)


class _AV:
    def __getattr__(self, n):
        return getattr(_av, n)

    def open(self, *a, **k):
        c = _av.open(*a, **k)
        return _Container(c) if k.get("mode") == "w" or (len(a) > 1 and a[1] == "w") else c


_sfw.av = _AV()

MODULES = {"01": "t01_mongodb", "02": "t02_vertica", "03": "t03_comparison", "04": "t04_search",
           "05": "t05_fetch", "06": "t06_get", "07": "t07_facets", "08": "t08_fresh",
           "09": "t09_memory", "10": "t09_mongo", "11": "t10_added", "12": "t11_summary", "13": "t12_github"}

# parts rendered in parallel (render.sh); cut where the stage is empty after a take
PARTS = [["01"], ["02"], ["03"], ["04"], ["05"], ["06"], ["07"], ["08"], ["09"], ["10"], ["11"], ["12", "13"]]


def cut_after(t: dict, tid: str) -> float:
    """The film second, on a frame, where the stage is empty after take tid."""
    tk = next(x for x in t["takes"] if x["id"] == tid)
    e = tk["end"] + TL.HOLD_AFTER.get(tk["id"], 0.0) + 0.05 + 0.5 + 0.1
    fr = config.frame_rate
    return float(np.ceil(e * fr) / fr)


class Film(Scene):
    offset = 0.0           # preview and part renders jump the clock

    # ---- the clock ----
    def now(self) -> float:
        return self.renderer.time + self.offset

    def hold_until(self, t: float) -> None:
        d = t - self.now()
        if d > 1 / config.frame_rate:
            self.wait(d)
        elif d < -0.15:
            print(f"  !! late by {-d:.2f} s at film {t:.2f}")

    def cue(self, tk: dict, phrase: str, end: bool = False, nth: int = 1) -> float:
        return TL.cue_in(tk, phrase, end, nth) - (0.0 if end else 0.15)

    def at(self, tk: dict, phrase: str, end: bool = False, nth: int = 1, early: float = 0.0) -> None:
        self.hold_until(self.cue(tk, phrase, end, nth) - early)

    # ---- the stage ----
    def clear_stage(self, run_time: float = 0.5) -> None:
        keep = set(self.persistent)
        gone = [mo for mo in self.mobjects if mo not in keep]
        self.hl = self.sl = None
        if gone:
            self.play(*[FadeOut(mo) for mo in gone], run_time=run_time)

    def dim(self, *mobs, opacity: float = 0.25, run_time: float = 0.4):
        self.play(*[Transform(m, faded(m, opacity)) for m in mobs], run_time=run_time)

    # ---- the scene label, bottom left ----
    def bar_on(self, label: str, run_time: float = 0.5) -> None:
        if self.label is not None and self.label.label_text == label and self.label in self.mobjects:
            return
        new = scene_label(label)
        new.label_text = label
        anims = [FadeIn(new, shift=UP * 0.08)]
        if self.label is not None and self.label in self.mobjects:
            anims.append(FadeOut(self.label, shift=DOWN * 0.08))
        self.play(*anims, run_time=run_time)
        if self.label is not None and self.label in self.persistent:
            self.persistent.remove(self.label)
        self.label = new
        self.persistent.append(new)

    def bar_off(self, run_time: float = 0.5) -> None:
        if self.label is not None and self.label in self.mobjects:
            self.play(FadeOut(self.label), run_time=run_time)
        self.persistent = [m for m in self.persistent if m is not self.label]
        self.label = None

    def _bar_static(self, label: str) -> None:
        self.label = scene_label(label)
        self.label.label_text = label
        self.add(self.label)
        self.persistent.append(self.label)

    # ---- the headline ----
    def head(self, parts, sub=None, run_time: float = 0.55, size: float = 40, extra=()) -> None:
        h = headline(parts, size=size)
        s = subline(sub) if sub else None
        if h.width > FRAME_W - 2.4:
            h.scale_to_fit_width(FRAME_W - 2.4)
        anims = [FadeIn(h, shift=UP * 0.15)]
        if s is not None:
            anims.append(FadeIn(s, shift=UP * 0.1))
        for m in (self.hl, self.sl):
            if m is not None and m in self.mobjects:
                anims.append(FadeOut(m, shift=UP * 0.15))
        self.play(*anims, *extra, run_time=run_time, rate_func=EASE_OUT)
        self.hl, self.sl = h, s

    def sub(self, text, run_time: float = 0.45) -> None:
        s = subline(text)
        anims = [FadeIn(s, shift=UP * 0.08)]
        if self.sl is not None and self.sl in self.mobjects:
            anims.append(FadeOut(self.sl))
        self.play(*anims, run_time=run_time)
        self.sl = s

    # ---- the film ----
    def _take(self, tk):
        if tk["chapter"]:
            self.hold_until(tk["chapter_at"])
            self.bar_off(run_time=0.4)
            importlib.import_module("scenes.chapter").build(self, tk["id"], t_end=tk["start"] - 0.4)
        self.hold_until(tk["start"] - 0.35)
        self.bar_on(tk["label"], run_time=0.4)
        importlib.import_module(f"scenes.{MODULES[tk['id']]}").build(self, tk)

    def _setup(self):
        self.camera.background_color = BG
        self.persistent = []
        self.label = None
        self.hl = self.sl = None

    def construct(self):
        t = TL.load()
        self.timing = t
        self._setup()
        only = [x for x in os.environ.get("ONLY", "").split(",") if x]
        if only == ["open"]:
            self._opening(t)
            return
        if only == ["end"]:
            last = t["takes"][-1]
            self.offset = last["end"] - 3.0 - self.renderer.time
            self._bar_static(last["label"])
            self._ending(t)
            return
        if only:
            for tk in t["takes"]:
                if tk["id"] in only:
                    self.offset = tk.get("chapter_at", tk["start"] - 0.4) - self.renderer.time
                    if not tk["chapter"]:
                        self._bar_static(LABELS[f"{int(tk['id']) - 1:02d}"] if tk["id"] != "01" else tk["label"])
                    self._take(tk)
                    self.hold_until(tk["end"] + TL.HOLD_AFTER.get(tk["id"], 0.0) + 0.05)
                    self.clear_stage()
                    self.bar_off()
            return

        # PART=k renders one piece; the pieces are cut where the stage is empty (only the scene label)
        # on a frame boundary, so render.sh joins them without a seam.
        part = int(os.environ.get("PART", "0"))
        takes = t["takes"]
        ids = PARTS[part - 1] if part else [tk["id"] for tk in takes]
        if part > 1:
            prev = PARTS[part - 2][-1]
            self.offset = cut_after(t, prev) - self.renderer.time
            self._bar_static(LABELS[prev])
        else:
            self._opening(t)
        for tk in takes:
            if tk["id"] not in ids:
                continue
            self._take(tk)
            if tk is not takes[-1]:
                self.hold_until(tk["end"] + TL.HOLD_AFTER.get(tk["id"], 0.0) + 0.05)
                self.clear_stage()
        if part and part < len(PARTS):
            self.hold_until(cut_after(t, ids[-1]))
            return
        self._ending(t)

    def _opening(self, t):
        mark = rocket_software_mark(height=1.45).move_to(ORIGIN)
        self.play(LaggedStart(*[Create(s) for s in mark.swoosh], lag_ratio=0.13),
                  run_time=0.95, rate_func=rate_functions.ease_in_out_sine)
        self.play(LaggedStart(*[FadeIn(g, shift=RIGHT * 0.22) for g in mark.words], lag_ratio=0.03),
                  run_time=0.55, rate_func=EASE_OUT)
        self.hold_until(TL.BUMPER - 0.55)
        self.play(FadeOut(mark, shift=UP * 0.12, rate_func=EASE_IN), run_time=0.55)
        importlib.import_module("scenes.s00_open").build(self, t_end=t["c0"] - 0.05)

    def _ending(self, t):
        # "Same data. Same queries. Measured." over the lockup, the closing mark (the music ends with it),
        # then the disclaimer in silence
        self.hold_until(t["end_card"] - 0.5)
        self.clear_stage(run_time=0.45)
        self.bar_off(run_time=0.3)
        line = rich(["Same data. ", "Same queries. ", ("Measured.", VFTS)], size=50).move_to([0, 1.55, 0])
        lk = lockup_vector(height=1.9).move_to([0, -1.0, 0])
        self.play(FadeIn(line, shift=UP * 0.2), run_time=0.7, rate_func=EASE_OUT)
        reveal_lockup(self, lk, draw=1.5, text=1.0, glow=0.5)
        self.hold_until(t["end_bumper"] - 0.5)
        self.play(FadeOut(lk), FadeOut(line), run_time=0.5)

        mark = rocket_software_mark(height=1.45).move_to(ORIGIN)
        self.play(FadeIn(mark, scale=0.96, rate_func=EASE_OUT), run_time=0.8)
        self.hold_until(t["music_end"] - 0.7)
        self.play(FadeOut(mark, rate_func=EASE_IN), run_time=0.7)
        importlib.import_module("scenes.disclaimer").build(self, t["total"])
