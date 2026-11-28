"""Take 02 - Vertica: the Eon cluster (subclusters of nodes, a depot per node, communal storage); extensible
at the engine level (a UDx inside every node); vfts."""
from kit import *

SHARD = [VIOLET, TEAL, VFTS]          # the three shards of the data, as in communal storage


def depot(shard: str, w: float = 0.92, h: float = 0.8) -> VGroup:
    """A node's depot: a cylinder with the node's shard drawn on it (hidden until the data arrives)."""
    rx, ry = w / 2, 0.11
    top = Ellipse(width=w, height=2 * ry).shift(UP * h / 2)
    left = Line([-rx, h / 2, 0], [-rx, -h / 2, 0])
    right = Line([rx, h / 2, 0], [rx, -h / 2, 0])
    bot = Arc(radius=1, start_angle=PI, angle=PI).stretch(rx, 0, about_point=ORIGIN).stretch(ry, 1, about_point=ORIGIN).shift(DOWN * h / 2)
    shell = VGroup(top, left, right, bot).set_stroke(GRAY_TEXT, 1.5).set_fill(opacity=0)
    lab = caps("depot", size=8.5, color=GRAY_TEXT, spacing=0.2).move_to(UP * (h / 2 - 0.2))
    sh = Sector(radius=0.2, angle=TAU / 3, start_angle=PI / 2).set_fill(shard, 0.9).set_stroke(width=0)
    sh.move_to(DOWN * 0.1)
    sh.set_opacity(0)
    g = VGroup(shell, lab, sh)
    g.shard = sh
    return g


def vnode(i: int, shard: str) -> VGroup:
    c = card(1.55, 2.0, VFTS, radius=0.1)
    t = bold(f"Node {i}", size=17).move_to(c.get_center() + UP * 0.72)
    d = depot(shard).move_to(c.get_center() + DOWN * 0.02)
    g = VGroup(c, t, d)
    g.card, g.depot, g.shard_color = c, d, shard
    return g


def subcluster(title: str, first: int, x: float, y: float = 0.25) -> VGroup:
    nodes = VGroup(*[vnode(first + k, SHARD[k]) for k in range(3)]).arrange(RIGHT, buff=0.2).move_to([x, y, 0])
    frame = DashedVMobject(RoundedRectangle(corner_radius=0.18, width=nodes.width + 0.4, height=nodes.height + 0.36)
                           .set_stroke(GRAY_TEXT, 1.2), num_dashes=80).move_to(nodes)
    lab = caps(title, size=12, color=VFTS, spacing=0.22).next_to(frame, UP, buff=0.14)
    g = VGroup(frame, lab, nodes)
    g.nodes = nodes
    return g


def communal(y: float = -2.4) -> VGroup:
    """Communal storage: a wide bucket holding all three shards."""
    w_top, w_bot, h = 3.4, 2.7, 1.25
    top = Ellipse(width=w_top, height=0.42).set_stroke(VFTS, 1.6).set_fill(BG, 1)
    side = VMobject().set_points_as_corners([[-w_top / 2, 0, 0], [-w_bot / 2, -h, 0]])
    side2 = VMobject().set_points_as_corners([[w_top / 2, 0, 0], [w_bot / 2, -h, 0]])
    bot = Arc(radius=1, start_angle=PI, angle=PI).stretch(w_bot / 2, 0, about_point=ORIGIN).stretch(0.17, 1, about_point=ORIGIN).shift(DOWN * h)
    shell = VGroup(side, side2, bot).set_stroke(VFTS, 1.6)
    pie = VGroup(*[Sector(radius=0.36, angle=TAU / 3, start_angle=PI / 2 + k * TAU / 3).set_fill(SHARD[k], 0.9)
                   .set_stroke(BG, 1.5) for k in range(3)]).move_to([-0.75, -h / 2 - 0.02, 0])
    lab = VGroup(bold("Communal", size=16), bold("storage", size=16)).arrange(DOWN, buff=0.04, aligned_edge=LEFT)
    lab.next_to(pie, RIGHT, buff=0.25)
    g = VGroup(shell, top, pie, lab).shift(UP * y)
    g.top = top
    return g


