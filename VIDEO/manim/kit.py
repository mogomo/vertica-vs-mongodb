"""
kit.py - the pieces every scene is built from: the scene label, the headline, cards drawn with sharp
lines, pills, speed rows, code cards, lines with moving dots (only where data really moves: a network,
a process boundary), small icons, counters, the QR code.

Every number on screen comes from facts.py (results/summary.md).
"""

from __future__ import annotations

import json

from style import *

REPO = "github.com/mogomo/vertica-vs-mongodb"
VFTS_REPO = "github.com/mogomo/vfts"
HEAD_Y = 2.85             # the headline
SUB_Y = 2.28              # the line under it
LABEL_X = -FRAME_W / 2 + 0.95  # the scene label, bottom left
LABEL_Y = -FRAME_H / 2 + 0.6


def faded(m: Mobject, k: float) -> Mobject:
    """A copy of m with every part's fill and stroke opacity multiplied by k (glows stay in proportion)."""
    t = m.copy()
    for sm in t.get_family():
        if isinstance(sm, VMobject) and len(sm.points):
            sm.set_fill(opacity=sm.get_fill_opacity() * k, family=False)
            sm.set_stroke(opacity=sm.get_stroke_opacity() * k, family=False)
    return t


# --------------------------------------------------------------------------
# the scene label, bottom left: 04 | FULL-TEXT SEARCH
# --------------------------------------------------------------------------
def scene_label(label: str) -> Text:
    return caps(label, size=13, color=GRAY_TEXT, spacing=0.3).move_to([LABEL_X, LABEL_Y, 0], aligned_edge=LEFT)


# --------------------------------------------------------------------------
# headline and subline
# --------------------------------------------------------------------------
def headline(parts, size: float = 40) -> MarkupText:
    if isinstance(parts, str):
        parts = [parts]
    return rich(parts, size=size).move_to([0, HEAD_Y, 0])


def subline(text, size: float = 21, color: str = GRAY_TEXT) -> Mobject:
    m = rich(text, size=size, weight=NORMAL, color=color) if isinstance(text, list) else body(text, size=size, color=color)
    return m.move_to([0, SUB_Y, 0])


def footnote(text: str, y: float = -3.62) -> Text:
    return body(text, size=14, color=GRAY_DIM).move_to([0, y, 0])


# --------------------------------------------------------------------------
# cards, pills, chips
# --------------------------------------------------------------------------
def card(w: float, h: float, color: str = VFTS, fill: str = CARD_FILL, fill_opacity: float = 1.0,
         stroke: float = 1.6, radius: float = 0.12, dashed: bool = False) -> VGroup:
    """A frame: one sharp line, filled with the ground (lines behind it stay hidden)."""
    box = RoundedRectangle(corner_radius=radius, width=w, height=h).set_fill(fill, fill_opacity)
    box.set_stroke(color, stroke, 0.95)
    g = VGroup()
    if dashed:
        box.set_stroke(opacity=0)
        g.add(DashedVMobject(RoundedRectangle(corner_radius=radius, width=w, height=h).set_stroke(color, stroke),
                             num_dashes=int((w + h) * 7), dashed_ratio=0.55))
    g.add(box)
    g.box = box
    return g


def pill(text: str, color: str = VFTS, size: float = 11, fill: float = 0.14, spacing: float = 0.22) -> VGroup:
    t = caps(text, size=size, color=color, spacing=spacing)
    h = t.height + 0.18
    box = RoundedRectangle(corner_radius=h / 2, width=t.width + 0.36, height=h)
    box.set_stroke(color, 1.3, 0.85).set_fill(color, fill)
    t.move_to(box)
    return VGroup(box, t)


def chip(text: str, color: str = VFTS, size: float = 19, font: str = "mono") -> VGroup:
    t = mono(text, size=size, color=WHITE_SOFT) if font == "mono" else body(text, size=size)
    box = RoundedRectangle(corner_radius=0.12, width=t.width + 0.42, height=t.height + 0.3)
    box.set_stroke(color, 1.6, 0.9).set_fill(color, 0.12)
    t.move_to(box)
    return VGroup(box, t)


