"""Take 10 - writes, build and size: a dashboard replayed from the recorded writes run (data/writes.json, made by
writes_data.py from private/story/scene_data/scene_writes): 100,000 new emails, one per request, 32 clients; the
benchmark's write results (vfts 0.8.0, results/summary.md); the stored index (vfts smaller) and the per-node copy;
the index build (vfts searchable sooner on 3 of 5; MongoDB with the merge)."""
import json
from pathlib import Path

from kit import *
from facts import BUILD, BUILD_SEARCHABLE, SETS, SIZE, WRITES080, WRITES_SCENE
from scenes.common import Grouped, legend

WD = json.loads((Path(__file__).resolve().parents[1] / "data" / "writes.json").read_text())
CX0, CX1, CY0, CY1 = -5.75, 1.75, -2.65, 1.05
RX0, RX1 = 2.75, 6.55


def _panel(x0, x1, y0, y1):
    return RoundedRectangle(corner_radius=0.12, width=x1 - x0, height=y1 - y0).set_fill(PANEL_FILL, 1) \
        .set_stroke(GRAY_DIM, 1, 0.5).move_to([(x0 + x1) / 2, (y0 + y1) / 2, 0])


def _grow_series(g, k, run_time=0.5):
    """Grow bar k of every collection (the series k of a Grouped chart)."""
    return LaggedStart(*[grow(g.groups[s].bars[k], run_time) for s in SETS], lag_ratio=0.12)


def _show_two(g, run_time=1.5):
    """The names and the first two bars of every collection."""
    return LaggedStart(*[AnimationGroup(FadeIn(g.groups[s].name, shift=RIGHT * 0.1), grow(g.groups[s].bars[0], 0.5),
                                        grow(g.groups[s].bars[1], 0.5)) for s in SETS], lag_ratio=0.15, run_time=run_time)