def build(f, tk):
    f.head(["Vertica: ", ("columnar, massively parallel SQL.", VFTS)])
    prim = subcluster("Primary subcluster", 1, -3.05)
    sec = subcluster("Secondary subcluster", 4, 3.05)
    comm = communal()
    nodes = [*prim.nodes, *sec.nodes]
    xs = np.linspace(-1.35, 1.35, 6)
    arrows = VGroup(*[DoubleArrow(n.card.box.get_bottom(), [x, comm.top.get_y() + 0.05, 0], buff=0.06,
                                  stroke_width=1.6, tip_length=0.12, max_tip_length_to_length_ratio=0.1)
                      .set_color(GRAY_TEXT).set_opacity(0.8) for n, x in zip(nodes, xs)])
    f.play(FadeIn(comm, shift=UP * 0.15), FadeIn(prim, shift=DOWN * 0.15), run_time=0.7)
    f.at(tk, "designed for analytics")
    f.play(FadeIn(sec, shift=DOWN * 0.15), LaggedStart(*[GrowFromCenter(a) for a in arrows], lag_ratio=0.08), run_time=0.8)
    f.at(tk, "large scans")
    ops = VGroup(chip("scans", VFTS, 17, "sans"), chip("joins", VFTS, 17, "sans"), chip("aggregations", VFTS, 17, "sans")
                 ).arrange(DOWN, buff=0.18, aligned_edge=LEFT).move_to([-5.3, -2.4, 0], aligned_edge=LEFT)
    f.play(FadeIn(ops[0], shift=RIGHT * 0.1), run_time=0.3)
    f.at(tk, "joins")
    f.play(FadeIn(ops[1], shift=RIGHT * 0.1), run_time=0.3)
    f.at(tk, "aggregations")
    f.play(FadeIn(ops[2], shift=RIGHT * 0.1), run_time=0.3)
    f.at(tk, "across billions of rows")
    f.sub("billions of rows · spread over many nodes")
    # the data really moves here: each node reads its shard from communal storage into its depot
    f.at(tk, "spread over many nodes")
    dots = VGroup(*[data_dot(n.shard_color, 0.07).move_to(a.get_end()) for n, a in zip(nodes, arrows)])
    f.add(dots)
    f.play(*[d.animate.move_to(a.get_start()) for d, a in zip(dots, arrows)], run_time=0.7, rate_func=EASE)
    f.remove(dots)
    f.play(*[n.depot.shard.animate.set_opacity(0.9) for n in nodes], run_time=0.3)

    # extensible at the engine level
    f.at(tk, "It is also extensible at the engine level")
    f.play(FadeOut(ops), run_time=0.3)
    f.head(["Extensible ", ("at the engine level.", AMBER)])
    udx = node("UDx · C++", AMBER, w=2.5, h=1.05, icon=None, size=19, sub="user-defined extension").move_to([4.6, -2.4, 0])
    f.play(FadeIn(udx, shift=UP * 0.2), run_time=0.5)
    f.at(tk, "run inside the database process")
    pills = VGroup(*[pill("UDx", AMBER, size=9.5).move_to(n.card.get_center() + DOWN * 0.72) for n in nodes])
    f.play(LaggedStart(*[TransformFromCopy(udx.card, p) for p in pills], lag_ratio=0.08), run_time=0.8)
    f.at(tk, "in parallel on every node")
    f.play(LaggedStart(*[Indicate(p, color=AMBER, scale_factor=1.25) for p in pills], lag_ratio=0.1), run_time=0.8)
    f.at(tk, "under the same security model")
    lk = VGroup(icon_lock(OS, 0.34), caps("same security model", size=11, color=OS, spacing=0.25)).arrange(RIGHT, buff=0.15)
    lk.next_to(udx, DOWN, buff=0.3)
    f.play(FadeIn(lk, shift=UP * 0.1), run_time=0.4)

    # vfts
    f.at(tk, "is such an extension", early=0.6)
    f.clear_stage(run_time=0.4)
    f.head([("vfts", VFTS), ": full-text search inside Vertica."])
    v = node("vfts", VFTS, w=3.0, h=1.4, icon=icon_search(VFTS, 0.45), size=28, sub="full-text search").move_to([0, 0.95, 0])
    f.play(FadeIn(v, scale=0.95), run_time=0.5)
    feats = [("BM25 ranking", "BM25", "BM25"), ("phrases", '"indemnity clause"', "phrase"),
             ("proximity", "contract w/5 indemn", "proximity"), ("prefixes", "indemn*", "prefix"),
             ("fuzzy matching", "holmse~", "fuzzy")]
    chips = VGroup()
    for _, code, cap in feats:
        c = chip(code, VFTS, 18)
        chips.add(VGroup(c, caps(cap, size=9.5, color=GRAY_TEXT, spacing=0.22).next_to(c, DOWN, buff=0.12)))
    chips.arrange(RIGHT, buff=0.35).move_to([0, -0.55, 0])
    for (phrase, _, _), c in zip(feats, chips):
        f.at(tk, phrase)
        line = Line(v.card.box.get_bottom(), c[0].get_top()).set_stroke(VFTS, 1.1, 0.4)
        f.play(FadeIn(c, shift=UP * 0.12), Create(line), run_time=0.35)
    f.at(tk, "queried from SQL or over HTTP")
    sql = code_card([[("SELECT", VIOLET), " * ", ("FROM", VIOLET), " (", ("SELECT", VIOLET), " vfts.tsearch(*"],
                     ["  ", ("USING PARAMETERS", VIOLET), " index=", ("'enron'", STR), ","],
                     ["  query=", ("'contract w/5 indemn*'", STR), ", k=10)"],
                     ["  ", ("OVER", VIOLET), "() ", ("FROM", VIOLET), " enron_live) r;"]], label="SQL", color=VFTS, size=14)
    http = code_card([[("POST", AMBER), " /enron/_search"], ["{", ('"query"', KEY), ": ", ('"contract w/5 indemn*"', STR), "}"]],
                     label="HTTP", color=VFTS, size=14)
    VGroup(sql, http).arrange(RIGHT, buff=0.4, aligned_edge=UP).move_to([0, -2.55, 0])
    f.play(FadeIn(sql, shift=UP * 0.15), run_time=0.45)
    f.play(FadeIn(http, shift=UP * 0.15), run_time=0.45)


KEY = "#9CDCFE"
STR = "#CE9178"
