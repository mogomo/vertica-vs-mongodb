"""Take 09 - less memory than the index: a dashboard replayed from the recorded squeeze runs (data/squeeze.json,
made by squeeze_data.py from private/story/scene_data/squeeze): one test clock, the searches per second of each
system as a line that grows with the clock, the memory budget stepping down (no limit, 100%, 50%, 25%, 10% of the
larger index), counters at the right. Every point is a recorded second; nothing is interpolated.
Then the published cold-start result (README "When the index does not fit in memory")."""
import json
from pathlib import Path

from kit import *
from facts import MEM

DATA = json.loads((Path(__file__).resolve().parents[1] / "data" / "squeeze.json").read_text())
CX0, CX1, CY0, CY1 = -5.75, 1.75, -2.95, 1.05      # the plot
RX0, RX1 = 2.75, 6.55                                # the panels at the right
SYS = [("vfts", "Vertica · vfts 0.7", VFTS), ("mongo", "MongoDB Search", MONGO)]
LEVEL = {"none": "no limit", "1.0": "100%", "0.5": "50%", "0.25": "25%", "0.1": "10%"}


def panel(x0, x1, y0, y1):
    return RoundedRectangle(corner_radius=0.12, width=x1 - x0, height=y1 - y0).set_fill(PANEL_FILL, 1) \
        .set_stroke(GRAY_DIM, 1, 0.5).move_to([(x0 + x1) / 2, (y0 + y1) / 2, 0])


