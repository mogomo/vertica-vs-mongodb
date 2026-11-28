"""
audio.py - the sound of the film: the voice, the music bed, the final mix.

    python audio.py voice           # voice_<nn>.mp3 -> output/audio/v<nn>.wav (one loudness)
    python audio.py music           # the music bed, as long as the film up to the closing mark
    python audio.py mix [--draft]   # picture + voice + music -> output/<film>.mp4
    python audio.py mix --no-music  # picture + voice only -> output/<film>_no_music.mp4 (same picture, same timing)

The music is 20261128_Lah-teh-tam_good_1.wav (timeline.MUSIC_SRC) from its 0:00 to its own ending. The film is longer, so long
sections of the track are played again: the bed jumps back from a (late) to b (early) at points
that sound alike (spectrogram similarity over 8 s around the seam, aligned to the sample, a 0.6 s
cross-fade), every jump at least 60 s long and every pass at least 25 s before it jumps. The
track's ending lands on the closing Rocket Software mark; the disclaimer after it is silent.
The bed is ducked under the voice and comes up in the music-only parts (cold open, chapter cards,
logos).
"""

from __future__ import annotations

import itertools
import json
import re
import subprocess
import sys

import numpy as np

import timeline as TL
from narration import TAKES

SR = 48000
VOICE_LUFS = -16.0
MUSIC_LUFS = -20.0       # music alone (bumper, cold open, chapter cards)
DUCK = 0.25              # music under the voice (about -12 dB)
FILM_NAME = "Vertica_vs_MongoDB_Measured.mp4"


