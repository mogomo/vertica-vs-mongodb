"""Take 11 - summary: the read, search, freshness and stored-index tiles (Vertica with vfts), the write, full
build and per-node copy tiles (MongoDB), the workload."""
from kit import *
from facts import BUILD, FETCH, FRESH, GET, J1, J3, J4_QPS, MRR, QPS, SETS, SIZE, WRITES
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
    f.head(["Read and search: ", ("Vertica with vfts.", VFTS)], sub="vfts / MongoDB · higher means vfts is faster")
    blue = [("Full-text search", rng(QPS["vfts"], QPS["mongo"]), "queries per second"),
            ("Search with documents", rng(FETCH["vfts"], FETCH["mongo"]), "requests per second"),
            ("Lookup by key", rng(GET["direct"], GET["mongo"]), "reads per second, as of the last refresh"),
            ("Filter: on legal hold", f"{J3['vfts'] / J3['mongo']:.1f}×", "Enron, queries per second"),
            ("Facet per custodian", f"{J4_QPS['vfts'] / J4_QPS['mongo']:.0f}×", "MS MARCO, queries per second"),
            ("Add an attribute", f"{J1['mongo'] / J1['vfts']:.0f}×", "Enron, time"),
            ("Freshness", f"{FRESH['mongo'] / FRESH['vfts']:.0f}×", "write until searchable"),
            ("Stored index", "smaller", f"{pct_range(SIZE['tables'], SIZE['mongo'])} of MongoDB Search")]
    tiles = VGroup(*[tile(t, v, VFTS, w=3.45, h=1.3, sub=s) for t, v, s in blue]).arrange_in_grid(rows=2, cols=4, buff=(0.25, 0.25))
    tiles.move_to([0, 0.4, 0])
    f.at(tk, "Vertica with V-F-T-S was faster than MongoDB")
    f.play(LaggedStart(*[FadeIn(t, scale=1.08) for t in tiles[:6]], lag_ratio=0.12), run_time=1.2, rate_func=EASE_OUT)
    f.at(tk, "typically by a factor of three to five")
    f.play(*[Indicate(t[1][1], color=AMBER, scale_factor=1.12) for t in tiles[:3]], run_time=0.7)
    f.at(tk, "by much more on faceting and on adding attributes")
    f.play(*[Indicate(t[1][1], color=AMBER, scale_factor=1.15) for t in tiles[4:6]], run_time=0.7)
    f.at(tk, "while returning the same search results")
    same = VGroup(check(0.22), rich(["same search results · MRR@10 ", (f"{MRR['vfts']:.4f}", VFTS), " and ",
                                    (f"{MRR['mongo']:.4f}", MONGO)], size=18, weight=NORMAL, color=GRAY_TEXT)
                  ).arrange(RIGHT, buff=0.2).move_to([0, -1.32, 0])
    f.play(FadeIn(same, shift=UP * 0.1), run_time=0.45)
    f.at(tk, "made new documents searchable")
    f.play(FadeIn(tiles[6], scale=1.08), run_time=0.5)
    f.at(tk, "stored the smaller index")
    f.play(FadeIn(tiles[7], scale=1.08), run_time=0.5)

    f.at(tk, "MongoDB remains the stronger choice")
    rose = [("Single-document writes", f"{WRITES['mongo']['enron'] / WRITES['vfts']['enron']:.1f}–"
             f"{WRITES['mongo']['msmarco'] / WRITES['vfts']['msmarco']:.1f}×", "inserts per second"),
            ("Full index build", build_range(), "time, with the merge into one segment"),
            ("Search copy per node", "smaller", "than the vfts node cache")]
    rt = VGroup(*[tile(t, v, MONGO, w=3.9, h=1.3, sub=s) for t, v, s in rose]).arrange(RIGHT, buff=0.3).move_to([0, -2.6, 0])
    rl = caps("MongoDB / vfts", size=10, color=MONGO, spacing=0.22).next_to(rt, UP, buff=0.12).align_to(rt, LEFT)
    f.play(FadeIn(rl), LaggedStart(*[FadeIn(t, scale=1.08) for t in rt], lag_ratio=0.15), run_time=0.9)
    f.at(tk, "As always, the right choice depends on the workload")
    f.head(["The right choice ", ("depends on the workload.", AMBER)])
