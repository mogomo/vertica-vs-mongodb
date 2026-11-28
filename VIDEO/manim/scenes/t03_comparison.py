"""Take 03 - why this comparison: the earlier benchmark, MongoDB next, the workloads, the test setup."""
from kit import *
from facts import DOCS, KIND, MRR, NAME, QPS


def build(f, tk):
    f.head(["Earlier: vfts against ", ("Elasticsearch", ES), " and ", ("OpenSearch.", OS)],
           sub="published vfts benchmark · same hardware, same data · Wikipedia, Hebrew · 32 clients")
    rows = SpeedRows([("Vertica · vfts", "queries per second", QPS["vfts"]["wiki_he"], VFTS, f"{QPS['vfts']['wiki_he']:,}"),
                      ("OpenSearch", "queries per second", QPS["os"]["wiki_he"], OS, f"{QPS['os']['wiki_he']:,}"),
                      ("Elasticsearch", "queries per second", QPS["es"]["wiki_he"], ES, f"{QPS['es']['wiki_he']:,}")],
                     top=1.25, row_h=0.85, gap=0.2)
    f.at(tk, "against Elasticsearch and OpenSearch")
    f.play(rows.show(0), run_time=0.6)
    f.play(rows.show(1), rows.show(2), run_time=0.6)
    f.at(tk, "It returned the same results")
    same = VGroup(check(0.22), caps("same results", size=12, color=OS, spacing=0.25)).arrange(RIGHT, buff=0.15)
    same.move_to([0, -1.75, 0])
    f.play(FadeIn(same, shift=UP * 0.1), run_time=0.4)
    f.at(tk, "by ten percent to a factor of two")
    fl = factor_line([("1.1× to 2×", AMBER), " the queries per second, on all five collections"], y=-2.6, size=28)
    f.play(FadeIn(fl, shift=UP * 0.1), run_time=0.5)

    # MongoDB next
    f.at(tk, "With MongoDB Search now in the Community Edition", early=0.3)
    rows.stop()
    f.play(FadeOut(VGroup(rows, same, fl)), run_time=0.4)
    f.head(["Next: ", ("MongoDB.", MONGO)], sub="MongoDB Search in the Community Edition")
    mg = engine_card("MongoDB", MONGO, w=3.6, h=1.8, sub="community edition", size=38).move_to([0, -0.2, 0])
    f.play(FadeIn(mg, shift=LEFT * 0.4), run_time=0.6)
    f.at(tk, "a demanding one")
    f.sub(["a demanding test: ", ("its own workloads", MONGO)])

    # the workloads
    f.at(tk, "because the tests here are the workloads")
    f.head(["The workloads ", ("MongoDB is chosen for.", MONGO)])
    f.play(mg.animate.scale(0.6).move_to([0, 1.1, 0]), run_time=0.5)
    items = [("search in an operational store", "Search", icon_search), ("returning documents", "Search with documents", icon_doc),
             ("lookups by key", "Lookup by key", icon_key), ("filtering", "Filters and facets", icon_filter),
             ("writes", "Writes", icon_write), ("how quickly new data becomes searchable", "Freshness", icon_clock)]
    cards = VGroup(*[node(t, MONGO, w=1.95, h=1.45, icon=ic(MONGO, 0.4), size=15) for _, t, ic in items])
    cards.arrange(RIGHT, buff=0.16).move_to([0, -1.2, 0])
    for (phrase, _, _), c in zip(items, cards):
        f.at(tk, phrase)
        ln = Line(mg.get_bottom(), c.card.box.get_top()).set_stroke(MONGO, 1.1, 0.35)
        f.play(FadeIn(c, shift=UP * 0.15), Create(ln), run_time=0.35)

    # the test setup
    f.at(tk, "Both systems ran on the same machine", early=0.4)
    f.clear_stage(run_time=0.4)
    f.head(["Test setup: ", ("the same for both.", AMBER)])
    m = card(4.2, 2.9, GRAY_TEXT).move_to([-4.0, -0.35, 0])
    mt = caps("one machine", size=12, color=GRAY_TEXT, spacing=0.25).move_to(m.box.get_top() + DOWN * 0.35)
    a = engine_card("Vertica", VFTS, w=1.7, h=0.8, size=20).move_to(m.get_center() + LEFT * 0.95 + DOWN * 0.1)
    b = engine_card("MongoDB", MONGO, w=1.7, h=0.8, size=20).move_to(m.get_center() + RIGHT * 0.95 + DOWN * 0.1)
    onet = body("one system at a time", size=15, color=GRAY_TEXT).move_to(m.box.get_bottom() + UP * 0.4)
    f.play(FadeIn(m), FadeIn(mt), FadeIn(a), FadeIn(b), FadeIn(onet), run_time=0.5)
    f.play(Transform(b, faded(b, 0.25)), run_time=0.4)
    f.at(tk, "with the same five collections")
    order = ["enron", "pubmed", "wiki_he", "wiki_ar", "msmarco"]
    vmax = np.log10(DOCS["msmarco"])
    coll = VGroup()
    for i, s in enumerate(order):
        y = 0.9 - i * 0.55
        name = body(NAME[s], size=17).move_to([-1.6, y, 0], aligned_edge=LEFT)
        w = 2.4 * (np.log10(DOCS[s]) - 5) / (vmax - 5) + 0.3
        bar = hbar(1, 1, w, VFTS if s != "msmarco" else TEAL, h=0.2).move_to([1.1, y, 0], aligned_edge=LEFT)
        val = body(f"{DOCS[s]:,} {KIND[s]}", size=15, color=GRAY_TEXT).next_to(bar, RIGHT, buff=0.12)
        coll.add(VGroup(name, bar, val))
    f.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.15) for r in coll], lag_ratio=0.12),
           Transform(a, faded(a, 0.25)), Transform(b, engine_card("MongoDB", MONGO, w=1.7, h=0.8, size=20).move_to(b)),
           run_time=0.9)
    f.at(tk, "from half a million emails")
    f.play(Indicate(coll[0][0], color=VFTS, scale_factor=1.1), run_time=0.5)
    f.at(tk, "nearly nine million web passages")
    f.play(Indicate(coll[4][0], color=TEAL, scale_factor=1.1), run_time=0.5)
    f.at(tk, "the same queries")
    ch = VGroup(chip("same queries", AMBER, 16, "sans"), chip("a native client each", AMBER, 16, "sans"),
                chip("median of 3 rounds", AMBER, 16, "sans")).arrange(RIGHT, buff=0.3).move_to([1.6, -2.3, 0])
    f.play(FadeIn(ch[0], shift=UP * 0.1), run_time=0.3)
    f.at(tk, "a native client for each")
    f.play(FadeIn(ch[1], shift=UP * 0.1), FadeIn(ch[2], shift=UP * 0.1), run_time=0.4)
    f.at(tk, "Result quality was checked first")
    q = VGroup(caps("result quality · MS MARCO · MRR@10", size=11, color=GRAY_TEXT, spacing=0.22),
               rich([("vfts ", VFTS), (f"{MRR['vfts']:.4f}", VFTS), "    ", ("MongoDB Search ", MONGO),
                     (f"{MRR['mongo']:.4f}", MONGO)], size=24, weight=BOLD)).arrange(DOWN, buff=0.15)
    q.move_to([0, -3.25, 0])
    f.play(FadeIn(q, shift=UP * 0.1), run_time=0.5)
    f.at(tk, "effectively identical")
    f.sub(["result quality: ", ("effectively identical", OS)])
