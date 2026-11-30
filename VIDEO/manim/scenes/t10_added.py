"""Take 11 - what vfts added for this comparison: three versions, a column each, every addition with its
one line of syntax."""
from kit import *

STR = "#CE9178"


def column(ver, color, items, x):
    head = VGroup(pill(f"vfts {ver}", color, size=12), ).move_to([x, 1.55, 0])
    cards = VGroup()
    for title, line in items:
        t = bold(title, size=17, color=WHITE_SOFT)
        code = code_card([line], color=color, size=13, w=3.9)
        cards.add(VGroup(t, code).arrange(DOWN, buff=0.12, aligned_edge=LEFT))
    cards.arrange(DOWN, buff=0.28, aligned_edge=LEFT).next_to(head, DOWN, buff=0.3)
    cards.set_x(x)
    g = VGroup(head, cards)
    g.head, g.cards = head, cards
    return g


def build(f, tk):
    f.head(["Three versions, ", ("from this comparison.", VFTS)], sub="each documented with its syntax and a complete example")
    c6 = column("0.6", TEAL, [("Document store", [("CALL", VIOLET), " vfts.refresh_docs(", ("'notes'", STR), ");"]),
                              ("Serving documents", ["--docs ", ("store", VFTS), " | ", ("direct", TEAL), " | ", ("input", VIOLET)]),
                              ("HTTP writes", [("POST", AMBER), " /notes/_doc"])], -4.3)
    c7 = column("0.7", VFTS, [("Less memory", [("# nothing to set", GRAY_TEXT)]),
                              ("A split index", ["split_nodes=", ("'n1,n2,n3'", STR)]),
                              ("Split through HTTP", ["vfts_broker --split ", ("addr:port", STR)])], 0.0)
    c8 = column("0.8", AMBER, [("Writes in batches", [("POST", AMBER), " /notes/_bulk"]),
                               ("Acknowledged from a journal", ["vfts_broker --journal ", ("/var/lib/vfts_journal", STR)])], 4.3)
    f.at(tk, "Version zero point six")
    f.play(FadeIn(c6.head, shift=DOWN * 0.1), LaggedStart(*[FadeIn(c, shift=UP * 0.12) for c in c6.cards], lag_ratio=0.35), run_time=1.2)
    f.at(tk, "Version zero point seven")
    f.play(FadeIn(c7.head, shift=DOWN * 0.1), FadeIn(c7.cards[0], shift=UP * 0.12), run_time=0.6)
    f.at(tk, "can split an index")
    f.play(LaggedStart(*[FadeIn(c, shift=UP * 0.12) for c in c7.cards[1:]], lag_ratio=0.4), run_time=0.8)
    f.at(tk, "Version zero point eight")
    f.play(FadeIn(c8.head, shift=DOWN * 0.1), FadeIn(c8.cards[0], shift=UP * 0.12), run_time=0.6)
    f.at(tk, "a journal that acknowledges a write")
    f.play(FadeIn(c8.cards[1], shift=UP * 0.12), run_time=0.5)
    f.at(tk, "Each is documented in the repository")
    doc = VGroup(icon_doc(OS, 0.32), body("Each documented with its syntax and a complete example", size=18, color=GRAY_TEXT)
                 ).arrange(RIGHT, buff=0.2).move_to([0, -3.35, 0])
    f.play(FadeIn(doc, shift=UP * 0.1), run_time=0.45)
