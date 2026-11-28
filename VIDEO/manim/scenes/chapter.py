"""A chapter card, music only: the chapter's name large, the chapters as dots under it."""
from kit import *
from narration import CHAPTERS


def build(f, tid: str, t_end: float):
    idx = [c[0] for c in CHAPTERS].index(tid)
    n = len(CHAPTERS)
    title = bold(CHAPTERS[idx][1], size=68)
    title.set_color_by_gradient(VIOLET, VFTS)
    title.move_to([0, 0.35, 0])
    xs = np.linspace(-0.3 * (n - 1), 0.3 * (n - 1), n)
    dots = VGroup(*[Dot([x, -1.0, 0], radius=0.055 if i != idx else 0.085,
                        color=VFTS if i == idx else (VIOLET if i < idx else GRAY_DIM)) for i, x in enumerate(xs)])
    line = Line([xs[0], -1.0, 0], [xs[-1], -1.0, 0]).set_stroke(GRAY_DIM, 1.2, 0.6)
    f.play(FadeIn(title, shift=UP * 0.2, scale=0.97), FadeIn(line),
           LaggedStart(*[FadeIn(d, scale=0.5) for d in dots], lag_ratio=0.08), run_time=0.8, rate_func=EASE_OUT)
    f.hold_until(t_end - 0.45)
    f.play(FadeOut(VGroup(title, dots, line), shift=UP * 0.1), run_time=0.45)
