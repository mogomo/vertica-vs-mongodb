"""Charts shared by the takes: grouped bars per collection with the factor between the two systems,
tiles for the summary."""
from kit import *
from facts import SETS, SHORT


def fx(v: float) -> str:
    return f"{v:.1f}×" if v < 10 else f"{v:.0f}×"


def factor_badge(text: str, color: str = AMBER, size: float = 20) -> VGroup:
    t = num(text, size=size, color=color)
    box = RoundedRectangle(corner_radius=0.1, width=t.width + 0.32, height=t.height + 0.22)
    box.set_stroke(color, 1.4, 0.8).set_fill(color, 0.1)
    t.move_to(box)
    return VGroup(box, t)


class Grouped(VGroup):
    """One group per collection: a bar per system (value, colour, text), the factor at the right.
    series: [(key, colour)], data: {key: {set: value}}, label(v) -> text; factor(set) -> (text, colour) or None."""

    def __init__(self, series, data, label, factor=None, sets=SETS, top: float = 1.45, width: float = 7.0,
                 bar_h: float = 0.25, gap: float = 0.07, ggap: float = 0.36, x0: float = -2.9,
                 vmax: float | None = None, name_size: float = 19):
        super().__init__()
        vmax = vmax or max(data[k][s] for k, _ in series for s in sets)
        y = top
        self.groups = {}
        for s in sets:
            bars = VGroup()
            for j, (k, col) in enumerate(series):
                b = hbar(data[k][s], vmax, width, col, h=bar_h, text=label(data[k][s]), text_size=16)
                b.move_to([x0, y - j * (bar_h + gap), 0], aligned_edge=LEFT)
                bars.add(b)
            name = body(SHORT[s], size=name_size, color=WHITE_SOFT).move_to([x0 - 0.3, bars.get_y(), 0], aligned_edge=RIGHT)
            g = VGroup(name, bars)
            if factor:
                ft = factor(s)
                if ft:
                    g.add(factor_badge(*ft).move_to([5.95, bars.get_y(), 0]))
            g.name, g.bars = name, bars
            g.badge = g[2] if len(g) > 2 else None
            self.groups[s] = g
            self.add(g)
            y -= len(series) * (bar_h + gap) - gap + ggap

    def show(self, s, run_time: float = 0.6, badge: bool = True):
        g = self.groups[s]
        anims = [FadeIn(g.name, shift=RIGHT * 0.1)] + [grow(b, run_time) for b in g.bars]
        if badge and g.badge is not None:
            anims.append(FadeIn(g.badge, scale=1.3))
        return AnimationGroup(*anims, run_time=run_time)

    def badges(self):
        return [g.badge for g in self.groups.values() if g.badge is not None]


def legend(items, size: float = 16) -> VGroup:
    g = VGroup()
    for name, col in items:
        sq = RoundedRectangle(corner_radius=0.04, width=0.24, height=0.24).set_fill(col, 1).set_stroke(width=0)
        g.add(VGroup(sq, body(name, size=size, color=GRAY_TEXT)).arrange(RIGHT, buff=0.12))
    return g.arrange(RIGHT, buff=0.5)


def tile(title: str, value: str, color: str, w: float = 3.7, h: float = 1.45, sub: str = "") -> VGroup:
    c = card(w, h, color)
    t = caps(title, size=12, color=color, spacing=0.18)
    v = num(value, size=30, color=WHITE_SOFT)
    items = [t, v] + ([body(sub, size=13, color=GRAY_TEXT)] if sub else [])
    inner = VGroup(*items).arrange(DOWN, buff=0.14).move_to(c)
    if inner.width > w - 0.3:
        inner.scale_to_fit_width(w - 0.3)
    g = VGroup(c, inner)
    g.card = c
    return g


def two_col(rows, size: float = 26, gap: float = 0.6, row_gap: float = 0.25) -> VGroup:
    """Name and value in two aligned columns: rows of (name, name colour, value, value colour)."""
    names = [bold(n, size=size, color=nc) for n, nc, _, _ in rows]
    vals = [num(v, size=size, color=vc) for _, _, v, vc in rows]
    wn, wv = max(m.width for m in names), max(m.width for m in vals)
    g = VGroup()
    for i, (n, v) in enumerate(zip(names, vals)):
        y = -i * (max(n.height, v.height) + row_gap)
        n.move_to([0, y, 0], aligned_edge=LEFT)
        v.move_to([wn + gap + wv, y, 0], aligned_edge=RIGHT)
        g.add(VGroup(n, v))
    return g