def node(label: str, color: str, w: float = 2.3, h: float = 1.25, icon: Mobject | None = None, size: float = 17,
         sub: str | None = None, dashed: bool = False) -> VGroup:
    """A card with an icon above its label (the SDK film's capability cards)."""
    c = card(w, h, color, dashed=dashed)
    t = body(label, size=size, color=WHITE_SOFT, weight=BOLD)
    items = [m for m in (icon, t) if m is not None]
    if sub:
        items.append(caps(sub, size=9.5, color=color, spacing=0.2))
    inner = VGroup(*items).arrange(DOWN, buff=0.14)
    if inner.width > w - 0.3:
        inner.scale_to_fit_width(w - 0.3)
    inner.move_to(c)
    g = VGroup(c, inner)
    g.card, g.label = c, t
    return g


def engine_card(name: str, color: str, w: float = 3.0, h: float = 1.5, sub: str | None = None,
                size: float = 30) -> VGroup:
    """A system as a card: its name large, a caption under it."""
    c = card(w, h, color)
    t = bold(name, size=size, color=WHITE_SOFT)
    items = [t]
    if sub:
        items.append(caps(sub, size=10, color=color, spacing=0.25))
    inner = VGroup(*items).arrange(DOWN, buff=0.16).move_to(c)
    g = VGroup(c, inner)
    g.card, g.label = c, t
    return g


def code_card(lines, label: str = "", w: float | None = None, color: str = VIOLET, size: float = 18,
              label_color: str | None = None) -> VGroup:
    """Monospace lines in a dark card, a small label at the top left. A line is plain text or a list of
    parts ("text" or ("text", "#hex"))."""
    rows = VGroup()
    for ln in lines:
        if isinstance(ln, str):
            rows.add(mono(ln, size=size, color=WHITE_SOFT) if ln.strip() else mono(".", size=size).set_opacity(0))
        else:
            rows.add(rich(ln, size=size, weight=NORMAL, font=MONO))
    rows.arrange(DOWN, buff=0.16, aligned_edge=LEFT)
    cw = mono("M" * 10, size=size).width / 10          # Consolas is monospaced: indent by leading spaces
    for r, ln in zip(rows, lines):
        first = ln if isinstance(ln, str) else (ln[0] if isinstance(ln[0], str) else ln[0][0]) if ln else ""
        lead = len(first) - len(first.lstrip(" "))
        if lead:
            r.shift(RIGHT * lead * cw)
    W = max(w or 0, rows.width + 0.9)
    H = rows.height + (0.95 if label else 0.6)
    c = card(W, H, color)
    g = VGroup(c)
    if label:
        lab = caps(label, size=10, color=label_color or color, spacing=0.25)
        lab.move_to(c.box.get_corner(UL) + RIGHT * 0.3 + DOWN * 0.28, aligned_edge=LEFT)
        g.add(lab)
        rows.move_to(c.box.get_center() + DOWN * 0.15).align_to(c.box, LEFT).shift(RIGHT * 0.32)
    else:
        rows.move_to(c.box).align_to(c.box, LEFT).shift(RIGHT * 0.32)
    g.add(rows)
    g.card, g.rows = c, rows
    return g


# --------------------------------------------------------------------------
# lines with moving dots: only where data really moves (a network, a process boundary)
# --------------------------------------------------------------------------
def data_dot(color: str, r: float = 0.06) -> Dot:
    """A dot moving along a line: a request or data on its way (solid, no glow)."""
    return Dot(radius=r, color=color).set_stroke(BG, 1.2)


def flow_line(a, b, color: str = TEAL, speed: float = 0.55, dots: int = 1, width: float = 1.6,
              path: VMobject | None = None) -> VGroup:
    """A thin line from a to b with dots running along it (speed in lengths per second)."""
    ln = path if path is not None else Line(a, b)
    ln.set_stroke(color, width, 0.6)
    g = VGroup(ln)
    for k in range(dots):
        d = data_dot(color, 0.055)
        d.phase = k / dots
        d.move_to(ln.point_from_proportion(d.phase))

        def upd(m, dt, ln=ln):
            m.phase = (m.phase + speed * dt) % 1.0
            m.move_to(ln.point_from_proportion(m.phase))
        d.add_updater(upd)
        g.add(d)
    g.line = ln
    return g


