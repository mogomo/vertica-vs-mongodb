"""Cold open, music only: MongoDB and Vertica face each other, the five workloads between them light in
turn; then the landing page: the title on the left, the two systems and the workloads on the right."""
from kit import *

WORK = [("Full-text search", icon_search), ("Search with documents", icon_doc), ("Lookup by key", icon_key),
        ("Filters and facets", icon_filter), ("Writes and freshness", icon_write)]
COLS = [VFTS, VFTS, TEAL, VIOLET, MONGO]
TEXT_X = -6.6           # the title block's left edge


def row(text, icon):
    c = card(3.9, 0.62, GRAY_DIM, radius=0.1)
    ic = icon(GRAY_TEXT, 0.3)
    t = body(text, size=19, color=GRAY_TEXT)
    VGroup(ic, t).arrange(RIGHT, buff=0.22).move_to(c).align_to(c.box, LEFT).shift(RIGHT * 0.3)
    g = VGroup(c, ic, t)
    g.card, g.icon, g.text = c, ic, t
    return g


def build(f, t_end: float):
    mongo = engine_card("MongoDB", MONGO, w=3.1, h=1.7, sub="document database", size=34).move_to([-4.9, 0, 0])
    vert = engine_card("Vertica", VFTS, w=3.1, h=1.7, sub="with vfts", size=34).move_to([4.9, 0, 0])
    rows = VGroup(*[row(t, i) for t, i in WORK]).arrange(DOWN, buff=0.22).move_to([0, -0.1, 0])
    lines = VGroup()
    for r in rows:
        for c, side in ((mongo, RIGHT), (vert, LEFT)):
            a = c.card.box.get_edge_center(side)
            b = r.card.box.get_edge_center(-side)
            lines.add(Line(a, b).set_stroke(GRAY_DIM, 1.1, 0.5))
    f.play(FadeIn(mongo, shift=RIGHT * 0.3), FadeIn(vert, shift=LEFT * 0.3), run_time=0.9, rate_func=EASE_OUT)
    f.play(LaggedStart(*[FadeIn(r, shift=UP * 0.1) for r in rows], lag_ratio=0.12), Create(lines, lag_ratio=0.02),
           run_time=1.0)

    # each workload lights: its row and its two lines take the colour (no moving dots: nothing travels here)
    span = max(0.7, min(1.3, (t_end - f.now() - 6.5) / len(rows)))
    for i, r in enumerate(rows):
        col = COLS[i]
        new_card = card(3.9, 0.62, col, radius=0.1).move_to(r.card)
        ic2 = WORK[i][1](col, 0.3).move_to(r.icon)
        f.play(Transform(r.card, new_card), Transform(r.icon, ic2), r.text.animate.set_color(WHITE_SOFT),
               *[lines[2 * i + k].animate.set_stroke(col, 1.4, 0.8) for k in (0, 1)], run_time=0.35)
        f.wait(max(0.05, span - 0.35))

    # the landing page: the picture moves right (the two systems above the workloads), the title comes in
    # on the left
    pic = VGroup(mongo.copy(), vert.copy(), rows.copy())
    pic[0].move_to([-1.75, 0, 0]); pic[1].move_to([1.75, 0, 0])
    pic[2].next_to(VGroup(pic[0], pic[1]), DOWN, buff=0.5)
    pic.scale(0.8).move_to([3.95, -0.1, 0])
    f.play(Transform(mongo, pic[0]), Transform(vert, pic[1]), Transform(rows, pic[2]), FadeOut(lines),
           run_time=0.8, rate_func=EASE)
    t1 = rich([("Vertica", VFTS), " vs ", ("MongoDB", MONGO)], size=64)
    t2 = bold("Measured on MongoDB's home ground", size=30)
    sub = VGroup(*[body(s, size=20, color=GRAY_TEXT) for s in
                   ("Search, documents and writes", "5 collections · up to 8.8 million documents · one machine")]
                 ).arrange(DOWN, buff=0.1, aligned_edge=LEFT)
    rule = Line(ORIGIN, RIGHT * max(t1.width, t2.width)).set_stroke(color=[VFTS, MONGO], width=3)
    block = VGroup(t1, t2, rule, sub).arrange(DOWN, buff=0.3, aligned_edge=LEFT)
    if block.width > 7.4:
        block.scale_to_fit_width(7.4)
    block.move_to([TEXT_X, 0.0, 0], aligned_edge=LEFT)
    f.play(FadeIn(t1, shift=RIGHT * 0.25), run_time=0.6, rate_func=EASE_OUT)
    f.play(FadeIn(t2, shift=RIGHT * 0.25), run_time=0.5)
    f.play(Create(rule), FadeIn(sub, shift=RIGHT * 0.15), run_time=0.6)
    f.hold_until(t_end - 0.5)
    f.play(FadeOut(block, shift=LEFT * 0.2), FadeOut(VGroup(mongo, vert, rows)), run_time=0.5)
