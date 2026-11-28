"""The last frame: the short disclaimer of the narration file, in silence."""
import textwrap

from kit import *
from narration import DISCLAIMER


def build(f, t_end: float):
    hd = caps("Disclaimer", size=16, color=GRAY_TEXT, spacing=0.3)
    lines = VGroup(*[body(ln, size=24, color=WHITE_SOFT) for ln in textwrap.wrap(DISCLAIMER, 84)]
                   ).arrange(DOWN, buff=0.16, aligned_edge=LEFT)
    g = VGroup(hd, lines).arrange(DOWN, buff=0.4, aligned_edge=LEFT).move_to(ORIGIN)
    f.play(FadeIn(g), run_time=0.5)
    f.hold_until(t_end - 0.6)
    f.play(FadeOut(g), run_time=0.6)
