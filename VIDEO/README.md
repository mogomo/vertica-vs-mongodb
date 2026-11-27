# The film

"Vertica against MongoDB, on MongoDB's home ground": 14 scenes and a closing card, in the style of
the vfts film.

| File | What |
|---|---|
| `narration.md` | the spoken text, one take per scene, with what the picture shows |
| `Vertica_vs_MongoDB_Narration.docx` | the same, to read from while recording |
| `manim/film.py` | the picture: one `sNN()` per scene; numbers from `results/` |
| `manim/style.py`, `manim/assets/` | palette, fonts and logos of the vfts film |
| `AUDIO/voice_NN.mp3` | the recorded takes (01 to 14) |

**Record** each scene of the narration as `AUDIO/voice_01.mp3` ... `AUDIO/voice_14.mp3`.

**Render** (with a Python that has manim 0.21 and ffmpeg):

    cd VIDEO/manim
    python -m manim -ql --disable_caching film.py Film            # draft, 480p15
    python -m manim -qh --fps 60 --disable_caching film.py Film   # final, 1080p60
    ONLY=04,07 python -m manim -ql film.py Film                   # some scenes only

A scene lasts as long as its recording and plays it; a scene without a recording lasts as long as
its words take at 140 words a minute, so a draft can be watched before anything is recorded.
