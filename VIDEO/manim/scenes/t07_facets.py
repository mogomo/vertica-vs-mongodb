"""Take 07 - filters and facets: the custodian attribute, adding it, a filtered top 10, a facet."""
from kit import *
from facts import J1, J3, J4_MS, J4_QPS


def build(f, tk):
    f.head(["Text with ", ("a structured attribute.", VIOLET)], sub="search applications rarely search text alone")
    # each document with its custodian under it; the columns are as wide as the widest tag, so no two touch
    names = ["custodian 17", "custodian 4", "custodian 88", "custodian 4", "custodian 131", "custodian 52"]
    tags = VGroup(*[pill(n, VIOLET, size=9) for n in names])
    docs = VGroup(*[icon_doc(GRAY_TEXT, 0.5) for _ in names])
    colw = max(t.width for t in tags) + 0.3
    for i, (d, t) in enumerate(zip(docs, tags)):
        x = (i - (len(names) - 1) / 2) * colw
        d.move_to([x, 0.85, 0])
        t.next_to(d, DOWN, buff=0.18).set_x(x)
    f.play(LaggedStart(*[FadeIn(d, shift=UP * 0.1) for d in docs], lag_ratio=0.08), run_time=0.6)
    f.at(tk, "every document was given a custodian")
    f.play(LaggedStart(*[FadeIn(t, shift=UP * 0.1) for t in tags], lag_ratio=0.08), run_time=0.6)
    f.at(tk, "as in a legal review")
    grid = VGroup(*[Dot(radius=0.06, color=GRAY_DIM) for _ in range(150)]).arrange_in_grid(rows=5, cols=30, buff=0.17)
    grid.move_to([0, -1.85, 0])
    hold = [3, 17, 29, 41, 58, 66, 80, 97, 112, 139]
    gl = caps("150 custodians · 10 on legal hold", size=11, color=GRAY_TEXT, spacing=0.22).next_to(grid, DOWN, buff=0.25)
    f.play(FadeIn(grid, lag_ratio=0.005), FadeIn(gl), run_time=0.5)
    f.play(*[grid[i].animate.set_color(AMBER).scale(1.5) for i in hold], run_time=0.35)

    # adding the attribute
    f.at(tk, "In Vertica the attribute is a column", early=0.1)
    f.clear_stage(run_time=0.4)
    f.head(["Adding the attribute: ", ("Enron.", WHITE_SOFT)], sub="517,401 emails · once, for every document")
    lv = caps("Vertica · vfts", size=12, color=VFTS, spacing=0.25).move_to([-3.5, 1.45, 0])
    idx = node("vfts index", VFTS, w=2.3, h=1.4, icon=icon_search(VFTS, 0.4)).move_to([-4.6, 0.1, 0])
    col = node("custodian", VIOLET, w=1.7, h=1.4, icon=icon_columns(VIOLET, 0.4), size=16, sub="a column").move_to([-1.9, 0.1, 0])
    f.play(FadeIn(lv), FadeIn(idx), run_time=0.4)
    f.at(tk, "attaching it to the index")
    j = Line(idx.card.box.get_right(), col.card.box.get_left()).set_stroke(VIOLET, 1.6, 0.8)
    f.play(FadeIn(col, shift=LEFT * 0.3), FadeIn(j), run_time=0.5)
    jt = caps("joined on doc_id", size=9.5, color=VIOLET, spacing=0.2).next_to(VGroup(idx, col), DOWN, buff=0.18)
    f.play(FadeIn(jt), run_time=0.25)
    lm = caps("MongoDB Search", size=12, color=MONGO, spacing=0.25).move_to([3.5, 1.45, 0])
    cells = VGroup(*[icon_doc(MONGO, 0.3) for _ in range(28)]).arrange_in_grid(rows=4, cols=7, buff=0.2).move_to([3.5, 0.1, 0])
    rows = SpeedRows([("Vertica · vfts", "a column joined to the index", J1["vfts"], VFTS, f"{J1['vfts']:.1f} s"),
                      ("MongoDB Search", "rewrite and reindex", J1["mongo"], MONGO, f"{J1['mongo']:.1f} s")],
                     higher=False, top=-1.55, row_h=0.72, gap=0.14, value_size=26, top_speed=1.0)
    f.at(tk, "took half a second")
    f.play(rows.show(0), run_time=0.5)
    f.at(tk, "MongoDB rewrote and reindexed every document")
    f.play(FadeIn(lm), FadeIn(cells), run_time=0.4)
    f.play(LaggedStart(*[Indicate(c, color=AMBER, scale_factor=1.25) for c in cells], lag_ratio=0.04), run_time=1.6)
    f.at(tk, "which took twenty-seven seconds")
    f.play(rows.show(1), run_time=0.5)
    fl = rich([(f"{J1['mongo'] / J1['vfts']:.0f}×", AMBER), " faster to add the attribute"], size=24).move_to([0, -3.35, 0])
    f.play(FadeIn(fl, shift=UP * 0.1), run_time=0.45)

    # filtered top 10
    f.at(tk, "Restricting the top ten to custodians on legal hold", early=0.3)
    rows.stop()
    f.clear_stage(run_time=0.4)
    f.head(["Top 10 among custodians ", ("on legal hold.", AMBER)], sub="Enron · 32 clients · queries per second")
    r2 = SpeedRows([("Vertica · vfts", "search + filter", J3["vfts"], VFTS, f"{J3['vfts']:,}"),
                    ("MongoDB Search", "$search with a filter", J3["mongo"], MONGO, f"{J3['mongo']:,}")], top=1.0)
    f.play(r2.show(0), r2.show(1), run_time=0.7)
    f.at(tk, "four times faster")
    fl2 = factor_line([(f"{J3['vfts'] / J3['mongo']:.1f}×", AMBER), " the queries per second"], y=-1.8)
    f.play(FadeIn(fl2, shift=UP * 0.1), run_time=0.45)

    # the facet
    f.at(tk, "The largest difference was in faceting", early=0.3)
    r2.stop()
    f.clear_stage(run_time=0.4)
    f.head(["Facet: ", ("all matches per custodian.", VIOLET)], sub="MS MARCO · 8.8 million passages")
    rng = np.random.default_rng(3)
    hs = rng.uniform(0.3, 1.0, 24)
    bars = VGroup(*[RoundedRectangle(corner_radius=0.03, width=0.22, height=1.6 * h).set_fill(VIOLET, 0.85).set_stroke(width=0)
                    for h in hs]).arrange(RIGHT, buff=0.08, aligned_edge=DOWN).move_to([0, 0.75, 0])
    base = Line(bars.get_corner(DL) + LEFT * 0.1, bars.get_corner(DR) + RIGHT * 0.1).set_stroke(GRAY_DIM, 1)
    f.at(tk, "counting all matches of a query per custodian")
    f.play(Create(base), LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.04), run_time=1.0)
    r3 = SpeedRows([("Vertica · vfts", "one client", J4_MS["vfts"], VFTS, f"{J4_MS['vfts']:.2f} ms"),
                    ("MongoDB Search", "one client", J4_MS["mongo"], MONGO, f"{J4_MS['mongo']:.2f} ms")],
                   higher=False, top=-0.9, row_h=0.78, gap=0.16, value_size=28, top_speed=1.0)
    f.at(tk, "under one millisecond")
    f.play(r3.show(0), run_time=0.5)
    f.at(tk, "against two hundred and eleven in MongoDB")
    f.play(r3.show(1), run_time=0.5)
    f.at(tk, "a factor of forty-eight")
    fl3 = rich([(f"{J4_QPS['vfts'] / J4_QPS['mongo']:.0f}×", AMBER), " the queries per second with 32 clients",
                (f"   {J4_QPS['vfts']:,} against {J4_QPS['mongo']}", GRAY_TEXT)], size=24).move_to([0, -3.1, 0])
    f.play(FadeIn(fl3, shift=UP * 0.1), run_time=0.45)