def run(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def loudness(path) -> float:
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af",
                          "loudnorm=print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(re.search(r'"input_i"\s*:\s*"([-\d.]+)"', err).group(1))


def voice() -> None:
    TL.AUDIO.mkdir(parents=True, exist_ok=True)
    for tid, _, _ in TAKES:  # noqa
        f = TL.VOICE / f"voice_{tid}.mp3"
        g = VOICE_LUFS - loudness(f)
        dst = TL.AUDIO / f"v{tid}.wav"
        run(["ffmpeg", "-v", "error", "-y", "-i", f, "-af",
             f"volume={g:.2f}dB,alimiter=limit=0.95:level=disabled,afade=t=in:d=0.02,"
             "areverse,afade=t=in:d=0.08,areverse,aformat=channel_layouts=stereo", "-ar", SR, dst])
        print(f"  voice_{tid}.mp3  {g:+.2f} dB -> {dst.name}")


def _read(path) -> np.ndarray:
    raw = run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", SR, "-"],
              capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def music() -> None:
    TL.MUSIC_INFO.unlink(missing_ok=True)
    t = TL.build()                                   # nominal clock, no music fit yet
    x = _read(TL.MUSIC_SRC)
    mono = x.mean(axis=1)
    HOP = 2400                                       # 50 ms

    # the end: the track's own ending, where its decay falls below -50 dB
    h = SR // 50
    env = np.sqrt(np.convolve(mono ** 2, np.ones(h) / h, mode="same"))
    loud = np.nonzero(env > 10 ** (-50 / 20))[0]
    end = int(loud[-1]) if len(loud) else len(mono)

    WIN = 4096
    n = (len(mono) - WIN) // HOP
    idx = np.arange(WIN)[None, :] + HOP * np.arange(n)[:, None]
    spec = np.abs(np.fft.rfft(mono[idx] * np.hanning(WIN), axis=1))[:, :600]
    bands = np.add.reduceat(spec, np.unique(np.geomspace(2, 599, 48).astype(int)), axis=1)
    feat = np.log1p(40 * bands)
    feat -= feat.mean(axis=1, keepdims=True)
    feat /= np.linalg.norm(feat, axis=1, keepdims=True) + 1e-9
    W = 160
    B_MIN, A_MAX = 14.0, 156.0                       # after the intro; before the break and the finale (2:38)
    fixed = t["fixed"]                               # film length after the cold open, up to the mark's end
    target_open = lambda total: total - fixed - TL.BUMPER
    cand = []
    for lag in range(int(60 / 0.05), int((A_MAX - B_MIN) / 0.05)):
        sim = (feat[:-lag] * feat[lag:]).sum(axis=1)
        c = np.convolve(sim, np.ones(W) / W, mode="same")
        k0, k1 = int(B_MIN / 0.05), int(A_MAX / 0.05) - lag
        if k1 > k0:
            seg = c[k0:k1].copy()
            for _ in range(3):                       # the best three places for this jump length
                j = int(np.argmax(seg))
                cand.append((float(seg[j]), lag, k0 + j))
                seg[max(0, j - 200):j + 200] = -9
    cand.sort(reverse=True)
    top = []                                         # different seams: other places, other lengths
    for c_ in cand:
        if all(abs(c_[2] - u[2]) > 160 or abs(c_[1] - u[1]) > 160 for u in top):
            top.append(c_)
        if len(top) == 30:
            break
    extra = lambda combo: sum(top[i][1] for i in combo) * 0.05

    def order(combo):
        """An order of the jumps that plays forward: each pass at least 25 s before it jumps again."""
        for perm in itertools.permutations(combo):
            pos, ok = 0.0, True
            for i in perm:
                _, lag, k = top[i]
                a, b = (k + lag) * 0.05, k * 0.05
                if a - pos < 25:
                    ok = False
                    break
                pos = b
            if ok and end / SR - pos >= 25:
                return perm
        return None

    best = None
    for jumps in range(1, 6):                        # fewer, better seams win: the worst seam counts
        for combo in itertools.combinations(range(len(top)), jumps):
            open_ = target_open(end / SR + extra(combo))
            if not TL.OPEN_MIN <= open_ <= TL.OPEN_MAX:
                continue
            score = min(top[i][0] for i in combo) - 0.005 * jumps - 0.002 * abs(open_ - TL.OPEN_NOM)
            if best is not None and score <= best[0]:
                continue
            perm = order(combo)
            if perm:
                best = (score, perm)
    if best is None:
        sys.exit("no set of seams fits the film length")
    seams = []
    for i in best[1]:
        sim_k, lag, k = top[i]
        b, a = k * HOP, (k + lag) * HOP
        r = np.correlate(mono[b - 2400:b + SR + 2400], mono[a:a + SR], mode="valid")
        seams.append((a, b + int(np.argmax(r)) - 2400, sim_k))
    pos = 0
    for a, b, _ in seams:
        assert a - pos > 25 * SR, "seams too close"
        pos = b

    XF = int(0.6 * SR)
    w = (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, XF)))[:, None]
    parts, pos = [], 0
    for a, b, _ in seams:
        parts += [x[pos:a], x[a:a + XF] * (1 - w) + x[b:b + XF] * w]
        pos = b + XF
    parts.append(x[pos:end])
    out = np.concatenate(parts)
    f0 = len(out) - int(0.5 * SR)
    out[f0:] *= np.linspace(1, 0, len(out) - f0)[:, None]

    TL.AUDIO.mkdir(parents=True, exist_ok=True)
    tmp = TL.AUDIO / "music_raw.wav"
    run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", 2, "-ar", SR, "-i", "-",
         "-c:a", "pcm_s16le", tmp], input=out.astype(np.float32).tobytes())
    gain = MUSIC_LUFS - loudness(tmp)
    run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"volume={gain:.2f}dB", "-c:a", "pcm_f32le",
         TL.AUDIO / "music.wav"])
    tmp.unlink()
    length = len(out) / SR
    film, pos, at = [], 0, 0.0
    for a, b, _ in seams:
        at += (a - pos) / SR
        film.append(at)
        pos = b
    info = {"seams": [{"a": a / SR, "b": b / SR, "similarity": s_} for a, b, s_ in seams],
            "passes": len(seams) + 1, "end": end / SR, "length": length,
            "open": target_open(length), "seams_film": film, "gain_db": gain}
    TL.MUSIC_INFO.write_text(json.dumps(info, indent=2))
    for a, b, s_ in seams:
        print(f"  jump back {a / SR:7.2f} -> {b / SR:6.2f} s  ({(a - b) / SR:5.1f} s again)  similarity {s_:.3f}")
    print(f"  track 0:00 -> {end / SR:.2f} s, {len(seams) + 1} passes; music {length:.2f} s; cold open {target_open(length):.2f} s")
    print("  seams at film " + ", ".join(TL.fmt(s_) for s_ in film))