def end_dots(a, b, color: str = TEAL) -> VGroup:
    return VGroup(*[data_dot(color, 0.04).move_to(p) for p in (a, b)])


# --------------------------------------------------------------------------
# speed rows ("Not just possible. Fast.")
# --------------------------------------------------------------------------
class SpeedRows(VGroup):
    """One card per system: the name and a caption at the left, a track with a dot running at a speed in
    proportion to the system's speed, the value at the right.
    rows: (name, caption, value, colour, value_text). higher: True for rates (queries per second),
    False for times (the dot of the shorter time runs faster)."""

    def __init__(self, rows, higher: bool = True, width: float = 12.4, row_h: float = 0.95, gap: float = 0.24,
                 top: float = 1.35, top_speed: float = 0.9, value_size: float = 36, name_size: float = 19,
                 track=(-1.55, 3.05)):
        super().__init__()
        vals = [r[2] for r in rows]
        best = max(vals) if higher else min(vals)
        self.cards, self.dots, self.values = [], [], []
        for i, (name, cap, v, col, vt) in enumerate(rows):
            y = top - i * (row_h + gap)
            c = card(width, row_h, col, stroke=1.3).move_to([0, y, 0])
            c.box.set_stroke(opacity=0.55)
            nm = caps(name, size=name_size, color=col, spacing=0.06)
            cp = body(cap, size=14, color=GRAY_TEXT)
            lab = VGroup(nm, cp).arrange(DOWN, buff=0.1, aligned_edge=LEFT)
            lab.move_to([-width / 2 + 0.42, y, 0], aligned_edge=LEFT)
            x0, x1 = track
            tr = Line([x0, y, 0], [x1, y, 0]).set_stroke(col, 1.4, 0.45)
            stop = DashedLine([x1 + 0.06, y + row_h * 0.33, 0], [x1 + 0.06, y - row_h * 0.33, 0],
                              dash_length=0.05).set_stroke(col, 1.4, 0.7)
            val = num(vt, size=value_size, color=col)
            val.move_to([x1 + 0.55, y, 0], aligned_edge=LEFT)
            room = width / 2 - 0.35 - (x1 + 0.55)
            if val.width > room:
                val.scale_to_fit_width(room).move_to([x1 + 0.55, y, 0], aligned_edge=LEFT)
            frac = (v / best) if higher else (best / v)
            d = data_dot(col, 0.08).move_to(tr.get_start())
            d.speed, d.pos, d.track = top_speed * frac, 0.0, tr
            row = VGroup(c, lab, tr, stop, d, val)
            row.card, row.label, row.trackl, row.dot, row.value = c, lab, tr, d, val
            self.add(row)

    @staticmethod
    def run(row) -> None:
        d = row.dot

        def upd(m, dt):
            m.pos = (m.pos + m.speed * dt) % 1.0
            m.move_to(m.track.point_from_proportion(m.pos))
        d.add_updater(upd)

    def show(self, i: int, run_time: float = 0.7) -> Animation:
        r = self[i]
        self.run(r)
        return AnimationGroup(FadeIn(r.card), FadeIn(r.label, shift=RIGHT * 0.15), Create(r.trackl), FadeIn(r[3]),
                              FadeIn(r.dot), FadeIn(r.value, shift=LEFT * 0.15), run_time=run_time, lag_ratio=0.1)

    def stop(self) -> None:
        for r in self:
            r.dot.clear_updaters()


def factor_line(parts, y: float = -2.55, size: float = 32) -> MarkupText:
    return rich(parts, size=size).move_to([0, y, 0])


# --------------------------------------------------------------------------
# bars (a chart in the film's colours)
# --------------------------------------------------------------------------
def hbar(value: float, vmax: float, width: float, color: str, h: float = 0.3, text: str = "",
         text_size: float = 17) -> VGroup:
    b = RoundedRectangle(corner_radius=min(0.05, h / 3), width=max(0.05, width * value / vmax), height=h)
    b.set_fill(color, 0.95).set_stroke(color, 0)
    g = VGroup(b)
    g.text = None
    if text:
        t = body(text, size=text_size, color=WHITE_SOFT).next_to(b, RIGHT, buff=0.12)
        g.add(t)
        g.text = t
    g.bar = b
    return g


