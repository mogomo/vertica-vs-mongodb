"""Take 06 - lookup by key: MongoDB's core operation, SQL in a column store, the vfts direct path."""
from kit import *
from facts import GET, GET_MS1

KEY = "#9CDCFE"
NUM = "#B5CEA8"


def build(f, tk):
    f.head(["One document, ", ("by its key.", MONGO)], sub="MongoDB's core operation")
    find = code_card([["db.msmarco.", ("findOne", MONGO), "({ ", ("_id", KEY), ": ", ("42", NUM), " })"]],
                     label="find by _id", color=MONGO, size=22).move_to([0, 0.95, 0])
    f.play(FadeIn(find, shift=UP * 0.15), run_time=0.5)
    lo, hi = min(GET["mongo"].values()), max(GET["mongo"].values())
    f.at(tk, "about a quarter of a million reads per second")
    row = SpeedRows([("MongoDB", "find by _id · 32 clients", hi, MONGO, f"{lo:,} – {hi:,} / s")], top=-0.75,
                    value_size=28, top_speed=0.55, track=(-1.8, 1.8))
    f.play(row.show(0), run_time=0.6)
    f.at(tk, "at twenty-five microseconds each")
    us = VGroup(caps("one client", size=11, color=GRAY_TEXT, spacing=0.22),
                num("0.025 ms", size=30, color=MONGO)).arrange(RIGHT, buff=0.3).move_to([0, -2.3, 0])
    f.play(FadeIn(us, shift=UP * 0.1), run_time=0.45)

    # SQL in a column store
    f.at(tk, "This is not a natural workload for a column store", early=0.3)
    row.stop()
    f.clear_stage(run_time=0.4)
    f.head(["Plain SQL ", ("in a column store.", CORAL)], sub="every column is stored on its own")
    cols = VGroup(*[VGroup(*[RoundedRectangle(corner_radius=0.03, width=0.95, height=0.24).set_stroke(VFTS, 1).set_fill(VFTS, 0.1)
                             for _ in range(9)]).arrange(DOWN, buff=0.05) for _ in range(5)]).arrange(RIGHT, buff=0.35)
    heads = VGroup(*[mono(n, size=14, color=GRAY_TEXT).next_to(c, UP, buff=0.12) for n, c in zip(("doc_id", "title", "body", "url", "custodian"), cols)])
    colg = VGroup(cols, heads).move_to([-2.6, -0.65, 0])
    sql = code_card([[("SELECT", VIOLET), " body"], [("FROM", VIOLET), " msmarco"], [("WHERE", VIOLET), " doc_id = ", ("42", NUM), ";"]],
                    label="SQL", color=VIOLET, size=20).move_to([3.7, 0.3, 0])
    f.play(FadeIn(colg), FadeIn(sql, shift=LEFT * 0.2), run_time=0.6)
    f.at(tk, "a single-row lookup in Vertica")
    hl = SurroundingRectangle(VGroup(*[c[5] for c in cols]), buff=0.06, corner_radius=0.05).set_stroke(CORAL, 2)
    f.play(Create(hl), *[c[5].animate.set_fill(CORAL, 0.6) for c in cols], run_time=0.6)
    f.at(tk, "five to eighteen milliseconds")
    lo_, hi_ = GET_MS1["sql"]
    v = VGroup(caps("one client", size=11, color=GRAY_TEXT, spacing=0.22),
               num(f"{lo_:.1f} – {hi_:.1f} ms", size=34, color=CORAL)).arrange(DOWN, buff=0.15)
    v.next_to(sql, DOWN, buff=0.5)
    f.play(FadeIn(v, shift=UP * 0.1), run_time=0.5)

    # the direct path
    f.at(tk, "addresses this with a direct path", early=0.6)
    f.clear_stage(run_time=0.4)
    f.head(["vfts: ", ("a direct path.", VFTS)], sub="reads by key, outside SQL")
    cl = node("Client", GRAY_TEXT, w=1.9, h=1.0, size=16).move_to([-5.0, 0.55, 0])
    fe = node("HTTP front end", VFTS, w=2.8, h=1.2, icon=icon_bolt(VFTS, 0.34), size=17, sub="vfts").move_to([-1.3, 0.55, 0])
    cells = VGroup(*[RoundedRectangle(corner_radius=0.04, width=0.4, height=0.5).set_stroke(VFTS, 1.2).set_fill(VFTS, 0.12)
                     for _ in range(8)]).arrange(RIGHT, buff=0.04)
    ds = VGroup(card(cells.width + 0.6, 1.2, VFTS), cells)
    cells.move_to(ds[0].get_center() + DOWN * 0.12)
    dsl = caps("document store", size=10, color=VFTS, spacing=0.22).move_to(ds[0].box.get_top() + DOWN * 0.2)
    ds.add(dsl)
    ds.move_to([3.4, 0.55, 0])
    l1 = flow_line(cl.card.box.get_right(), fe.card.box.get_left(), VFTS, speed=1.2, dots=2)
    l2 = flow_line(fe.card.box.get_right(), ds[0].box.get_left(), VFTS, speed=1.2, dots=2)
    f.play(FadeIn(cl), FadeIn(fe), Create(l1[0]), run_time=0.5)
    f.add(*l1[1:])
    f.at(tk, "reads the document store itself")
    f.play(FadeIn(ds, shift=LEFT * 0.2), Create(l2[0]), run_time=0.5)
    f.add(*l2[1:])
    f.at(tk, "as of its last refresh")
    asof = body("as of the last refresh_docs", size=15, color=GRAY_TEXT).next_to(ds, DOWN, buff=0.22)
    f.play(FadeIn(asof, shift=UP * 0.08), run_time=0.35)
    f.at(tk, "only while the user's own Vertica session is open")
    sess = node("Vertica session", OS, w=3.0, h=1.2, icon=icon_lock(OS, 0.36), size=17, sub="the user's own").move_to([-1.3, -1.75, 0])
    chk = DashedLine(fe.card.box.get_bottom(), sess.card.box.get_top(), dash_length=0.08).set_stroke(OS, 1.6, 0.8)
    note = body("reads only while the session is open", size=16, color=GRAY_TEXT).next_to(sess, RIGHT, buff=0.45)
    f.play(FadeIn(sess, shift=UP * 0.15), Create(chk), run_time=0.6)
    f.play(FadeIn(note), run_time=0.3)
    f.at(tk, "keeps Vertica's authorization in place")
    au = pill("Vertica authorization in place", OS, size=11).next_to(sess, DOWN, buff=0.25)
    f.play(FadeIn(au, shift=UP * 0.1), run_time=0.4)

    # the numbers
    f.at(tk, "On that path", early=0.3)
    f.clear_stage(run_time=0.4)
    f.head(["Reads by key, ", ("32 clients.", VFTS)], sub="MS MARCO · 8.8 million passages · reads per second")
    rows = SpeedRows([("Vertica · vfts", "direct path", GET["direct"]["msmarco"], VFTS, f"{GET['direct']['msmarco']:,}"),
                      ("MongoDB", "find by _id", GET["mongo"]["msmarco"], MONGO, f"{GET['mongo']['msmarco']:,}")], top=1.0)
    f.at(tk, "between three quarters of a million")
    f.play(rows.show(0), rows.show(1), run_time=0.7)
    f.at(tk, "at eleven to seventeen microseconds each")
    a, b = GET_MS1["direct"]
    one = rich(["one client:  ", (f"{a:.3f} – {b:.3f} ms", VFTS), "  against  ", ("0.025 ms", MONGO)], size=22, weight=NORMAL,
               color=GRAY_TEXT).move_to([0, -1.55, 0])
    f.play(FadeIn(one, shift=UP * 0.1), run_time=0.45)
    f.at(tk, "three to almost five times")
    lo = min(GET["direct"][s] / GET["mongo"][s] for s in GET["mongo"])
    hi = max(GET["direct"][s] / GET["mongo"][s] for s in GET["mongo"])
    fl = factor_line([(f"{lo:.1f}× to {hi:.1f}×", AMBER), " MongoDB's throughput, five collections"], y=-2.55, size=28)
    f.play(FadeIn(fl, shift=UP * 0.1), run_time=0.45)
