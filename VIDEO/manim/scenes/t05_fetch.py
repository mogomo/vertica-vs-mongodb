"""Take 05 - search results with their documents: the page, MongoDB's pipeline, the vfts document store, the numbers."""
from kit import *
from facts import FETCH, SETS
from scenes.common import Grouped, fx, legend

KEY = "#9CDCFE"
STR = "#CE9178"
SNIPS = ["The contract includes an indemnity clause for the buyer ...",
         "Contracting parties must indemnify the seller against ...",
         "Please review the indemnification language in section 4 ...",
         "Indemnity terms were revised after the contract review ...",
         "The buyer requests a cap on the indemnity under the contract ..."]


def build(f, tk):
    f.head(["Top 10 results, ", ("with their documents.", VFTS)], sub="what a search page needs")
    box = card(6.6, 0.62, VFTS, radius=0.31).move_to([0, 1.3, 0])
    q = mono("contract w/5 indemn*", size=20, color=WHITE_SOFT)
    ic = icon_search(VFTS, 0.28)
    VGroup(ic, q).arrange(RIGHT, buff=0.25).move_to(box).align_to(box.box, LEFT).shift(RIGHT * 0.3)
    f.play(FadeIn(box), FadeIn(ic), AddTextLetterByLetter(q, time_per_char=0.03), run_time=0.8)
    rows = VGroup()
    for i, sn in enumerate(SNIPS):
        n = num(f"{i + 1}", size=17, color=VFTS)
        idt = body(f"id {[48211, 13077, 50934, 7710, 2268][i]}", size=16, color=GRAY_TEXT)
        txt = body(sn, size=16, color=WHITE_SOFT)
        r = VGroup(n, idt, txt)
        n.move_to([-3.3, 0.45 - i * 0.48, 0], aligned_edge=LEFT)
        idt.move_to([-2.9, n.get_y(), 0], aligned_edge=LEFT)
        txt.move_to([-1.45, n.get_y(), 0], aligned_edge=LEFT)
        rows.add(r)
    more = body("...", size=18, color=GRAY_TEXT).move_to([-3.25, 0.45 - 5 * 0.48 + 0.1, 0], aligned_edge=LEFT)
    f.play(LaggedStart(*[FadeIn(VGroup(r[0], r[1]), shift=RIGHT * 0.1) for r in rows], lag_ratio=0.1), FadeIn(more), run_time=0.7)
    f.at(tk, "not only their identifiers")
    f.play(LaggedStart(*[FadeIn(r[2], shift=LEFT * 0.1) for r in rows], lag_ratio=0.12), run_time=0.9)

    f.at(tk, "MongoDB does this in a single aggregation pipeline")
    page = VGroup(box, ic, q, rows, more)
    f.play(page.animate.scale(0.62).move_to([-3.3, -0.3, 0]), run_time=0.5)
    agg = code_card([["db.enron.", ("aggregate", MONGO), "(["],
                     ["  { ", ("$search", MONGO), ": { ", ("text", KEY), ": { ... } } },"],
                     ["  { ", ("$limit", MONGO), ": ", ("10", "#B5CEA8"), " },"],
                     ["  { ", ("$project", MONGO), ": { ", ("body", KEY), ": ", ("1", "#B5CEA8"), " } }"],
                     ["])"]], label="one pipeline", color=MONGO, size=17).move_to([3.3, -0.3, 0])
    f.play(FadeIn(agg, shift=LEFT * 0.2), run_time=0.6)

    # the document store
    f.at(tk, "adds a document store", early=0.6)
    f.clear_stage(run_time=0.4)
    f.head(["vfts 0.6: ", ("a document store.", VFTS)], sub="the text of every document, in identifier order")
    cells = VGroup(*[VGroup(RoundedRectangle(corner_radius=0.05, width=0.82, height=0.62).set_stroke(VFTS, 1.4).set_fill(VFTS, 0.12),
                            num(str(i), size=14, weight=NORMAL)) for i in range(1, 12)])
    for c in cells:
        c[1].move_to(c[0])
    cells.arrange(RIGHT, buff=0.06).move_to([0, 0.75, 0])
    dots = body("...", size=18, color=GRAY_TEXT).next_to(cells, RIGHT, buff=0.15)
    f.play(LaggedStart(*[FadeIn(c, shift=DOWN * 0.15) for c in cells], lag_ratio=0.06), FadeIn(dots), run_time=1.0)
    f.at(tk, "memory-mapped on each node")
    strip = VGroup(cells, dots)
    mm = pill("memory-mapped", VFTS, size=11).next_to(strip, UP, buff=0.2)
    nodes = VGroup(*[node(f"Node {i}", TEAL, w=2.6, h=1.25, icon=icon_columns(TEAL, 0.36)) for i in (1, 2, 3)]
                   ).arrange(RIGHT, buff=0.9).move_to([0, -1.85, 0])
    links = VGroup(*[Line(strip.get_bottom() + DOWN * 0.05, n.card.box.get_top()).set_stroke(VFTS, 1.4, 0.6) for n in nodes])
    copies = VGroup(*[strip.copy().scale(0.24).move_to(n.card.box.get_bottom() + UP * 0.22) for n in nodes])
    f.play(FadeIn(mm), FadeIn(nodes), FadeIn(links), run_time=0.6)
    f.play(LaggedStart(*[TransformFromCopy(strip, c) for c in copies], lag_ratio=0.2), run_time=0.9)

    # the numbers
    f.at(tk, "Returning the top ten results with their documents", early=0.3)
    f.clear_stage(run_time=0.4)
    f.head(["Search and fetch, ", ("32 clients.", VFTS)], sub="the top 10 with their documents · requests per second")
    g = Grouped([("vfts", VFTS), ("mongo", MONGO)], FETCH, lambda v: f"{v:,.0f}",
                factor=lambda s: (fx(FETCH["vfts"][s] / FETCH["mongo"][s]), AMBER), top=1.3)
    lg = legend([("Vertica · vfts with the document store", VFTS), ("MongoDB Search", MONGO)]).move_to([0, -3.3, 0])
    f.play(FadeIn(lg), LaggedStart(*[g.show(s, badge=False, run_time=0.5) for s in SETS], lag_ratio=0.18), run_time=1.6)
    f.at(tk, "one point six to five times faster")
    f.play(LaggedStart(*[FadeIn(b, scale=1.3) for b in g.badges()], lag_ratio=0.12), run_time=0.8)
    f.at(tk, "On the nine-million-passage collection", early=0.2)
    f.play(FadeOut(VGroup(g, lg)), run_time=0.4)
    f.sub("MS MARCO · 8.8 million passages · 32 clients")
    rows = SpeedRows([("Vertica · vfts", "tserve + document store", FETCH["vfts"]["msmarco"], VFTS, f"{FETCH['vfts']['msmarco']:,}"),
                      ("MongoDB Search", "$search + documents", FETCH["mongo"]["msmarco"], MONGO, f"{FETCH['mongo']['msmarco']:,}")],
                     top=1.0)
    f.play(rows.show(0), run_time=0.6)
    f.at(tk, "against fewer than seven hundred")
    f.play(rows.show(1), run_time=0.6)
    fl = factor_line([("5.1×", AMBER), " the requests per second"], y=-1.8)
    f.play(FadeIn(fl, shift=UP * 0.1), run_time=0.45)