def dashboard(f, ds, title, ymax, yticks, note=False):
    v, m = DATA[f"vfts_{ds}"], DATA[f"mongo_{ds}"]
    T = min(v["seconds"], m["seconds"]) - 1
    clock = ValueTracker(0.0)
    xs = lambda t: CX0 + (CX1 - CX0) * t / T
    ys = lambda q: CY0 + (CY1 - CY0) * min(q, ymax) / ymax
    g = VGroup()
    g.add(panel(-6.6, 2.45, -3.55, 1.75))
    g.add(rich([("SEARCHES PER SECOND", GRAY_TEXT), ("  ·  higher is better", WHITE_SOFT), (f"  ·  {title} · 32 clients", GRAY_DIM)], size=13, weight=BOLD)
          .move_to([-6.35, 1.45, 0], aligned_edge=LEFT))
    for q, t in yticks:
        g.add(Line([CX0, ys(q), 0], [CX1, ys(q), 0]).set_stroke(GRAY_DIM, 1, 0.3),
              body(t, size=12, color=GRAY_TEXT).move_to([CX0 - 0.12, ys(q), 0], aligned_edge=RIGHT))
    for k, st in enumerate(v["steps"]):         # the memory steps: bands and marks
        x0 = xs(st["t"])
        x1 = xs(v["steps"][k + 1]["t"]) if k + 1 < len(v["steps"]) else CX1
        band = Rectangle(width=max(0.01, x1 - x0), height=CY1 - CY0).set_stroke(width=0)
        band.set_fill(AMBER, 0.02 + 0.03 * k).move_to([(x0 + x1) / 2, (CY0 + CY1) / 2, 0])
        g.add(band, DashedLine([x0, CY0, 0], [x0, CY1 + 0.05, 0], dash_length=0.05).set_stroke(AMBER, 1, 0.5),
              num(LEVEL[st["level"]], size=13, color=AMBER).move_to([(x0 + x1) / 2, CY1 + 0.2, 0]))
    lg = VGroup()          # what each line is
    for name, col in (("Vertica · vfts 0.7", VFTS), ("MongoDB Search", MONGO)):
        lg.add(VGroup(Line(ORIGIN, RIGHT * 0.45).set_stroke(col, 3), body(name, size=13, color=WHITE_SOFT)).arrange(RIGHT, buff=0.12))
    lg.add(body("each system alone · the same memory", size=12, color=GRAY_DIM))
    g.add(lg.arrange(RIGHT, buff=0.45).move_to([(CX0 + CX1) / 2, CY0 - 0.32, 0]))
    # right column
    g.add(panel(RX0, RX1, 0.45, 1.75), caps("Test clock · mm:ss", size=11, color=GRAY_TEXT, spacing=0.12).move_to([RX0 + 0.25, 1.5, 0], aligned_edge=LEFT))
    g.add(panel(RX0, RX1, -0.95, 0.3), caps("Memory for the index", size=11, color=GRAY_TEXT, spacing=0.12).move_to([RX0 + 0.25, 0.05, 0], aligned_edge=LEFT))
    g.add(panel(RX0, RX1, -2.3, -1.1), caps("Searches per second", size=11, color=GRAY_TEXT, spacing=0.12).move_to([RX0 + 0.25, -1.35, 0], aligned_edge=LEFT))
    g.add(panel(RX0, RX1, -3.55, -2.45), caps("Read from disk, MB/s", size=11, color=GRAY_TEXT, spacing=0.12).move_to([RX0 + 0.25, -2.7, 0], aligned_edge=LEFT))
    f.play(FadeIn(g), run_time=0.6)

    sec = lambda: max(0, min(T, int(clock.get_value())))

    def line(key, col):
        d = DATA[f"{key}_{ds}"]["qps"]

        def mk():
            n = sec()
            if n < 2:
                return VMobject()
            pts = [[xs(i + 0.5), ys(d[i]), 0] for i in range(n)]
            return VMobject().set_points_as_corners(pts).set_stroke(col, 2.4)
        return always_redraw(mk)

    def tip(key, col):
        d = DATA[f"{key}_{ds}"]["qps"]
        return always_redraw(lambda: Dot([xs(max(sec(), 1) - 0.5), ys(d[max(sec(), 1) - 1]), 0], radius=0.055, color=col))

    def clock_text():
        s = sec()
        return num(f"{s // 60:02d}:{s % 60:02d}", size=40, color=WHITE_SOFT).move_to([RX0 + 0.25, 0.85, 0], aligned_edge=LEFT)

    def budget():
        s = sec()
        mb = next((st["mb"] for st in reversed(v["steps"]) if st["t"] <= s), None)
        lvl = next((st["level"] for st in reversed(v["steps"]) if st["t"] <= s), "none")
        full = RX1 - RX0 - 0.5
        share = 1.0 if lvl == "none" else float(lvl)
        box = Rectangle(width=full * share, height=0.22).set_fill(AMBER, 0.75).set_stroke(AMBER, 1)
        box.move_to([RX0 + 0.25, -0.7, 0], aligned_edge=LEFT)
        frame = Rectangle(width=full, height=0.22).set_stroke(GRAY_DIM, 1, 0.7).move_to([RX0 + 0.25, -0.7, 0], aligned_edge=LEFT)
        t = num("no limit" if mb is None else f"{LEVEL[lvl]} · {mb:,} MB", size=18, color=AMBER).move_to([RX1 - 0.25, -0.3, 0], aligned_edge=RIGHT)
        return VGroup(frame, box, t)

    def counters(field, y, fmt):
        def mk():
            s = max(sec(), 1) - 1
            row = VGroup()
            for j, (key, name, col) in enumerate(SYS):
                val = DATA[f"{key}_{ds}"][field][s] or 0
                x = RX0 + 0.25 + j * 1.9
                row.add(body(name.split(" · ")[-1] if key == "vfts" else "MongoDB", size=12, color=col).move_to([x, y + 0.2, 0], aligned_edge=LEFT),
                        num(fmt(val), size=24, color=col).move_to([x, y - 0.12, 0], aligned_edge=LEFT))
            return row
        return always_redraw(mk)

    live = VGroup(*[line(k, c) for k, _, c in SYS], *[tip(k, c) for k, _, c in SYS], always_redraw(clock_text), always_redraw(budget),
                  counters("qps", -1.75, lambda x: f"{x:,.0f}"), counters("read_mb_s", -3.1, lambda x: f"{x:,.0f}"))
    if note:    # what happened when the red line dropped: a callout in the empty space between the lines
        q = m["qps"]
        t10 = v["steps"][-1]["t"]
        drop = next(i for i in range(int(t10), len(q)) if q[i] < 0.2 * q[int(t10) - 5])
        rd = sorted(x for x in m["read_mb_s"][int(t10) + 5:] if x is not None)
        rd_med = rd[len(rd) // 2] / 1000
        q10 = sum(q[int(t10) + 5:-1]) / max(1, len(q[int(t10) + 5:-1]))
        vq = sum(v["qps"][int(t10) + 5:-1]) / max(1, len(v["qps"][int(t10) + 5:-1]))
        lines_ = [[("At 10%: ", AMBER), ("MongoDB Search's index no longer fits in memory", WHITE_SOFT)],
                  [(f"every search reads from disk: {rd_med:.1f} GB/s", GRAY_TEXT)],
                  [(f"{q10:.0f} searches per second; vfts stays at about {vq / 1000:.0f},000", GRAY_TEXT)]]
        txt = VGroup(*[rich(l, size=13, weight=NORMAL) for l in lines_]).arrange(DOWN, buff=0.08, aligned_edge=LEFT)
        box = RoundedRectangle(corner_radius=0.08, width=txt.width + 0.36, height=txt.height + 0.28)
        box.set_fill(CARD_FILL, 0.96).set_stroke(MONGO, 1.2, 0.9)
        call = VGroup(box, txt)
        call.move_to([CX1 - 0.15 - box.width / 2, ys(0.53 * ymax), 0])     # between the blue line (~6,000) and the red (~2,400)
        txt.move_to(box)
        tipx = xs(drop + 0.5)
        ptr = VGroup(Line([tipx, call.get_bottom()[1], 0], [tipx, ys(max(q[drop], 0)) + 0.12, 0]).set_stroke(MONGO, 1.2, 0.9),
                     Dot([tipx, ys(max(q[drop], 0)) + 0.12, 0], radius=0.035, color=MONGO))
        shown = VGroup(call, ptr)
        live.add(always_redraw(lambda: shown.copy() if clock.get_value() >= drop + 4 else VGroup()))
    f.add(live)
    return clock, T, g, live


def build(f, tk):
    f.head(["Less memory ", ("than the index.", VFTS)], sub="memory taken away while it runs: a share of the larger index, the rest on disk")
    clock, T, g, live = dashboard(f, "enron", "Enron, 517,401 emails", 8000, [(0, "0"), (2000, "2,000"), (4000, "4,000"), (6000, "6,000"), (8000, "8,000")], note=True)
    f.at(tk, "In this test")
    f.play(clock.animate.set_value(T), run_time=max(4.0, f.cue(tk, "where VFTS read almost nothing", end=True) - 0.7 - f.now()), rate_func=linear)

    f.at(tk, "On the nine-million-passage collection", early=0.3)
    f.play(FadeOut(VGroup(g, live)), run_time=0.4)
    f.remove(live)
    clock2, T2, g2, live2 = dashboard(f, "msmarco", "MS MARCO, 8,841,823 passages", 4000,
                                      [(0, "0"), (1000, "1,000"), (2000, "2,000"), (3000, "3,000"), (4000, "4,000")])
    f.play(clock2.animate.set_value(T2), run_time=max(3.0, f.cue(tk, "and MongoDB Search forty", end=True) - 0.7 - f.now()), rate_func=linear)

    f.at(tk, "Started cold", early=0.3)
    f.play(FadeOut(VGroup(g2, live2)), run_time=0.4)
    f.remove(live2)
    m = MEM[("enron", 25)]
    f.head(["Started cold, ", ("a quarter of the memory.", VFTS)], sub="Enron · 32 clients · searches per second · README: When the index does not fit in memory")
    rows = SpeedRows([("Vertica · vfts 0.7", "reads the pages it needs", m["vfts"], VFTS, f"{m['vfts']:,}"),
                      ("MongoDB Search", "mongot, Lucene", m["mongo"], MONGO, f"{m['mongo']:,}")], top=1.0)
    f.play(rows.show(0), run_time=0.6)
    f.at(tk, "and seventy-two for MongoDB Search")
    f.play(rows.show(1), run_time=0.6)
    fl = factor_line([(f"{m['vfts'] / m['mongo']:.0f}×", AMBER), " the searches per second"], y=-1.8)
    f.play(FadeIn(fl, shift=UP * 0.1), run_time=0.45)
    rows.stop()
