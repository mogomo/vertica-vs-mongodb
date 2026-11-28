"""Take 08 - freshness, in the chart-and-results layout: at the left every round of the test drawn as a line
per system (milliseconds from the write to the first search that finds the document, log scale); at the
right the result of each system."""
from kit import *
from facts import FRESH, FRESH_MAX, FRESH_ROUNDS, FRESH_WRITE

PX0, PX1 = -6.4, 0.95          # the chart panel
PY0, PY1 = -3.3, 1.75
CX0, CX1 = -5.45, 0.5          # the plot: round 1 ... round 20
CY0, CY1 = -2.7, 0.95          # 1 ms ... 1000 ms
RX0, RX1 = 1.25, 6.4           # the results panel
SYSTEMS = [("vfts", "Vertica · vfts", VFTS, "searches committed rows"),
           ("mongo", "MongoDB Search", MONGO, "asynchronous, from the change stream"),
           ("text", "MongoDB $text", MTEXT, "updated within the write")]


def xr(i: float) -> float:
    return CX0 + (CX1 - CX0) * (i - 1) / 19


def ym(ms: float) -> float:
    return CY0 + (CY1 - CY0) * np.log10(max(ms, 1.0)) / 3.0


def panel(x0, x1, y0, y1) -> RoundedRectangle:
    return RoundedRectangle(corner_radius=0.14, width=x1 - x0, height=y1 - y0).set_fill(PANEL_FILL, 1) \
        .set_stroke(GRAY_DIM, 1, 0.5).move_to([(x0 + x1) / 2, (y0 + y1) / 2, 0])


def build(f, tk):
    f.head(["From write ", ("to searchable.", VFTS)], sub="Enron · a new document, 20 rounds · milliseconds, log scale")
    left = panel(PX0, PX1, PY0, PY1)
    ttl = rich([("TIME TO SEARCHABLE", GRAY_TEXT), ("  ·  ms, per round of the test", GRAY_DIM)], size=14, weight=BOLD)
    ttl.move_to([PX0 + 0.3, PY1 - 0.32, 0], aligned_edge=LEFT)
    grid = VGroup()
    for v, t in ((1, "1"), (10, "10"), (100, "100"), (1000, "1,000")):
        y = ym(v)
        grid.add(Line([CX0, y, 0], [CX1, y, 0]).set_stroke(GRAY_DIM, 1, 0.35),
                 body(t, size=13, color=GRAY_TEXT).move_to([CX0 - 0.15, y, 0], aligned_edge=RIGHT))
    for i in (1, 5, 10, 15, 20):
        grid.add(body(str(i), size=13, color=GRAY_TEXT).move_to([xr(i), CY0 - 0.28, 0]))
    right = panel(RX0, RX1, PY0, PY1)
    rttl = caps("Median of 20 rounds", size=12, color=GRAY_TEXT, spacing=0.12).move_to([RX0 + 0.3, PY1 - 0.32, 0], aligned_edge=LEFT)
    rule = Line([RX0 + 0.3, PY1 - 0.6, 0], [RX1 - 0.3, PY1 - 0.6, 0]).set_stroke(GRAY_DIM, 1, 0.6)
    f.play(FadeIn(left), FadeIn(right), FadeIn(ttl), FadeIn(rttl), Create(rule), FadeIn(grid), run_time=0.7)

    lines, entries = {}, {}
    for k, (key, name, col, how) in enumerate(SYSTEMS):
        pts = [[xr(i + 1), ym(v), 0] for i, v in enumerate(FRESH_ROUNDS[key])]
        ln = VMobject().set_points_as_corners(pts).set_stroke(col, 2.6)
        end = Dot(pts[-1], radius=0.05, color=col)
        lab = bold(name, size=14, color=col).move_to([xr(10.5), ym(FRESH[key]) + 0.27, 0])
        lines[key] = (ln, end, lab)
        y = PY1 - 1.15 - k * 1.45
        nm = bold(name, size=17, color=col).move_to([RX0 + 0.3, y + 0.28, 0], aligned_edge=LEFT)
        v = num(f"{FRESH[key]:.0f} ms", size=34, color=WHITE_SOFT).move_to([RX1 - 0.3, y + 0.12, 0], aligned_edge=RIGHT)
        cap = body(how, size=13, color=GRAY_TEXT).move_to([RX0 + 0.3, y - 0.02, 0], aligned_edge=LEFT)
        det = body(f"write {FRESH_WRITE[key]:.1f} ms · slowest round {FRESH_MAX[key]:,.0f} ms", size=12, color=GRAY_DIM)
        det.move_to([RX0 + 0.3, y - 0.3, 0], aligned_edge=LEFT)
        entries[key] = VGroup(nm, v, cap, det)

    def draw(key, rt=1.3):
        ln, end, lab = lines[key]
        f.play(Create(ln), run_time=rt, rate_func=linear)
        f.play(FadeIn(end, scale=0.5), FadeIn(lab, shift=RIGHT * 0.1), run_time=0.3)

    def result(key):
        f.play(FadeIn(entries[key], shift=LEFT * 0.12), run_time=0.45)

    f.at(tk, "searches committed rows directly")
    draw("vfts")
    f.at(tk, "twenty-five milliseconds")
    result("vfts")
    f.at(tk, "MongoDB Search indexes asynchronously")
    draw("mongo")
    f.at(tk, "about eight hundred milliseconds")
    result("mongo")
    f.at(tk, "MongoDB's built-in text index is updated within the write")
    draw("text", rt=1.0)
    f.at(tk, "three milliseconds")
    result("text")
    f.at(tk, "with the query limits noted earlier")
    lim = body("$text: only a third to two thirds of the test queries can be written in it", size=14, color=GRAY_TEXT)
    lim.move_to([(PX0 + RX1) / 2, PY0 - 0.35, 0])
    f.play(FadeIn(lim, shift=UP * 0.1), Indicate(entries["text"][1], color=MTEXT, scale_factor=1.1), run_time=0.5)
