"""Take 01 - MongoDB: the document, the key, why it is chosen, MongoDB Search in the Community Edition."""
from kit import *

KEY = "#9CDCFE"
STR = "#CE9178"
NUM = "#B5CEA8"


def json_card(lines, label="document", color=MONGO, w=5.4):
    return code_card(lines, label=label, color=color, w=w, size=19)


def build(f, tk):
    f.head(["MongoDB: ", ("the leading document database.", MONGO)])

    # a document builds field by field
    f.at(tk, "Each record is a JSON-like document")
    doc = json_card([["{"],
                     ["  ", ('"_id"', KEY), ": ", ("42", NUM), ","],
                     ["  ", ('"subject"', KEY), ": ", ('"Indemnity clause"', STR), ","],
                     ["  ", ('"body"', KEY), ": ", ('"The contract includes ..."', STR), ","],
                     ["  ", ('"tags"', KEY), ": [", ('"contract"', STR), ", ", ('"legal"', STR), "]"],
                     ["}"]], w=6.2).move_to([-2.9, -0.35, 0])
    f.play(FadeIn(doc[0]), FadeIn(doc[1]), run_time=0.4)
    f.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.15) for r in doc.rows], lag_ratio=0.18), run_time=1.3)
    f.at(tk, "with a flexible schema")
    doc2 = json_card([["{"],
                      ["  ", ('"_id"', KEY), ": ", ("43", NUM), ","],
                      ["  ", ('"title"', KEY), ": ", ('"Audit notes"', STR), ","],
                      ["  ", ('"author"', KEY), ": { ", ('"team"', KEY), ": ", ('"finance"', STR), " }"],
                      ["}"]], w=5.3).move_to([3.6, -0.35, 0])
    p = pill("Flexible schema", MONGO).next_to(doc2, UP, buff=0.25)
    f.play(FadeIn(doc2, shift=LEFT * 0.2), FadeIn(p), run_time=0.7)

    # the key
    f.at(tk, "the primary access path is the key")
    f.play(FadeOut(VGroup(doc2, p)), doc.animate.scale(0.72).move_to([4.2, -0.5, 0]), run_time=0.6)
    f.head(["Primary access path: ", ("the key.", MONGO)])
    app = node("Application", GRAY_TEXT, w=2.6, h=1.4, icon=icon_nodes(GRAY_TEXT, 0.45)).move_to([-4.6, -0.5, 0])
    db = node("MongoDB", MONGO, w=2.6, h=1.4, icon=icon_db(MONGO, 0.5)).move_to([-0.2, -0.5, 0])
    ln = Line(app.card.box.get_right(), db.card.box.get_left()).set_stroke(GRAY_DIM, 1.4, 0.6)
    f.play(FadeIn(app, shift=RIGHT * 0.2), FadeIn(db), Create(ln), run_time=0.6)
    f.at(tk, "an application writes a document")
    d1 = icon_doc(WHITE_SOFT, 0.38).move_to(ln.get_start())
    f.play(FadeIn(d1, scale=0.5), run_time=0.2)
    f.play(d1.animate.move_to(ln.get_end()), run_time=0.7, rate_func=EASE)
    f.play(FadeOut(d1, scale=0.5), Indicate(db.card, color=MONGO, scale_factor=1.03), run_time=0.4)
    f.at(tk, "reads it back by its identifier")
    k = chip("_id: 42", MONGO, size=17).move_to(ln.get_start() + UP * 0.45)
    f.play(FadeIn(k, scale=0.7), run_time=0.25)
    f.play(k.animate.move_to(ln.get_end() + UP * 0.45 + LEFT * 0.6), run_time=0.55, rate_func=EASE)
    back = doc.copy()
    f.play(FadeOut(k), back.animate.scale(0.35).move_to(app.get_top() + UP * 0.6), run_time=0.7, rate_func=EASE)
    f.at(tk, "typically in well under a millisecond")
    ms = pill("Well under a millisecond", AMBER, size=13).move_to([-2.4, -2.35, 0])
    f.play(FadeIn(ms, shift=UP * 0.1), run_time=0.4)

    # why it is chosen
    f.at(tk, "Fast key-value access", early=0.2)
    f.clear_stage(run_time=0.4)
    f.head(["Why it is so often ", ("the operational store.", MONGO)])
    cards = VGroup(node("Key-value access", MONGO, w=3.5, h=1.8, icon=icon_key(MONGO, 0.55), size=21),
                   node("Single-document writes", MONGO, w=3.5, h=1.8, icon=icon_write(MONGO, 0.5), size=21),
                   node("Flexible schema", MONGO, w=3.5, h=1.8, icon=icon_doc(MONGO, 0.5), size=21)
                   ).arrange(RIGHT, buff=0.5).move_to([0, -0.3, 0])
    f.play(FadeIn(cards[0], shift=UP * 0.2), run_time=0.45)
    f.at(tk, "fast single-document writes")
    f.play(FadeIn(cards[1], shift=UP * 0.2), run_time=0.45)
    f.at(tk, "a schema that follows the application")
    f.play(FadeIn(cards[2], shift=UP * 0.2), run_time=0.45)

    # MongoDB Search, now self-managed
    f.at(tk, "Since version eight point two", early=0.25)
    f.clear_stage(run_time=0.4)
    f.head(["MongoDB Search, now in the ", ("Community Edition.", MONGO)], sub="since MongoDB 8.2 · self-managed")
    mongod = node("mongod", MONGO, w=3.0, h=1.6, icon=icon_db(MONGO, 0.5), sub="the database").move_to([-3.2, -0.3, 0])
    mongot = node("mongot", MONGO, w=3.0, h=1.6, icon=icon_search(MONGO, 0.45), sub="MongoDB Search").move_to([3.2, -0.3, 0])
    f.play(FadeIn(mongod, shift=RIGHT * 0.2), run_time=0.5)
    boxes = VGroup(*[DashedVMobject(RoundedRectangle(corner_radius=0.2, width=3.6, height=2.4).set_stroke(GRAY_TEXT, 1.2),
                                    num_dashes=60).move_to(m.get_center() + DOWN * 0.05) for m in (mongod, mongot)])
    f.at(tk, "the Lucene-based engine")
    luc = caps("Lucene-based", size=12, color=MONGO, spacing=0.25).next_to(boxes[1], UP, buff=0.2)
    f.play(FadeIn(mongot, shift=LEFT * 0.2), FadeIn(luc), run_time=0.6)
    f.at(tk, "It runs as a separate process")
    labels = VGroup(*[caps(t, size=10, color=GRAY_TEXT, spacing=0.22).next_to(b, DOWN, buff=0.15)
                      for t, b in zip(("process 1", "process 2"), boxes)])
    fl = flow_line(mongod.card.box.get_right(), mongot.card.box.get_left(), MONGO, speed=0.7, dots=2)
    grpc = caps("gRPC", size=11, color=MONGO, spacing=0.25).next_to(fl, UP, buff=0.15)
    f.play(Create(boxes), FadeIn(labels), FadeIn(fl), FadeIn(grpc), run_time=0.8)