def build(f, tk):
    # ---- the recorded run: 100,000 new emails, one per request, 32 clients ----
    f.head(["100,000 new emails, ", ("one per request.", VFTS)], sub="Enron · 32 clients · each system alone · replayed from the recorded run")
    step = WD["mongo"]["step"]
    T = max(len(WD["mongo"]["acked"]), len(WD["vfts"]["in_table"])) * step
    N = WRITES_SCENE["docs"]
    xs = lambda t: CX0 + (CX1 - CX0) * t / T
    ys = lambda n: CY0 + (CY1 - CY0) * n / N
    g = VGroup(_panel(-6.6, 2.45, -3.55, 1.75),
               rich([("DOCUMENTS", GRAY_TEXT), ("  ·  over the test clock, seconds", GRAY_DIM)], size=13, weight=BOLD).move_to([-6.35, 1.45, 0], aligned_edge=LEFT))
    for n, t in ((0, "0"), (25000, "25,000"), (50000, "50,000"), (75000, "75,000"), (100000, "100,000")):
        g.add(Line([CX0, ys(n), 0], [CX1, ys(n), 0]).set_stroke(GRAY_DIM, 1, 0.3), body(t, size=12, color=GRAY_TEXT).move_to([CX0 - 0.12, ys(n), 0], aligned_edge=RIGHT))
    for sec in range(0, int(T) + 1, 2):
        g.add(body(f"{sec} s", size=12, color=GRAY_TEXT).move_to([xs(sec), CY0 - 0.25, 0]))
    lg = legend([("MongoDB, acknowledged", MONGO), ("vfts, acknowledged (journal)", VFTS), ("vfts, in the table", TEAL)], size=13).move_to([-2.1, -3.3, 0])
    g.add(lg)
    for y0, y1, t in ((0.45, 1.75, "Test clock · s"), (-0.95, 0.3, "Acknowledged"), (-2.3, -1.1, "In the table (searchable)"), (-3.55, -2.45, "All done after")):
        g.add(_panel(RX0, RX1, y0, y1), caps(t, size=11, color=GRAY_TEXT, spacing=0.12).move_to([RX0 + 0.25, y1 - 0.25, 0], aligned_edge=LEFT))
    f.play(FadeIn(g), run_time=0.6)
    clock = ValueTracker(0.0)
    k = lambda: int(clock.get_value() / step)

    def series(sysname, field, col):
        d = WD[sysname][field]

        def mk():
            n = min(k(), len(d))
            if n < 2:
                return VMobject()
            return VMobject().set_points_as_corners([[xs((i + 1) * step), ys(d[i]), 0] for i in range(n)]).set_stroke(col, 2.6)
        return always_redraw(mk)

    def val(sysname, field):
        d = WD[sysname][field]
        return d[min(k(), len(d)) - 1] if d and k() > 0 else 0

    def counters():
        t = clock.get_value()
        grp = VGroup(num(f"{t:4.1f}", size=40, color=WHITE_SOFT).move_to([RX0 + 0.25, 0.85, 0], aligned_edge=LEFT))
        for j, (name, sysname, col) in enumerate((("MongoDB", "mongo", MONGO), ("vfts", "vfts", VFTS))):
            x = RX0 + 0.25 + j * 1.9
            grp.add(body(name, size=12, color=col).move_to([x, -0.35, 0], aligned_edge=LEFT),
                    num(f"{val(sysname, 'acked'):,}", size=22, color=col).move_to([x, -0.65, 0], aligned_edge=LEFT))
        grp.add(body("vfts", size=12, color=TEAL).move_to([RX0 + 0.25, -1.55, 0], aligned_edge=LEFT),
                num(f"{val('vfts', 'in_table'):,}", size=22, color=TEAL).move_to([RX0 + 0.25, -1.85, 0], aligned_edge=LEFT))
        done = VGroup()
        if t >= WRITES_SCENE["vfts_table_s"]:
            done.add(body(f"vfts: {WRITES_SCENE['vfts_ack_s']} s, in the table {WRITES_SCENE['vfts_table_s']} s", size=13, color=VFTS))
        if t >= WRITES_SCENE["mongo_s"]:
            done.add(body(f"MongoDB: {WRITES_SCENE['mongo_s']} s", size=13, color=MONGO))
        if len(done):
            done.arrange(DOWN, buff=0.08, aligned_edge=LEFT).move_to([RX0 + 0.25, -3.05, 0], aligned_edge=LEFT)
        grp.add(done)
        return grp

    live = VGroup(series("mongo", "acked", MONGO), series("vfts", "acked", VFTS), series("vfts", "in_table", TEAL), always_redraw(counters))
    f.add(live)
    f.at(tk, "Here, thirty-two clients sent")
    f.play(clock.animate.set_value(T), run_time=max(4.0, f.cue(tk, "all of them were searchable after five", end=True) - f.now()), rate_func=linear)

    # ---- the benchmark: one document per request, and batches ----
    f.at(tk, "Across the benchmark", early=0.3)
    f.play(FadeOut(VGroup(g, live)), run_time=0.4)
    f.remove(live)
    (ve, me), (vm, mm) = WRITES080[("enron", "s1")], WRITES080[("msmarco", "s1")]
    f.head(["One document per request: ", ("vfts with its journal.", VFTS)], sub="32 clients · documents per second into the table · vfts 0.8.0")
    rows = SpeedRows([("vfts · Enron", "--journal, into the table", ve, VFTS, f"{ve:,}"), ("MongoDB · Enron", "insert", me, MONGO, f"{me:,}"),
                      ("vfts · MS MARCO", "--journal, into the table", vm, VFTS, f"{vm:,}"), ("MongoDB · MS MARCO", "insert", mm, MONGO, f"{mm:,}")],
                     top=1.5, row_h=0.72, gap=0.16, value_size=28)
    f.play(LaggedStart(*[rows.show(i, run_time=0.5) for i in range(4)], lag_ratio=0.2), run_time=1.4)
    f.at(tk, "two point six to three point seven times")
    fl = factor_line([(f"{ve / me:.1f}× and {vm / mm:.1f}×", AMBER), " the documents per second"], y=-2.25, size=28)
    f.play(FadeIn(fl, shift=UP * 0.1), run_time=0.45)
    f.at(tk, "about half a millisecond")
    ms = body("one write, one client: vfts 0.57 and 0.54 ms · MongoDB 1.52 and 1.12 ms", size=17, color=GRAY_TEXT).move_to([0, -2.9, 0])
    f.play(FadeIn(ms, shift=UP * 0.08), run_time=0.4)

    f.at(tk, "In batches of a hundred or a thousand", early=0.3)
    rows.stop()
    f.play(FadeOut(VGroup(rows, fl, ms)), run_time=0.4)
    f.head(["In batches: ", ("vfts writes more.", VFTS)], sub="32 clients · documents per second · 100 and 1,000 per request")
    bk = [("enron", "b100", "Enron, 100"), ("enron", "b1000", "Enron, 1,000"), ("msmarco", "b100", "MS MARCO, 100"), ("msmarco", "b1000", "MS MARCO, 1,000")]
    vmax = max(max(WRITES080[(d, b)]) for d, b, _ in bk)
    bars = VGroup()
    for i, (d, b, name) in enumerate(bk):
        v, m = WRITES080[(d, b)]
        y = 1.2 - i * 1.05
        nm = body(name, size=17, color=WHITE_SOFT).move_to([-3.2, y, 0], aligned_edge=RIGHT)
        bv = hbar(v, vmax, 6.6, VFTS, h=0.3, text=f"{v:,}", text_size=15).move_to([-3.0, y + 0.19, 0], aligned_edge=LEFT)
        bm = hbar(m, vmax, 6.6, MONGO, h=0.3, text=f"{m:,}", text_size=15).move_to([-3.0, y - 0.19, 0], aligned_edge=LEFT)
        fx = v / m
        badge = num(f"{fx:.1f}×" if fx >= 1.05 else "level", size=18, color=AMBER).move_to([5.6, y, 0])
        bars.add(VGroup(nm, bv, bm, badge))
    blg = legend([("vfts (_bulk or --journal, the better)", VFTS), ("MongoDB insert", MONGO)], size=14).move_to([0, -3.2, 0])
    f.play(FadeIn(blg), LaggedStart(*[AnimationGroup(FadeIn(r[0]), grow(r[1]), grow(r[2])) for r in bars[:2]], lag_ratio=0.3), run_time=1.0)
    f.play(*[FadeIn(r[3], scale=1.3) for r in bars[:2]], run_time=0.4)
    f.at(tk, "On the short web passages")
    f.play(LaggedStart(*[AnimationGroup(FadeIn(r[0]), grow(r[1]), grow(r[2])) for r in bars[2:]], lag_ratio=0.3), run_time=1.0)
    f.at(tk, "level with a hundred per request")
    f.play(FadeIn(bars[2][3], scale=1.3), run_time=0.35)
    f.at(tk, "two and a half times faster with a thousand")
    f.play(FadeIn(bars[3][3], scale=1.3), run_time=0.35)

    # ---- the stored index: vfts smaller; the per-node copy ----
    f.at(tk, "The index V-F-T-S stores in the database", early=0.3)
    f.clear_stage(run_time=0.4)
    f.head(["Stored index: ", ("vfts is smaller.", VFTS)], sub="MB on disk · shorter is smaller")

    def sfac(s):
        return (f"{100 * SIZE['tables'][s] / SIZE['mongo'][s]:.0f}%", VFTS)

    z = Grouped([("tables", VFTS), ("mongo", MONGO), ("cache", VFTS_DEEP)], SIZE, lambda v: f"{v:,} MB", factor=sfac,
                top=1.55, width=6.4, bar_h=0.19, gap=0.04, ggap=0.28)
    zl = legend([("vfts index, stored in the database", VFTS), ("MongoDB Search index", MONGO),
                 ("vfts node cache, the copy each node searches", VFTS_DEEP)], size=15).move_to([0, -3.35, 0])
    f.play(FadeIn(zl[0]), FadeIn(zl[1]), _show_two(z), run_time=1.5)
    f.at(tk, "sixty-six to eighty-nine percent")
    f.play(LaggedStart(*[FadeIn(b, scale=1.3) for b in z.badges()], lag_ratio=0.12), run_time=0.8)
    t = [SIZE["tables"][s] / SIZE["mongo"][s] for s in SETS]
    f.sub(f"stored in the database: the vfts index is {100 * min(t):.0f} to {100 * max(t):.0f}% of the MongoDB Search index")
    f.at(tk, "MongoDB Search keeps the smaller copy on each")
    f.play(FadeIn(zl[2]), _grow_series(z, 2), run_time=1.0)
    c = [SIZE["mongo"][s] / SIZE["cache"][s] for s in SETS]
    f.sub(f"the copy on each search node: the MongoDB Search index is {100 * min(c):.0f} to {100 * max(c):.0f}% of the vfts node cache")

    # ---- the index build: searchable sooner on 3 of 5; the full build with the merge ----
    f.at(tk, "V-F-T-S made its index searchable sooner", early=0.3)
    f.clear_stage(run_time=0.4)
    nv = sum(BUILD_SEARCHABLE[s] < BUILD["mongo"][s] for s in SETS)
    f.head(["Index build: ", (f"vfts searchable sooner on {nv} of {len(SETS)}.", VFTS)],
           sub="seconds until searchable · shorter is better")
    bdata = {"mongo": BUILD["mongo"], "vidx": BUILD_SEARCHABLE, "vmrg": BUILD["vfts"]}

    def bfac(s):
        m, v = BUILD["mongo"][s], BUILD_SEARCHABLE[s]
        return (f"vfts {m / v:.1f}×", VFTS) if v < m else (f"MongoDB {v / m:.1f}×", MONGO)

    g = Grouped([("mongo", MONGO), ("vidx", VFTS), ("vmrg", VFTS_DEEP)], bdata, lambda v: f"{v:.1f} s", factor=bfac,
                top=1.55, width=6.4, bar_h=0.19, gap=0.04, ggap=0.28)
    lg = legend([("MongoDB Search, ready", MONGO), ("vfts, searchable", VFTS),
                 ("vfts + merge into one segment", VFTS_DEEP)]).move_to([0, -3.35, 0])
    f.play(FadeIn(lg[0]), FadeIn(lg[1]), _show_two(g), run_time=1.5)
    f.play(LaggedStart(*[FadeIn(b, scale=1.3) for b in g.badges()], lag_ratio=0.12), run_time=0.7)
    f.at(tk, "including the merge into one segment")
    f.play(FadeIn(lg[2]), _grow_series(g, 2), run_time=1.0)
    r = [BUILD["vfts"][s] / BUILD["mongo"][s] for s in SETS]
    f.sub(f"with the merge into one segment: MongoDB Search {min(r):.2f}× to {max(r):.1f}× sooner")
