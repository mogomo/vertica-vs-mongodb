"""
film.py - "Vertica against MongoDB, on MongoDB's home ground": the whole film on one timeline.

    PY=<a Python with manim 0.21>
    $PY -m manim -ql film.py Film                  # draft, 480p15
    $PY -m manim -qh --fps 60 film.py Film         # final, 1080p60
    ONLY=04,07 $PY -m manim -ql film.py Film       # some scenes only

One scene per take of VIDEO/narration.md (01 to 14) and a closing card. A scene lasts as long as
its recording, VIDEO/AUDIO/voice_<NN>.mp3, which is played with it; without a recording (a draft)
it lasts as long as its words take at 140 words a minute. Every number is from results/ of the
repository (README.md "Results"). The style (palette, fonts, type scale) is the vfts film's.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from style import *  # noqa: F401,F403  (palette, fonts, body(), head(), ...)

ROOT = Path(__file__).resolve().parent
VIDEO = ROOT.parent
AUDIO = VIDEO / "AUDIO"
NARRATION = VIDEO / "narration.md"

# series colours (the charts of the repository: results/charts)
VFTS, VFTS_D, MONGO, MONGO_T, ES_C, OS_C = "#2A78D6", "#5CA0F0", "#C2416B", "#8A8984", "#EB6834", "#1BAF7A"
SETS = ["Enron", "PubMed", "MS MARCO", "Wikipedia, Hebrew", "Wikipedia, Arabic"]


def takes() -> dict:
    """Scene id -> (title, spoken words) from narration.md."""
    out, cur, words = {}, None, []
    for line in NARRATION.read_text(encoding="utf-8").splitlines():
        m = re.match(r"## (\d\d) - (.+)", line)
        if m:
            if cur:
                out[cur[0]] = (cur[1], " ".join(words))
            cur, words = (m.group(1), m.group(2)), []
        elif cur and line.strip() and not line.startswith("**On screen") and not line.startswith("---") and not line.startswith("**Disclaimer"):
            words.append(line.strip())
    if cur:
        out[cur[0]] = (cur[1], " ".join(words))
    return out


def duration(tid: str, text: str) -> tuple[float, Path | None]:
    mp3 = AUDIO / f"voice_{tid}.mp3"
    if mp3.exists():
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)],
                           capture_output=True, text=True)
        try:
            return float(r.stdout.strip()) + 0.6, mp3
        except ValueError:
            pass
    return max(6.0, len(text.split()) / 140 * 60 + 1.0), None


def fmt(v: float) -> str:
    if v >= 1_000_000:
        return f"{v / 1_000_000:.2f}M"
    if v >= 100_000:
        return f"{v / 1000:,.0f}k"
    if v >= 100:
        return f"{v:,.0f}"
    if v >= 10:
        return f"{v:.1f}"
    return f"{v:.2f}"


def title_block(text: str, sub: str | None = None) -> VGroup:
    t = body(text, size=FS_TITLE, weight=BOLD)
    g = VGroup(t)
    if sub:
        g.add(body(sub, size=FS_CAPTION, color=GRAY_TEXT))
    g.arrange(DOWN, aligned_edge=LEFT, buff=0.18)
    g.to_corner(UL, buff=0.6)
    return g


def bars(groups, series, width=7.2, bar_h=0.26, gap=0.06, ggap=0.32, label_w=2.6, unit=""):
    """groups: [(label, {key: value})]; series: [(key, name, colour)]. Horizontal bars, values at the tips."""
    vmax = max(v for _, g in groups for v in g.values() if v)
    rows, y = VGroup(), 0.0
    for label, vals in groups:
        keys = [k for k, _, _ in series if vals.get(k)]
        top = y
        for k, name, col in series:
            v = vals.get(k)
            if not v:
                continue
            w = max(0.03, width * v / vmax)
            b = Rectangle(width=w, height=bar_h).set_fill(col, 1).set_stroke(width=0).move_to([0, y, 0], aligned_edge=LEFT)
            t = body(fmt(v) + unit, size=15, color=WHITE_SOFT).next_to(b, RIGHT, buff=0.1)
            rows.add(VGroup(b, t))
            y -= bar_h + gap
        lab = body(label, size=17, color=GRAY_TEXT).move_to([-0.15, (top + y + bar_h + gap) / 2, 0], aligned_edge=RIGHT)
        rows.add(lab)
        y -= ggap
    legend = VGroup(*[VGroup(Square(0.18).set_fill(c, 1).set_stroke(width=0), body(n, size=15, color=GRAY_TEXT)).arrange(RIGHT, buff=0.1)
                      for _, n, c in series]).arrange(RIGHT, buff=0.35)
    g = VGroup(legend, rows)
    legend.next_to(rows, UP, buff=0.35).align_to(rows, LEFT)
    return g


def fit_below(g, t, bottom=-3.45, buff=0.4, shift=2.6):
    """Place a chart under its title, scaled down when it would pass the bottom margin."""
    room = (t.get_bottom()[1] - buff) - bottom
    if g.height > room:
        g.scale(room / g.height)
    g.next_to(t, DOWN, buff=buff).align_to(t, LEFT).shift(RIGHT * shift)
    return g


def tiles(items, w=3.0, h=1.7) -> VGroup:
    g = VGroup()
    for big, small, col in items:
        box = RoundedRectangle(corner_radius=0.14, width=w, height=h).set_fill("#1C1C22", 1).set_stroke(col, 1.6)
        b = body(big, size=FS_BIG, color=col, weight=BOLD)
        s = body(small, size=17, color=GRAY_TEXT)
        VGroup(b, s).arrange(DOWN, buff=0.16).move_to(box)
        g.add(VGroup(box, b, s))
    return g.arrange(RIGHT, buff=0.3)


def bullets(lines, size=FS_BODY, color=WHITE_SOFT) -> VGroup:
    g = VGroup(*[VGroup(Dot(radius=0.06, color=PINK), body(l, size=size, color=color)).arrange(RIGHT, buff=0.22) for l in lines])
    return g.arrange(DOWN, aligned_edge=LEFT, buff=0.32)


def wordmark(text: str, col: str) -> VGroup:
    t = body(text, size=FS_HERO, color=col, weight=BOLD)
    return VGroup(t)


# ------------------------------------------------------------------ the scenes: build(scene, seconds)

def s01(sc, T):
    v = ImageMobject(str(ROOT / "assets/logos/vertica_product.png")).scale_to_fit_height(1.0)
    m = wordmark("MongoDB", MONGO)
    vs = body("against", size=FS_HEAD, color=GRAY_TEXT)
    row = Group(v, vs, m).arrange(RIGHT, buff=0.7).shift(UP * 0.6)
    sub = body("on MongoDB's home ground", size=FS_TITLE, color=WHITE_SOFT).next_to(row, DOWN, buff=0.7)
    items = bullets(["store a document", "read it by its id", "change one field", "search its text"], size=FS_CAPTION, color=GRAY_TEXT)
    items.arrange(RIGHT, buff=0.6).next_to(sub, DOWN, buff=0.8)
    sc.play(FadeIn(v, shift=UP * 0.2), FadeIn(vs), FadeIn(m, shift=UP * 0.2), run_time=1.2)
    sc.play(Write(sub), run_time=1.0)
    sc.play(LaggedStart(*[FadeIn(i, shift=UP * 0.1) for i in items], lag_ratio=0.5), run_time=min(4, T * 0.3))
    return Group(row, sub, items)


def s02(sc, T):
    t = title_block("The contenders")
    cols = VGroup()
    for name, col, lines in (("MongoDB Search", MONGO, ["$search, Lucene", "in mongot, a separate process", "mongod -> gRPC -> mongot"]),
                             ("MongoDB $text", MONGO_T, ["the built-in text index", "inside the database", "words and phrases only"]),
                             ("Vertica + vfts", VFTS, ["BM25, phrases, proximity", "inside SQL (a C++ UDx)", "tserve: one statement per session"])):
        box = RoundedRectangle(corner_radius=0.14, width=3.9, height=3.2).set_fill("#16161B", 1).set_stroke(col, 1.8)
        h = body(name, size=FS_HEAD, color=col, weight=BOLD)
        ls = VGroup(*[body(l, size=18, color=GRAY_TEXT) for l in lines]).arrange(DOWN, aligned_edge=LEFT, buff=0.18)
        VGroup(h, ls).arrange(DOWN, aligned_edge=LEFT, buff=0.35).move_to(box)
        cols.add(VGroup(box, h, ls))
    cols.arrange(RIGHT, buff=0.35).shift(DOWN * 0.3)
    sc.play(FadeIn(t), run_time=0.6)
    sc.play(LaggedStart(*[FadeIn(c, shift=UP * 0.2) for c in cols], lag_ratio=0.6), run_time=min(6, T * 0.4))
    return VGroup(t, cols)


def s03(sc, T):
    t = title_block("A fair fight", "one machine, one system at a time")
    b = bullets(["the same five collections: 517k emails, 933k abstracts, 8.8M passages, 2 x 300k articles",
                 "the same queries, parsed by vfts and written as the same tree for MongoDB",
                 "a native client on each side, 3 rounds, the median",
                 "the same answers: MRR@10 0.1812 (MongoDB Search) vs 0.1815 (vfts)",
                 "Elasticsearch and OpenSearch as published; vfts re-measured: within 2%"], size=21).next_to(t, DOWN, buff=0.6).align_to(t, LEFT)
    sc.play(FadeIn(t), run_time=0.6)
    sc.play(LaggedStart(*[FadeIn(x, shift=RIGHT * 0.2) for x in b], lag_ratio=0.8), run_time=min(T * 0.6, 10))
    return VGroup(t, b)


def s04(sc, T):
    t = title_block("Full-text search", "queries per second, 32 clients")
    data = [(s, {"v": v, "m": m, "e": e}) for s, v, m, e in zip(SETS, [6832, 11740, 3218, 20138, 17559], [2236, 3703, 1207, 4542, 3620],
                                                                  [3902, 7964, 2729, 10100, 10050])]
    g = bars(data, [("v", "vfts, tserve", VFTS), ("m", "MongoDB Search", MONGO), ("e", "Elasticsearch", ES_C)])
    fit_below(g, t, bottom=-3.0)
    sc.play(FadeIn(t), FadeIn(g[0]), run_time=0.8)
    sc.play(LaggedStart(*[GrowFromEdge(r[0], LEFT) if isinstance(r, VGroup) and len(r) == 2 else FadeIn(r) for r in g[1]], lag_ratio=0.08),
            run_time=min(T * 0.35, 6))
    sc.play(*[FadeIn(r[1]) for r in g[1] if isinstance(r, VGroup) and len(r) == 2], run_time=0.6)
    lat = body("one client: 0.58-2.95 ms (vfts)  vs  3.40-9.33 ms (MongoDB Search)", size=20, color=WHITE_SOFT).to_edge(DOWN, buff=0.3)
    sc.wait(max(0.5, T * 0.35))
    sc.play(FadeIn(lat, shift=UP * 0.1), run_time=0.8)
    return VGroup(t, g, lat)


def s05(sc, T):
    t = title_block("The built-in $text index")
    tl = tiles([("7 / s", "Enron, 32 clients", MONGO_T), ("14 of 40", "Enron queries it can write", MONGO_T), ("1.3 s", "per query, one client", MONGO_T)], w=3.6)
    tl.next_to(t, DOWN, buff=1.0)
    sc.play(FadeIn(t), run_time=0.5)
    sc.play(LaggedStart(*[FadeIn(x, scale=0.9) for x in tl], lag_ratio=0.7), run_time=min(T * 0.5, 5))
    return VGroup(t, tl)


def s06(sc, T):
    t = title_block("Search, with the documents", "the top 10 with their text, per second, 32 clients")
    data = [(s, {"v": v, "m": m}) for s, v, m in zip(SETS, [6499, 11186, 3494, 6192, 6774], [2192, 3340, 682, 3934, 3176])]
    g = bars(data, [("v", "vfts + document store", VFTS), ("m", "MongoDB Search", MONGO)])
    fit_below(g, t)
    sc.play(FadeIn(t), FadeIn(g[0]), run_time=0.8)
    sc.play(LaggedStart(*[FadeIn(r) for r in g[1]], lag_ratio=0.1), run_time=min(T * 0.5, 6))
    return VGroup(t, g)


def s07(sc, T):
    t = title_block("A document by its id", "MongoDB's core operation, reads per second, 32 clients")
    data = [(s, {"d": d, "t": tv, "m": m}) for s, d, tv, m in zip(SETS, [926677, 1060906, 1256301, 756413, 824282],
                                                                  [164512, 230457, 265580, 102569, 126374],
                                                                  [262099, 278833, 260355, 243648, 244533])]
    g = bars(data, [("m", "MongoDB find by _id", MONGO), ("t", "vfts through tserve", VFTS), ("d", "vfts, the broker reads the store", VFTS_D)],
             bar_h=0.22, gap=0.05, ggap=0.26)
    fit_below(g, t, bottom=-3.0)
    sql = body("plain SQL, a statement per read: 509-1,783 per second", size=19, color=GRAY_TEXT).to_edge(DOWN, buff=0.3)
    sc.play(FadeIn(t), FadeIn(g[0]), run_time=0.8)
    sc.play(LaggedStart(*[FadeIn(r) for r in g[1]], lag_ratio=0.06), run_time=min(T * 0.5, 8))
    sc.play(FadeIn(sql), run_time=0.6)
    return VGroup(t, g, sql)


def s08(sc, T):
    t = title_block("Filters and facets", "a custodian per document, 10 of 150 on legal hold")
    tl = tiles([("0.5 s", "add it: vfts (Enron)", VFTS), ("27 s", "add it: MongoDB", MONGO),
                ("0.81 ms", "facet, MS MARCO: vfts", VFTS), ("211 ms", "facet: MongoDB", MONGO)], w=2.9)
    tl.next_to(t, DOWN, buff=1.0)
    x = body("48 times faster facets on MS MARCO, 54-69 times faster to add data", size=FS_CAPTION, color=WHITE_SOFT).next_to(tl, DOWN, buff=0.7)
    sc.play(FadeIn(t), run_time=0.5)
    sc.play(LaggedStart(*[FadeIn(i, scale=0.9) for i in tl], lag_ratio=0.6), run_time=min(T * 0.5, 6))
    sc.play(FadeIn(x), run_time=0.6)
    return VGroup(t, tl, x)


def s09(sc, T):
    t = title_block("New documents: MongoDB wins", "one per request, per second, 32 clients")
    data = [("Enron", {"v": 900, "b": 1259, "m": 5566}), ("MS MARCO", {"v": 946, "b": 1296, "m": 10719})]
    g = bars(data, [("v", "vfts, group commit", VFTS), ("b", "vfts, 4 sessions", "#EDA100"), ("m", "MongoDB insert", MONGO)], bar_h=0.4,
             gap=0.1, ggap=0.5)
    fit_below(g, t, buff=0.6, shift=2.0)
    sc.play(FadeIn(t), FadeIn(g[0]), run_time=0.8)
    sc.play(LaggedStart(*[FadeIn(r) for r in g[1]], lag_ratio=0.15), run_time=min(T * 0.5, 5))
    return VGroup(t, g)


def s10(sc, T):
    t = title_block("How soon is a new document found")
    g = bars([("searchable after", {"v": 25.4, "m": 801.2})], [("v", "vfts, live view", VFTS), ("m", "MongoDB Search", MONGO)],
             bar_h=0.6, gap=0.2, unit=" ms")
    fit_below(g, t, buff=1.0)
    x = body("32 times sooner", size=FS_BIG, color=VFTS, weight=BOLD).next_to(g, DOWN, buff=0.8)
    sc.play(FadeIn(t), FadeIn(g[0]), run_time=0.6)
    sc.play(LaggedStart(*[FadeIn(r) for r in g[1]], lag_ratio=0.3), run_time=min(T * 0.4, 4))
    sc.play(FadeIn(x, scale=0.9), run_time=0.8)
    return VGroup(t, g, x)


def s11(sc, T):
    t = title_block("What was built: vfts 0.6.0")
    code = VGroup(mono("CALL vfts.refresh_docs('emails');"),
                  mono("POST /emails/_mget   {\"ids\": [42]}"),
                  mono("POST /emails/_search {\"query\": \"...\", \"fetch\": true}"),
                  mono("vfts_broker --docs store | direct | input"),
                  mono("POST /emails/_doc    {\"id\": 7, \"body\": \"...\"}")).arrange(DOWN, aligned_edge=LEFT, buff=0.32)
    code.next_to(t, DOWN, buff=0.7).align_to(t, LEFT)
    sc.play(FadeIn(t), run_time=0.5)
    sc.play(LaggedStart(*[FadeIn(c, shift=RIGHT * 0.2) for c in code], lag_ratio=0.9), run_time=min(T * 0.7, 12))
    return VGroup(t, code)


def s12(sc, T):
    t = title_block("Where MongoDB wins")
    b = bullets(["many small writes: 4-8 times the documents per second",
                 "building its search index: 1.2-3 times faster, and smaller",
                 "a small partial update: 5,174 Enron documents, 0.24 s vs 0.33 s",
                 "long articles read through vfts's search statement",
                 "one product for documents: nothing to refresh, nothing second to run"]).next_to(t, DOWN, buff=0.6).align_to(t, LEFT)
    sc.play(FadeIn(t), run_time=0.5)
    sc.play(LaggedStart(*[FadeIn(x, shift=RIGHT * 0.2) for x in b], lag_ratio=0.8), run_time=min(T * 0.7, 10))
    return VGroup(t, b)


def s13(sc, T):
    t = title_block("The verdict")
    tl = tiles([("2.7-4.9x", "search", VFTS), ("1.6-5.1x", "search + documents", VFTS), ("3.1-4.8x", "read by id", VFTS),
                ("48x", "facets, MS MARCO", VFTS), ("32x", "sooner searchable", VFTS)], w=2.45, h=1.6).next_to(t, DOWN, buff=0.7)
    m = body("MongoDB: many single-document writes, and a faster index build", size=FS_CAPTION, color=MONGO).next_to(tl, DOWN, buff=0.7)
    sc.play(FadeIn(t), run_time=0.5)
    sc.play(LaggedStart(*[FadeIn(i, scale=0.9) for i in tl], lag_ratio=0.5), run_time=min(T * 0.5, 7))
    sc.play(FadeIn(m), run_time=0.8)
    return VGroup(t, tl, m)


def s14(sc, T):
    t = title_block("On GitHub")
    r = VGroup(mono("github.com/mogomo/vertica-vs-mongodb", size=FS_HEAD), mono("github.com/mogomo/vfts  (0.6.0)", size=FS_BODY)).arrange(DOWN, buff=0.4)
    r.move_to(ORIGIN)
    x = body("every script, every run, every chart: measure your own workload", size=FS_CAPTION, color=GRAY_TEXT).next_to(r, DOWN, buff=0.8)
    sc.play(FadeIn(t), FadeIn(r[0], shift=UP * 0.2), run_time=1.0)
    sc.play(FadeIn(r[1]), FadeIn(x), run_time=1.0)
    return VGroup(t, r, x)


SCENES = {"01": s01, "02": s02, "03": s03, "04": s04, "05": s05, "06": s06, "07": s07, "08": s08, "09": s09,
          "10": s10, "11": s11, "12": s12, "13": s13, "14": s14}


class Film(Scene):
    def construct(self):
        only = {x.strip() for x in os.environ.get("ONLY", "").split(",") if x.strip()}
        tk = takes()
        for tid, build in SCENES.items():
            if only and tid not in only:
                continue
            title, text = tk.get(tid, ("", ""))
            T, mp3 = duration(tid, text)
            if mp3:
                self.add_sound(str(mp3))
            t0 = self.renderer.time
            g = build(self, T)
            left = T - (self.renderer.time - t0) - 0.6
            if left > 0:
                self.wait(left)
            self.play(FadeOut(g), run_time=0.6)
        if not only or "end" in only:
            d = VGroup(body("A personal demonstration of what a Vertica UDx can do.", size=FS_CAPTION, color=GRAY_TEXT),
                       body("Not part of Rocket Software's Vertica offering; not endorsed by Rocket Software or MongoDB, Inc.", size=FS_CAPTION, color=GRAY_TEXT),
                       body("Product names belong to their owners. Results of one machine and one configuration.", size=FS_CAPTION, color=GRAY_TEXT)).arrange(DOWN, buff=0.25)
            self.play(FadeIn(d), run_time=0.8)
            self.wait(4)
            self.play(FadeOut(d), run_time=0.8)
