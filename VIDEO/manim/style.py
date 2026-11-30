"""
style.py - the look of the film: canvas, palette, type.

A clean black ground, cards drawn with sharp thin lines (no glow), one centred headline per beat with
its key phrase in colour, letter-spaced capitals for small labels. Calibri for every word and number on
screen, Consolas only for code. The frame is 16 x 9 units (manim's default is 14.2 x 8), so every
scene sits smaller, with room to the edges. Import this before anything else.

Colours of the systems are the hues of the repository's charts (bench/report.py COLORS), lifted
for a dark ground: blue is Vertica with vfts, rose is MongoDB Search, grey MongoDB $text,
orange Elasticsearch, green OpenSearch. Amber marks a factor between two systems.
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

import manimpango
from manim import *

ROOT = Path(__file__).parent
FONT_DIR = ROOT / "assets" / "fonts"

# The scenes are laid out for 16 x 9 units; the frame is 8% larger, so every scene sits a little smaller
# on screen, with more room to the edges (the same picture, scaled).
config.frame_width = 16.0 * 1.08
config.frame_height = 9.0 * 1.08
FRAME_W = config.frame_width
FRAME_H = config.frame_height

# --------------------------------------------------------------------------
# palette
# --------------------------------------------------------------------------
BG = "#000000"            # the ground: clean black
CARD_FILL = "#000000"
PANEL_FILL = "#0E1116"    # a chart panel

WHITE_SOFT = "#EEF2F8"
GRAY_TEXT = "#8D97AB"     # sublines
GRAY_DIM = "#566074"

VFTS = "#4AA8FF"          # Vertica with vfts (repo blue, lifted)
VFTS_DEEP = "#2A78D6"
MONGO = "#F0648F"         # MongoDB Search (repo rose, lifted)
MONGO_DEEP = "#C2416B"
MTEXT = "#A3A29C"         # MongoDB $text
ES = "#F08050"            # Elasticsearch
OS = "#2FC98F"            # OpenSearch
AMBER = "#FBBF24"         # a factor
TEAL = "#2DD4BF"          # the Vertica engine, in diagrams
VIOLET = "#A78BFA"
CORAL = "#F26D6D"         # a limit, a cost

# --------------------------------------------------------------------------
# fonts
# --------------------------------------------------------------------------
# Calibri and Consolas ship with Microsoft Office (on macOS inside Word); Carlito and Inconsolata are the
# open substitutes with the same metrics, used if Office is not installed (put the .ttf in assets/fonts)
_OFFICE_FONTS = Path("/Applications/Microsoft Word.app/Contents/Resources/DFonts")
for ttf in ("Calibri.ttf", "Calibrib.ttf", "Calibrii.ttf", "Calibriz.ttf", "Consola.ttf", "Consolab.ttf"):
    if (_OFFICE_FONTS / ttf).exists():
        manimpango.register_font(str(_OFFICE_FONTS / ttf))
for ttf in sorted(FONT_DIR.glob("*.ttf")):
    manimpango.register_font(str(ttf))
_AVAILABLE = set(manimpango.list_fonts())
SANS = "Calibri" if "Calibri" in _AVAILABLE else "Carlito"
MONO = "Consolas" if "Consolas" in _AVAILABLE else "Inconsolata"

# Text is laid out at TEXT_BASE and scaled down: Pango rounds glyph positions at the size it is asked
# for, which opens gaps inside words at small sizes. The layout box is widened while building, so a
# draft and the final lay out the same lines.
TEXT_BASE = 96
_LAYOUT_W, _LAYOUT_H = 60_000, 8_000


@contextmanager
def _unbounded_layout():
    pw, ph = config.pixel_width, config.pixel_height
    config.pixel_width, config.pixel_height = _LAYOUT_W, _LAYOUT_H
    try:
        yield
    finally:
        config.pixel_width, config.pixel_height = pw, ph


def styled_text(text: str, size: float, font: str, color: str, weight=NORMAL, **kw) -> Text:
    with _unbounded_layout():
        t = Text(text, font=font, font_size=TEXT_BASE, color=color, weight=weight, **kw)
    t.scale(size / TEXT_BASE)
    return t


def body(text: str, size: float = 24, color: str = WHITE_SOFT, weight=NORMAL, **kw) -> Text:
    return styled_text(text, size, SANS, color, weight, **kw)


def bold(text: str, size: float = 24, color: str = WHITE_SOFT, **kw) -> Text:
    return styled_text(text, size, SANS, color, BOLD, **kw)


def mono(text: str, size: float = 20, color: str = WHITE_SOFT, weight=NORMAL, **kw) -> Text:
    return styled_text(text, size, MONO, color, weight, **kw)


def num(text: str, size: float = 30, color: str = WHITE_SOFT, weight=BOLD, **kw) -> Text:
    """A number on screen: Calibri, bold."""
    return styled_text(text, size, SANS, color, weight, **kw)


def markup(text: str, size: float = 24, color: str = WHITE_SOFT, font: str | None = None, weight=NORMAL,
           **kw) -> MarkupText:
    with _unbounded_layout():
        m = MarkupText(text, font=font or SANS, font_size=TEXT_BASE, color=color, weight=weight, **kw)
    m.scale(size / TEXT_BASE)
    return m


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


_EM = {}


def _em(size: float, font: str) -> float:
    """The width of an M at this size, in scene units."""
    if font not in _EM:
        _EM[font] = styled_text("M", TEXT_BASE, font, WHITE, BOLD).width
    return _EM[font] * size / TEXT_BASE


def caps(text: str, size: float = 15, color: str = GRAY_TEXT, spacing: float = 0.32, weight=BOLD,
         font: str | None = None) -> Text:
    """Letter-spaced capitals, as in the top bar and the pills (spacing in em of the size): the glyphs of
    one line moved apart, each by the spacing times the glyphs before it."""
    s = text.upper()
    t = styled_text(s, size, font or SANS, color, weight, disable_ligatures=True)
    em = _em(size, font or SANS)
    subs = t.submobjects
    if len(subs) == len(s):                   # spaces kept as (empty) glyphs
        for i, g in enumerate(subs):
            g.shift(RIGHT * spacing * em * i)
    elif len(subs) == len(s.replace(" ", "")):
        k = 0
        for i, c in enumerate(s):
            if c != " ":
                subs[k].shift(RIGHT * spacing * em * i)
                k += 1
    t.move_to(ORIGIN)
    return t


def rich(parts, size: float = 40, weight=BOLD, color: str = WHITE_SOFT, font: str | None = None) -> Text:
    """One line in parts: "plain" or ("coloured", "#hex"). A plain Text (laid out wide, no wrapping) whose
    glyphs are coloured by the character ranges of the parts."""
    full, spans = "", []
    for p in parts:
        if isinstance(p, tuple):
            spans.append((len(full), len(full) + len(p[0]), p[1]))
            full += p[0]
        else:
            full += p
    t = styled_text(full, size, font or SANS, color, weight, disable_ligatures=True)
    subs = t.submobjects
    if len(subs) == len(full):
        idx = list(range(len(full)))
    else:                                     # spaces dropped from the glyphs
        idx, k = [], 0
        for c in full:
            idx.append(k if not c.isspace() else None)
            k += 0 if c.isspace() else 1
    for a, b, col in spans:
        for i in range(a, b):
            if idx[i] is not None and idx[i] < len(subs):
                subs[idx[i]].set_color(col)
    return t


# --------------------------------------------------------------------------
# easing
# --------------------------------------------------------------------------
EASE_IN = rate_functions.ease_in_cubic
EASE_OUT = rate_functions.ease_out_cubic
EASE = rate_functions.ease_in_out_cubic