def grow(bar: VGroup, run_time: float = 0.6) -> AnimationGroup:
    anims = [GrowFromEdge(bar.bar, LEFT)]
    if bar.text is not None:
        anims.append(FadeIn(bar.text, shift=RIGHT * 0.1))
    return AnimationGroup(*anims, run_time=run_time, lag_ratio=0.15)


# --------------------------------------------------------------------------
# icons (thin strokes, as in the SDK film)
# --------------------------------------------------------------------------
def icon_db(color: str, s: float = 0.42) -> VGroup:
    rx, ry, h = 0.5, 0.16, 0.62
    top = Ellipse(width=2 * rx, height=2 * ry).shift(UP * h / 2)
    side = VMobject().set_points_as_corners([[-rx, h / 2, 0], [-rx, -h / 2, 0]])
    side2 = side.copy().shift(RIGHT * 2 * rx)
    bot = Arc(radius=1, start_angle=PI, angle=PI).stretch(rx, 0, about_point=ORIGIN).stretch(ry, 1, about_point=ORIGIN).shift(DOWN * h / 2)
    mid = Arc(radius=1, start_angle=PI, angle=PI).stretch(rx, 0, about_point=ORIGIN).stretch(ry, 1, about_point=ORIGIN)
    return VGroup(top, side, side2, bot, mid).set_stroke(color, 2.2).set_fill(opacity=0).scale(s / 0.94)


def icon_search(color: str, s: float = 0.42) -> VGroup:
    c = Circle(radius=0.3).set_stroke(color, 2.4)
    h = Line([0.21, -0.21, 0], [0.48, -0.48, 0]).set_stroke(color, 3)
    return VGroup(c, h).scale(s / 0.78)


def icon_doc(color: str, s: float = 0.42) -> VGroup:
    w, h, c = 0.5, 0.66, 0.15
    page = Polygon([-w / 2, h / 2, 0], [w / 2 - c, h / 2, 0], [w / 2, h / 2 - c, 0], [w / 2, -h / 2, 0], [-w / 2, -h / 2, 0])
    page.set_stroke(color, 2).set_fill(color, 0.08)
    ls = VGroup(*[Line([-0.14, 0.1 - 0.14 * i, 0], [0.14, 0.1 - 0.14 * i, 0]) for i in range(3)]).set_stroke(color, 1.6, 0.8)
    return VGroup(page, ls).scale(s / 0.66)


def icon_key(color: str, s: float = 0.42) -> VGroup:
    ring = Circle(radius=0.17).set_stroke(color, 2.4).shift(LEFT * 0.26)
    shaft = Line([-0.09, 0, 0], [0.4, 0, 0]).set_stroke(color, 2.4)
    t1 = Line([0.28, 0, 0], [0.28, -0.13, 0]).set_stroke(color, 2.4)
    t2 = Line([0.4, 0, 0], [0.4, -0.16, 0]).set_stroke(color, 2.4)
    return VGroup(ring, shaft, t1, t2).scale(s / 0.4)


def icon_filter(color: str, s: float = 0.42) -> VMobject:
    p = Polygon([-0.36, 0.3, 0], [0.36, 0.3, 0], [0.08, -0.02, 0], [0.08, -0.32, 0], [-0.08, -0.24, 0], [-0.08, -0.02, 0])
    return p.set_stroke(color, 2.2).set_fill(color, 0.1).scale(s / 0.62)


def icon_write(color: str, s: float = 0.42) -> VGroup:
    body_ = Polygon([-0.3, -0.18, 0], [0.16, 0.28, 0], [0.28, 0.16, 0], [-0.18, -0.3, 0]).set_stroke(color, 2.2)
    tip = Polygon([-0.3, -0.18, 0], [-0.18, -0.3, 0], [-0.36, -0.36, 0]).set_stroke(color, 2.2).set_fill(color, 1)
    base = Line([-0.36, -0.42, 0], [0.36, -0.42, 0]).set_stroke(color, 1.8, 0.7)
    return VGroup(body_, tip, base).scale(s / 0.8)


