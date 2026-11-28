"""Take 09 - writes, build and size: a new document found 32x sooner (and acknowledged sooner by MongoDB),
sustained single-document writes (MongoDB) and Vertica's batch answer, the stored index (vfts smaller) and the
per-node copy, the index build (vfts searchable sooner on 3 of 5; MongoDB with the merge), the optional document
store (reads by key 3-5x, a copy on disk)."""
from kit import *
from facts import (BUILD, BUILD_SEARCHABLE, ENRON_COLLECTION_MB, ENRON_DOCSTORE_MB, FRESH, GET, SETS, SIZE,
                   WRITE_MS1, WRITES)
from scenes.common import Grouped, legend, two_col


def _grow_series(g, k, run_time=0.5):
    """Grow bar k of every collection (the series k of a Grouped chart)."""
    return LaggedStart(*[grow(g.groups[s].bars[k], run_time) for s in SETS], lag_ratio=0.12)


def _show_two(g, run_time=1.5):
    """The names and the first two bars of every collection."""
    return LaggedStart(*[AnimationGroup(FadeIn(g.groups[s].name, shift=RIGHT * 0.1), grow(g.groups[s].bars[0], 0.5),
                                        grow(g.groups[s].bars[1], 0.5)) for s in SETS], lag_ratio=0.15, run_time=run_time)


