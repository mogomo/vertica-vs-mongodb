"""Take 04 - full-text search: throughput, latency, why (where the query runs), MongoDB $text."""
from kit import *
from facts import MS1, QPS, SETS, TEXT_CANNOT
from scenes.common import Grouped, fx, legend


def build(f, tk):
    f.head(["Queries per second, ", ("32 clients.", VFTS)], sub="median of 3 rounds · higher is better")
    g = Grouped([("vfts", VFTS), ("mongo", MONGO)], QPS, lambda v: f"{v:,.0f}",
                factor=lambda s: (fx(QPS["vfts"][s] / QPS["mongo"][s]), AMBER), top=1.3)
    lg = legend([("Vertica · vfts", VFTS), ("MongoDB Search", MONGO)]).move_to([0, -3.3, 0])
    f.play(FadeIn(lg), run_time=0.3)
    for s in SETS:
        f.play(g.show(s, badge=False, run_time=0.45), run_time=0.45)
    f.at(tk, "between two point seven and four point nine times")
    f.play(LaggedStart(*[FadeIn(b, scale=1.3) for b in g.badges()], lag_ratio=0.12), run_time=0.8)
    f.at(tk, "four point nine times", end=True)
    lo = min(g.badges(), key=lambda b: float(b[1].text.rstrip("×")))
    hi = max(g.badges(), key=lambda b: float(b[1].text.rstrip("×")))
    f.play(Indicate(lo, color=AMBER, scale_factor=1.15), Indicate(hi, color=AMBER, scale_factor=1.15), run_time=0.6)

    f.at(tk, "On Hebrew Wikipedia", early=0.2)
    f.play(FadeOut(VGroup(g, lg)), run_time=0.4)
    f.sub("Wikipedia, Hebrew · 300,000 articles · 32 clients")
    rows = SpeedRows([("Vertica · vfts", "tserve", QPS["vfts"]["wiki_he"], VFTS, f"{QPS['vfts']['wiki_he']:,}"),
                      ("MongoDB Search", "$search, mongot", QPS["mongo"]["wiki_he"], MONGO, f"{QPS['mongo']['wiki_he']:,}")],
                     top=1.0)
    f.play(rows.show(0), run_time=0.6)
    f.at(tk, "against four and a half thousand")
    f.play(rows.show(1), run_time=0.6)
    fl = factor_line([("4.4×", AMBER), " the queries per second"], y=-1.8)
    f.play(FadeIn(fl, shift=UP * 0.1), run_time=0.45)

    # latency
    f.at(tk, "With a single client", early=0.3)
    rows.stop()
    f.play(FadeOut(VGroup(rows, fl)), run_time=0.4)
    f.head(["Mean latency, ", ("one client.", VFTS)], sub="milliseconds per query · shorter is better")
    lat = Grouped([("vfts", VFTS), ("mongo", MONGO)], MS1, lambda v: f"{v:.2f} ms",
                  factor=lambda s: (fx(MS1["mongo"][s] / MS1["vfts"][s]), AMBER), top=1.3, width=6.2)
    f.play(LaggedStart(*[lat.show(s, badge=False, run_time=0.5) for s in SETS], lag_ratio=0.2), run_time=1.6)
    f.at(tk, "under three milliseconds for V-F-T-S")
    f.play(*[Indicate(lat.groups[s].bars[0].text, color=VFTS, scale_factor=1.12) for s in SETS], run_time=0.6)
    f.at(tk, "between three and nine for MongoDB Search")
    f.play(*[Indicate(lat.groups[s].bars[1].text, color=MONGO, scale_factor=1.12) for s in SETS], run_time=0.6)

    # why: where the query runs
    f.at(tk, "The main reason is architectural", early=0.4)
    f.clear_stage(run_time=0.4)
    f.head(["Why: ", ("where the query runs.", AMBER)])
    y1, y2 = 0.75, -1.85
    capm = caps("MongoDB Search", size=12, color=MONGO, spacing=0.25).move_to([-5.6, y1 + 1.0, 0], aligned_edge=LEFT)
    capv = caps("Vertica with vfts", size=12, color=VFTS, spacing=0.25).move_to([-5.6, y2 + 1.0, 0], aligned_edge=LEFT)
    cl1 = node("Client", GRAY_TEXT, w=1.7, h=0.95, size=16).move_to([-4.9, y1, 0])
    md = node("mongod", MONGO, w=2.0, h=0.95, size=17, sub="database").move_to([-1.3, y1, 0])
    mt = node("mongot", MONGO, w=2.0, h=0.95, size=17, sub="search process").move_to([3.6, y1, 0])
    luc = pill("Lucene, as in Elasticsearch", MONGO, size=10).next_to(mt, UP, buff=0.15)
    cl2 = node("Client", GRAY_TEXT, w=1.7, h=0.95, size=16).move_to([-4.9, y2, 0])
    vp = card(3.6, 1.25, VFTS).move_to([-0.4, y2, 0])
    vlab = caps("Vertica process", size=10, color=VFTS, spacing=0.22).move_to(vp.box.get_top() + DOWN * 0.22)
    vin = chip("vfts", VFTS, 17).move_to(vp.get_center() + DOWN * 0.12)
    f.play(FadeIn(VGroup(capm, cl1, md)), run_time=0.45)
    f.at(tk, "the same Lucene library as Elasticsearch")
    f.play(FadeIn(mt, shift=LEFT * 0.2), FadeIn(luc), run_time=0.5)
    f.at(tk, "each query passes from the database to the search process and back")
    p1 = VMobject().set_points_as_corners([cl1.card.box.get_right(), md.card.box.get_left()])
    p2 = VMobject().set_points_as_corners([md.card.box.get_right() + UP * 0.2, mt.card.box.get_left() + UP * 0.2])
    p3 = VMobject().set_points_as_corners([mt.card.box.get_left() + DOWN * 0.2, md.card.box.get_right() + DOWN * 0.2])
    grpc = caps("gRPC", size=10, color=MONGO, spacing=0.25).move_to((md.get_right() + mt.get_left()) / 2 + UP * 0.45)
    lines = VGroup(p1, p2, p3).set_stroke(MONGO, 1.6, 0.6)
    f.play(Create(lines), FadeIn(grpc), run_time=0.6)
    dot = data_dot(MONGO, 0.07).move_to(p1.get_start())
    f.add(dot)
    for p in (p1, p2, p3):
        f.play(MoveAlongPath(dot, p), run_time=0.55, rate_func=linear)
    f.play(MoveAlongPath(dot, VMobject().set_points_as_corners([md.card.box.get_left() + DOWN * 0.15, cl1.card.box.get_right() + DOWN * 0.15])),
           run_time=0.5, rate_func=linear)
    f.remove(dot)
    loop1 = flow_line(None, None, MONGO, speed=0.35, dots=1,
                      path=VMobject().set_points_as_corners([cl1.card.box.get_right(), md.card.box.get_left(), md.card.box.get_right(),
                                                             mt.card.box.get_left()]))
    f.add(loop1)
    f.at(tk, "evaluates the query inside the database process")
    f.play(FadeIn(VGroup(capv, cl2, vp, vlab)), run_time=0.4)
    f.play(FadeIn(vin, scale=0.8), run_time=0.3)
    q2 = Line(cl2.card.box.get_right(), vp.box.get_left()).set_stroke(VFTS, 1.6, 0.6)
    f.play(Create(q2), run_time=0.3)
    loop2 = flow_line(None, None, VFTS, speed=1.0, dots=1, path=Line(cl2.card.box.get_right(), vin.get_left()))
    f.add(loop2)
    short = caps("one process: no hop", size=11, color=VFTS, spacing=0.22).next_to(vp, RIGHT, buff=0.5)
    f.play(FadeIn(short), run_time=0.35)

    # $text
    f.at(tk, "MongoDB's older built-in text index", early=0.4)
    f.clear_stage(run_time=0.4)
    f.head([("MongoDB $text", MTEXT), ": the built-in text index."], sub="not a practical alternative for this workload")
    can = []
    for s in ("enron", "pubmed", "wiki_he"):
        no, n = TEXT_CANNOT[s]
        can.append((s, n - no, n))
    c1 = card(5.6, 2.6, MTEXT).move_to([-3.1, -0.45, 0])
    t1 = caps("queries it can express", size=12, color=MTEXT, spacing=0.22).move_to(c1.box.get_top() + DOWN * 0.4)
    lines1 = VGroup(*[VGroup(body({"enron": "Enron", "pubmed": "PubMed", "wiki_he": "Wiki Hebrew"}[s], size=17, color=GRAY_TEXT),
                             num(f"{k} of {n}", size=22)).arrange(RIGHT, buff=0.5)
                      for s, k, n in can]).arrange(DOWN, buff=0.18, aligned_edge=RIGHT).move_to(c1.get_center() + DOWN * 0.2)
    c2 = card(5.6, 2.6, MTEXT).move_to([3.1, -0.45, 0])
    t2 = caps("time per query, one client", size=12, color=MTEXT, spacing=0.22).move_to(c2.box.get_top() + DOWN * 0.4)
    lo, hi = min(MS1["text"].values()), max(MS1["text"].values())
    v2 = num(f"{lo / 1000:.1f} to {hi / 1000:.1f} s", size=40).move_to(c2.get_center() + DOWN * 0.05)
    v2s = body("vfts: under 3 ms", size=16, color=VFTS).next_to(v2, DOWN, buff=0.2)
    f.at(tk, "it can express only a third to two thirds")
    f.play(FadeIn(c1), FadeIn(t1), LaggedStart(*[FadeIn(r, shift=LEFT * 0.1) for r in lines1], lag_ratio=0.2), run_time=0.8)
    f.at(tk, "takes up to three seconds per query")
    f.play(FadeIn(c2), FadeIn(t2), FadeIn(v2, shift=UP * 0.1), run_time=0.6)
    f.play(FadeIn(v2s), run_time=0.3)
