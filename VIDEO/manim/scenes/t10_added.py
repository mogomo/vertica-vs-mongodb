"""Take 10 - what vfts 0.6 added: four components, each a card with its one line of syntax."""
from kit import *

STR = "#CE9178"


def comp(n, title, lines, color, label):
    c = card(6.2, 2.15, color)
    nb = num(f"0{n}", size=14, color=color)
    t = bold(title, size=22)
    hd = VGroup(nb, t).arrange(RIGHT, buff=0.25).move_to(c.box.get_corner(UL) + RIGHT * 0.3 + DOWN * 0.38, aligned_edge=LEFT)
    code = code_card(lines, label=label, color=color, size=15, w=5.6)
    code.move_to(c.get_center() + DOWN * 0.3)
    g = VGroup(c, hd, code)
    g.card, g.code = c, code
    return g


def build(f, tk):
    f.head(["vfts 0.6: ", ("four new components.", VFTS)], sub="added for this comparison")
    a = comp(1, "Document store", [[("CALL", VIOLET), " vfts.refresh_docs(", ("'notes'", STR), ");"]], VFTS, "one procedure call")
    b = comp(2, "Serving documents", [["--docs ", ("store", VFTS), " | ", ("direct", TEAL), " | ", ("input", VIOLET)]], TEAL, "three ways")
    c = comp(3, "HTTP writes", [[("POST", AMBER), " /notes/_doc   ", ("# group commit", GRAY_TEXT)]], AMBER, "writes")
    d = comp(4, "Term expansion", [["vfts_cli terms <cache> enron prefix ", ("indemn", STR)]], VIOLET, "command line")
    grid = VGroup(VGroup(a, b).arrange(RIGHT, buff=0.35), VGroup(c, d).arrange(RIGHT, buff=0.35)).arrange(DOWN, buff=0.3)
    grid.move_to([0, -0.6, 0])
    f.at(tk, "A document store")
    f.play(FadeIn(a, shift=UP * 0.15), run_time=0.5)
    f.at(tk, "Three ways of serving documents")
    f.play(FadeIn(b, shift=UP * 0.15), run_time=0.5)
    line = b.code.rows[0]
    words = {"store": "from the store through the search session", "direct": "directly from the HTTP front end",
             "input": "from the table itself"}
    full = "--docs store | direct | input"
    subs = line.submobjects

    def glyphs(word):
        i = full.index(word)
        if len(subs) == len(full):
            return VGroup(*subs[i:i + len(word)])
        k = len(full[:i].replace(" ", ""))
        return VGroup(*subs[k:k + len(word)])
    for w, phrase in words.items():
        f.at(tk, phrase)
        f.play(Indicate(glyphs(w), scale_factor=1.25), run_time=0.5)
    f.at(tk, "which applies row access policies")
    rap = pill("row access policies", VIOLET, size=9.5).move_to(b.code.card.box.get_corner(UR) + LEFT * 0.2 + DOWN * 0.28, aligned_edge=RIGHT)
    f.play(FadeIn(rap), run_time=0.3)
    f.at(tk, "HTTP writes with group commit")
    f.play(FadeIn(c, shift=UP * 0.15), run_time=0.5)
    f.at(tk, "a command-line tool")
    f.play(FadeIn(d, shift=UP * 0.15), run_time=0.5)
    f.at(tk, "identical query expansions")
    same = pill("same expansions in both systems", VIOLET, size=9.5).move_to(d.code.card.box.get_corner(UR) + LEFT * 0.2 + DOWN * 0.28, aligned_edge=RIGHT)
    f.play(FadeIn(same), run_time=0.35)
    f.at(tk, "Each is documented in the repository")
    doc = VGroup(icon_doc(OS, 0.32), body("Each documented with its syntax and a complete example", size=18, color=GRAY_TEXT)
                 ).arrange(RIGHT, buff=0.2).move_to([0, -3.35, 0])
    f.play(FadeIn(doc, shift=UP * 0.1), run_time=0.45)