def _duck(t: dict, n: int) -> np.ndarray:
    """Music gain per sample: full alone, ducked under the voice; a pause of more than 3 s between
    two takes (a chapter card) lets the music up again."""
    tt = np.arange(n) / SR
    spans = []
    for tk in t["takes"]:
        a, b = tk["start"] - 0.9, tk["end"] + 0.5
        if spans and a - spans[-1][1] < 3.0:
            spans[-1][1] = b
        else:
            spans.append([a, b])
    g = np.ones(n)
    for a, b in spans:
        down = np.clip((tt - (a - 0.6)) / 1.1, 0, 1)          # 1.1 s down, ends before the first word
        up = np.clip((tt - b) / 1.6, 0, 1)                    # 1.6 s up after the last word
        g = np.minimum(g, 1 - (1 - DUCK) * down * (1 - up))
    return g[:, None]


def mix(draft: bool, music_on: bool = True) -> None:
    t = TL.load()
    if not music_on:
        return mix_voice_only(t)
    m = _read(TL.AUDIO / "music.wav")
    m = (m * _duck(t, len(m))).astype(np.float32)
    duck_wav = TL.AUDIO / "music_ducked.wav"
    run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", 2, "-ar", SR, "-i", "-",
         "-c:a", "pcm_f32le", duck_wav], input=m.tobytes())
    picture = TL.OUT / ("draft_picture.mp4" if draft else "picture.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", picture]
    for tk in t["takes"]:
        cmd += ["-i", TL.AUDIO / f"v{tk['id']}.wav"]
    cmd += ["-i", duck_wav]
    g, labels = [], ""
    for i, tk in enumerate(t["takes"], start=1):
        g.append(f"[{i}:a]adelay={round(tk['start'] * 1000)}:all=1[v{i}]")
        labels += f"[v{i}]"
    n = len(t["takes"])
    g.append(f"{labels}amix=inputs={n}:normalize=0[voice]")
    g.append(f"[voice][{n + 1}:a]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.95:level=disabled,"
             f"apad=whole_dur={t['total']:.3f}[a]")
    out = TL.OUT / (("draft_" if draft else "") + FILM_NAME)
    cmd += ["-filter_complex", ";".join(g), "-map", "0:v", "-map", "[a]", "-t", f"{t['total']:.3f}",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", SR, "-movflags", "+faststart", out]
    run(cmd)
    print("  ->", out)


def mix_voice_only(t: dict) -> None:
    """The same film without the music: the voice takes at their places, silence elsewhere (bumper, cold open,
    chapter cards, logos and the disclaimer stay silent)."""
    pic = TL.OUT / "picture.mp4"
    if not pic.exists():                         # the picture of the finished film (its video stream, copied)
        pic = TL.OUT / FILM_NAME
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", pic]
    for tk in t["takes"]:
        cmd += ["-i", TL.AUDIO / f"v{tk['id']}.wav"]
    g, labels = [], ""
    for i, tk in enumerate(t["takes"], start=1):
        g.append(f"[{i}:a]adelay={round(tk['start'] * 1000)}:all=1[v{i}]")
        labels += f"[v{i}]"
    n = len(t["takes"])
    g.append(f"{labels}amix=inputs={n}:normalize=0,alimiter=limit=0.95:level=disabled,apad=whole_dur={t['total']:.3f}[a]")
    out = TL.OUT / FILM_NAME.replace(".mp4", "_no_music.mp4")
    cmd += ["-filter_complex", ";".join(g), "-map", "0:v", "-map", "[a]", "-t", f"{t['total']:.3f}",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", SR, "-ac", 2, "-movflags", "+faststart", out]
    run(cmd)
    print("  ->", out)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "voice":
        voice()
    elif what == "music":
        music()
    elif what == "mix":
        mix("--draft" in sys.argv, "--no-music" not in sys.argv)
    else:
        sys.exit(__doc__)