def icon_clock(color: str, s: float = 0.42) -> VGroup:
    c = Circle(radius=0.32).set_stroke(color, 2.2)
    h = VGroup(Line(ORIGIN, UP * 0.2), Line(ORIGIN, RIGHT * 0.15)).set_stroke(color, 2.4)
    return VGroup(c, h).scale(s / 0.64)


def icon_bolt(color: str, s: float = 0.42) -> VMobject:
    p = Polygon([0.06, 0.36, 0], [-0.22, -0.04, 0], [-0.02, -0.04, 0], [-0.08, -0.36, 0], [0.22, 0.06, 0], [0.02, 0.06, 0])
    return p.set_stroke(color, 2).set_fill(color, 0.25).scale(s / 0.72)


def icon_lock(color: str, s: float = 0.42) -> VGroup:
    b = RoundedRectangle(corner_radius=0.05, width=0.5, height=0.38).set_stroke(color, 2.2).set_fill(color, 0.15).shift(DOWN * 0.1)
    sh = Arc(radius=0.16, start_angle=0, angle=PI).set_stroke(color, 2.4).next_to(b, UP, buff=0)
    return VGroup(sh, b).scale(s / 0.7)


def icon_nodes(color: str, s: float = 0.5) -> VGroup:
    pts = [[-0.35, 0.2, 0], [0, 0.32, 0], [0.34, 0.12, 0], [-0.2, -0.22, 0], [0.18, -0.3, 0]]
    ls = VGroup(*[Line(pts[a], pts[b]) for a, b in ((0, 1), (1, 2), (0, 3), (3, 4), (4, 2), (1, 4))]).set_stroke(color, 1.4, 0.7)
    ds = VGroup(*[Dot(p, radius=0.045, color=color) for p in pts])
    return VGroup(ls, ds).scale(s / 0.7)


def icon_columns(color: str, s: float = 0.46) -> VGroup:
    g = VGroup(*[RoundedRectangle(corner_radius=0.03, width=0.13, height=0.62).set_stroke(color, 1.8).set_fill(color, 0.12 + 0.1 * i)
                 for i in range(4)]).arrange(RIGHT, buff=0.06)
    return g.scale(s / 0.62)


# --------------------------------------------------------------------------
# numbers
# --------------------------------------------------------------------------
def counter(value: float, fmt, size: float = 36, color: str = WHITE_SOFT, place=None) -> VGroup:
    """A number that counts up to value; fmt(v) -> text; place(m) positions each redraw."""
    tracker = ValueTracker(0.0)

    def make():
        v = tracker.get_value()
        m = num(fmt(v), size=size, color=color)
        return place(m) if place else m

    mob = make()
    mob.last = tracker.get_value()

    def redraw(m):
        v = tracker.get_value()
        if v != m.last:
            m.last = v
            m.become(make())
    mob.add_updater(redraw)
    g = VGroup(mob)
    g.tracker, g.target = tracker, value
    return g


def count_to(g: VGroup, run_time: float = 1.0) -> Animation:
    return g.tracker.animate(run_time=run_time, rate_func=EASE_OUT).set_value(g.target)


def qr_code(size: float = 2.0, fg: str = WHITE_SOFT) -> VGroup:
    m = json.loads((ROOT / "assets" / "qr_repo.json").read_text())
    n = len(m)
    s = size / (n + 2)
    bg = RoundedRectangle(corner_radius=0.08, width=size, height=size).set_fill(fg, 1).set_stroke(width=0)
    cells = VGroup(*[Square(s).set_fill(BG, 1).set_stroke(width=0)
                     .move_to([(-n / 2 + j + 0.5) * s, (n / 2 - i - 0.5) * s, 0])
                     for i, row in enumerate(m) for j, v in enumerate(row) if v])
    return VGroup(bg, cells)


def check(size: float = 0.3, color: str = OS) -> VMobject:
    p = VMobject().set_points_as_corners([[-0.5, 0.0, 0], [-0.15, -0.38, 0], [0.55, 0.42, 0]])
    return p.set_stroke(color, 4).scale(size)