def build(f, tk):
    # ---- a new document: found sooner, acknowledged sooner ----
    fx_ = FRESH["mongo"] / FRESH["vfts"]
    f.head(["A new document: ", (f"found {fx_:.0f}× sooner.", VFTS)],
           sub="Enron · from the start of a write until a search finds it")
    c1 = card(5.6, 2.6, VFTS).move_to([-3.1, -0.1, 0])
    h1 = caps("searchable · median", size=11, color=VFTS, spacing=0.2).move_to(c1.box.get_top() + DOWN * 0.4)
    f.play(FadeIn(c1), FadeIn(h1), run_time=0.45)
    f.at(tk, "V-F-T-S took twenty-five milliseconds")
    v1 = two_col([("vfts", VFTS, f"{FRESH['vfts']:.0f} ms", WHITE_SOFT),
                  ("MongoDB Search", MONGO, f"{FRESH['mongo']:.0f} ms", GRAY_TEXT)], size=30).move_to(c1.get_center() + DOWN * 0.15)
    f.play(FadeIn(v1, shift=UP * 0.1), run_time=0.5)
    f.at(tk, "thirty-two times longer")
    fac = rich([(f"{fx_:.0f}×", AMBER), " sooner, ", ("vfts", VFTS)], size=22).next_to(c1, DOWN, buff=0.3)
    f.play(FadeIn(fac, shift=UP * 0.08), run_time=0.4)
    f.at(tk, "acknowledges the write itself sooner")
    c2 = card(5.6, 2.6, MONGO).move_to([3.1, -0.1, 0])
    h2 = caps("acknowledged · one client", size=11, color=MONGO, spacing=0.2).move_to(c2.box.get_top() + DOWN * 0.4)
    v2 = two_col([("MongoDB", MONGO, f"{WRITE_MS1['mongo']['enron']:.1f} ms", WHITE_SOFT),
                  ("vfts", VFTS, f"{WRITE_MS1['vfts']['enron']:.1f} ms", GRAY_TEXT)], size=30).move_to(c2.get_center() + DOWN * 0.15)
    f.play(FadeIn(c2), FadeIn(h2), FadeIn(v2, shift=UP * 0.1), run_time=0.6)
    f.at(tk, "both are instant for a person")
    inst = body("both under 0.1 s: instant for a person", size=17, color=GRAY_TEXT).next_to(c2, DOWN, buff=0.3)
    f.play(FadeIn(inst, shift=UP * 0.08), run_time=0.4)

    # ---- sustained single-document writes, and Vertica's answer: batches ----
    f.at(tk, "Under sustained load", early=0.3)
    f.clear_stage(run_time=0.4)
    f.head(["Sustained single-document writes: ", ("MongoDB accepts more.", MONGO)],
           sub="one document per request · 32 clients · documents per second")
    rows = SpeedRows([("MongoDB", "insert · Enron and MS MARCO", WRITES["mongo"]["msmarco"], MONGO,
                       f"{WRITES['mongo']['enron']:,} – {WRITES['mongo']['msmarco']:,}"),
                      ("Vertica · vfts", "HTTP writes, group commit", WRITES["vfts"]["msmarco"], VFTS,
                       f"{WRITES['vfts']['enron']:,} – {WRITES['vfts']['msmarco']:,}")], top=1.0, value_size=28,
                     track=(-1.8, 1.9))
    f.play(rows.show(0), rows.show(1), run_time=0.7)
    f.at(tk, "four to eight times as many")
    lo = WRITES["mongo"]["enron"] / WRITES["vfts"]["enron"]
    hi = WRITES["mongo"]["msmarco"] / WRITES["vfts"]["msmarco"]
    fl = factor_line([(f"{lo:.1f}× to {hi:.1f}×", AMBER), " the inserts per second"], y=-1.75, size=28)
    f.play(FadeIn(fl, shift=UP * 0.1), run_time=0.45)

    f.at(tk, "Vertica is designed to load in batches")
    rows.stop()
    f.play(FadeOut(VGroup(rows, fl)), run_time=0.4)
    f.sub("Vertica is designed to load in batches")
    mg = node("MongoDB", MONGO, w=2.4, h=1.2, icon=icon_db(MONGO, 0.4)).move_to([3.9, 0.6, 0])
    vt = node("Vertica", VFTS, w=2.4, h=1.2, icon=icon_columns(VFTS, 0.4)).move_to([3.9, -1.6, 0])
    f.play(FadeIn(mg), FadeIn(vt), run_time=0.4)
    singles = VGroup(*[icon_doc(MONGO, 0.3) for _ in range(5)]).arrange(RIGHT, buff=0.3).move_to([-2.6, 0.6, 0])
    f.play(LaggedStart(*[FadeIn(d) for d in singles], lag_ratio=0.1), run_time=0.4)
    f.play(LaggedStart(*[d.animate.move_to(mg.card.box.get_left()).set_opacity(0) for d in singles], lag_ratio=0.15),
           run_time=0.9)
    batch = VGroup(*[icon_doc(VFTS, 0.28) for _ in range(12)]).arrange_in_grid(rows=2, cols=6, buff=0.12)
    bbox = card(batch.width + 0.4, batch.height + 0.35, VFTS)
    bl = caps("one commit", size=10, color=VFTS, spacing=0.22).next_to(bbox, DOWN, buff=0.12)
    bg = VGroup(bbox, batch, bl).move_to([-2.6, -1.6, 0])
    batch.move_to(bbox)
    f.play(FadeIn(bg), run_time=0.4)
    f.play(bg.animate.move_to(vt.card.box.get_left() + LEFT * 0.1).scale(0.3).set_opacity(0), run_time=0.8)
    bulk = pill("designed to load in batches", VFTS, size=10).next_to(vt, DOWN, buff=0.2)
    f.play(FadeIn(bulk), run_time=0.3)
    f.at(tk, "is best batched on its way into Vertica")
    adv = rich(["A high-rate stream of single documents: ", ("batch it into Vertica", VFTS)], size=20,
               weight=NORMAL).move_to([-2.2, -3.1, 0])
    f.play(FadeIn(adv, shift=UP * 0.08), run_time=0.4)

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

    # ---- the document store: optional; reads by key 3-5x, a copy on disk ----
    f.at(tk, "The document store is optional", early=0.3)
    f.clear_stage(run_time=0.4)
    f.head(["The document store: ", ("optional.", VFTS)], sub="--docs store | direct | input")
    k1 = card(5.6, 2.6, VFTS).move_to([-3.1, -0.1, 0])
    kh1 = caps("reads by key · 32 clients", size=11, color=VFTS, spacing=0.2).move_to(k1.box.get_top() + DOWN * 0.4)
    lo = min(GET["direct"][s] / GET["mongo"][s] for s in SETS)
    hi = max(GET["direct"][s] / GET["mongo"][s] for s in SETS)
    kv1 = VGroup(num(f"{lo:.1f}× to {hi:.1f}×", size=40, color=WHITE_SOFT),
                 body("vfts direct path against MongoDB", size=16, color=GRAY_TEXT)).arrange(DOWN, buff=0.2)
    kv1.move_to(k1.get_center() + DOWN * 0.15)
    f.at(tk, "reads by key three to almost five times")
    f.play(FadeIn(k1), FadeIn(kh1), FadeIn(kv1, shift=UP * 0.1), run_time=0.6)
    f.at(tk, "at the cost of a copy of the text on disk")
    k2 = card(5.6, 2.6, GRAY_TEXT).move_to([3.1, -0.1, 0])
    kh2 = caps("disk · Enron", size=11, color=GRAY_TEXT, spacing=0.2).move_to(k2.box.get_top() + DOWN * 0.4)
    kv2 = two_col([("vfts document store", VFTS, f"{ENRON_DOCSTORE_MB} MB", WHITE_SOFT),
                   ("MongoDB collection", MONGO, f"{ENRON_COLLECTION_MB} MB", WHITE_SOFT)], size=22).move_to(k2.get_center() + DOWN * 0.15)
    f.play(FadeIn(k2), FadeIn(kh2), FadeIn(kv2, shift=UP * 0.1), run_time=0.6)
