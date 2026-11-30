"""Take 13 - reproducing the results: the repository, its QR code, vfts 0.8, the run scripts."""
from kit import *


def build(f, tk):
    qr = qr_code(2.7).move_to([-4.55, -0.35, 0])
    qc = card(3.05, 3.05, VFTS, fill=BG).move_to(qr)
    rl = caps("github", size=11, color=GRAY_TEXT, spacing=0.3).move_to([-2.4, 1.05, 0], aligned_edge=LEFT)
    url = bold(REPO, size=30).next_to(rl, DOWN, buff=0.15, aligned_edge=LEFT)
    f.head(["Reproduce it ", ("on your own hardware.", VFTS)], sub="scripts, raw results and charts, published",
           extra=[FadeIn(qc), FadeIn(qr, scale=0.95), FadeIn(rl), FadeIn(url, shift=RIGHT * 0.15)])
    f.at(tk, "raw results and charts")
    dirs = VGroup(chip("bench/", VFTS, 16), chip("results/", VFTS, 16), chip("results/charts/", VFTS, 16)
                  ).arrange(RIGHT, buff=0.25).next_to(url, DOWN, buff=0.35, aligned_edge=LEFT)
    f.play(LaggedStart(*[FadeIn(d, shift=UP * 0.1) for d in dirs], lag_ratio=0.2), run_time=0.6)
    f.at(tk, "together with V-F-T-S version zero point eight")
    v = VGroup(pill("vfts 0.8", TEAL, size=11), body(VFTS_REPO, size=20, color=GRAY_TEXT)).arrange(RIGHT, buff=0.25)
    v.next_to(dirs, DOWN, buff=0.35, aligned_edge=LEFT)
    f.play(FadeIn(v, shift=RIGHT * 0.1), run_time=0.5)
    f.at(tk, "can be reproduced on your own hardware")
    term = code_card([[("$ ", OS), "bench/vertica/run_vfts.sh"], [("$ ", OS), "bench/mongo/run_throughput.sh"]],
                     label="terminal", color=GRAY_TEXT, size=17, w=6.6)
    term.next_to(v, DOWN, buff=0.4, aligned_edge=LEFT)
    f.play(FadeIn(term.card), FadeIn(term[1]), run_time=0.3)
    for r in term.rows:
        f.play(AddTextLetterByLetter(r, time_per_char=0.025), run_time=0.7)
