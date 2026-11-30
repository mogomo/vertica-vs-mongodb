"""Take 12 - summary: the read, search, freshness and stored-index tiles (Vertica with vfts), the write, full
build and per-node copy tiles (MongoDB), the workload."""
from kit import *
from facts import BUILD, FETCH, FRESH, GET, J1, J3, J4_QPS, MEM, MRR, QPS, SETS, SIZE, WRITES080
from scenes.common import tile


def rng(d1, d2):
    r = [d1[s] / d2[s] for s in d2 if s in d1]
    return f"{min(r):.1f}–{max(r):.1f}×"


def build_range():
    r = [BUILD["vfts"][s] / BUILD["mongo"][s] for s in BUILD["mongo"]]
    return f"{min(r):.2f}–{max(r):.1f}×"


def pct_range(a, b):
    r = [100 * a[s] / b[s] for s in SETS]
    return f"{min(r):.0f}–{max(r):.0f}%"


def build(f, tk):
    f.head(["Read, search and write: ", ("Vertica with vfts.", VFTS)], sub="vfts / MongoDB · higher means vfts is faster")
    w = [v / m for v, m in WRITES080.values()]
    mm = MEM[("msmarco", 10)]
    blue = [("Full-text search", rng(QPS["vfts"], QPS["mongo"]), "queries per second"),
            ("Search with documents", rng(FETCH["vfts"], FETCH["mongo"]), "requests per second"),
            ("Lookup by key", rng(GET["direct"], GET["mongo"]), "reads per second"),
            ("Filter: on legal hold", f"{J3['vfts'] / J3['mongo']:.1f}×", "Enron"),
            ("Facet per custodian", f"{J4_QPS['vfts'] / J4_QPS['mongo']:.0f}×", "MS MARCO"),
            ("Add an attribute", f"{J1['mongo'] / J1['vfts']:.0f}×", "Enron, time"),
            ("Freshness", f"{FRESH['mongo'] / FRESH['vfts']:.0f}×", "write until searchable"),
            ("Stored index", "smaller", f"{pct_range(SIZE['tables'], SIZE['mongo'])} of MongoDB's"),
            ("A tenth of the memory", f"{mm['vfts'] / mm['mongo']:.0f}×", "MS MARCO; Enron: MongoDB did not finish"),
            ("Writes (vfts 0.8)", f"{min(w):.1f}–{max(w):.1f}×", "documents per second")]
    tiles = VGroup(*[tile(t, v, VFTS, w=2.6, h=1.25, sub=s) for t, v, s in blue]).arrange_in_grid(rows=2, cols=5, buff=(0.18, 0.22))
    tiles.move_to([0, 0.45, 0])
    f.at(tk, "Vertica with VFTS was faster than MongoDB")
    f.play(LaggedStart(*[FadeIn(t, scale=1.08) for t in tiles[:6]], lag_ratio=0.12), run_time=1.2, rate_func=EASE_OUT)
    f.at(tk, "typically by a factor of three to five")
    f.play(*[Indicate(t[1][1], color=AMBER, scale_factor=1.12) for t in tiles[:3]], run_time=0.7)
    f.at(tk, "by much more on faceting and on adding attributes")
    f.play(*[Indicate(t[1][1], color=AMBER, scale_factor=1.15) for t in tiles[4:6]], run_time=0.7)
    f.at(tk, "while returning the same search results")
    same = VGroup(check(0.22), rich(["same search results · MRR@10 ", (f"{MRR['vfts']:.4f}", VFTS), " and ",
                                    (f"{MRR['mongo']:.4f}", MONGO)], size=18, weight=NORMAL, color=GRAY_TEXT)
                  ).arrange(RIGHT, buff=0.2).move_to([0, -1.3, 0])
    f.play(FadeIn(same, shift=UP * 0.1), run_time=0.45)
    f.at(tk, "made new documents searchable")
    f.play(FadeIn(tiles[6], scale=1.08), run_time=0.45)
    f.at(tk, "stored the")
    f.play(FadeIn(tiles[7], scale=1.08), run_time=0.45)
    f.at(tk, "many times faster with a tenth of the memory")
    f.play(FadeIn(tiles[8], scale=1.08), run_time=0.45)
    f.at(tk, "wrote new documents faster than MongoDB")
    f.play(FadeIn(tiles[9], scale=1.08), run_time=0.45)

    f.at(tk, "MongoDB completes a full index build sooner")
    rose = [("Full index build", build_range(), "time, with the merge into one segment"),
            ("Search copy per node", "smaller", "than the vfts node cache")]
    rt = VGroup(*[tile(t, v, MONGO, w=3.9, h=1.2, sub=s) for t, v, s in rose]).arrange(RIGHT, buff=0.3).move_to([0, -2.55, 0])
    rl = caps("MongoDB / vfts", size=10, color=MONGO, spacing=0.22).next_to(rt, UP, buff=0.12).align_to(rt, LEFT)
    f.play(FadeIn(rl), LaggedStart(*[FadeIn(t, scale=1.08) for t in rt], lag_ratio=0.15), run_time=0.9)

    f.at(tk, "These are minimum numbers for Vertica", early=0.3)
    f.clear_stage(run_time=0.4)
    f.head(["Minimum numbers ", ("for Vertica.", VFTS)], sub="what was measured here, and what was not")
    rows = [(icon_nodes(GRAY_TEXT, 0.4), "measured: one machine, Vertica 26.3 on one node"),
            (icon_nodes(VFTS, 0.4), "more nodes, including the new compute-only nodes: more capacity"),
            (icon_db(VFTS, 0.4), "more memory: more of the index in memory"),
            (icon_bolt(AMBER, 0.4), "Vertica 26.4 performance improvements: not included here")]
    g = VGroup()
    for i, t in rows:     # a fixed column for the icons, so every line starts at the same x
        slot = Rectangle(width=0.55, height=0.45).set_stroke(width=0).set_fill(opacity=0)
        i.move_to(slot)
        g.add(VGroup(VGroup(slot, i), body(t, size=22, color=WHITE_SOFT)).arrange(RIGHT, buff=0.25))
    g.arrange(DOWN, buff=0.38, aligned_edge=LEFT)
    g.move_to([0, -0.5, 0])
    f.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.12) for r in g[:1]], lag_ratio=0.2), run_time=0.5)
    f.at(tk, "More nodes")
    f.play(FadeIn(g[1], shift=RIGHT * 0.12), run_time=0.45)
    f.at(tk, "and more memory")
    f.play(FadeIn(g[2], shift=RIGHT * 0.12), run_time=0.45)
    f.at(tk, "Vertica twenty-six point four")
    f.play(FadeIn(g[3], shift=RIGHT * 0.12), run_time=0.45)
    f.at(tk, "As always, the right choice depends on the workload")
    f.head(["The right choice ", ("depends on the workload.", AMBER)])
