# The film

"Vertica vs MongoDB, measured on MongoDB's home ground": 13 scenes (version 4.0, about 11 minutes), in the format of the vfts
film (Rocket Software mark, cold open with music only, chapter cards, one recording per scene, the
Rocket Software / Vertica lockup, the closing mark, a silent disclaimer). The look: a clean black ground,
Calibri for every word and number (Consolas only for code), frames drawn with sharp lines and no glow,
one centred headline per beat with its key phrase in colour, the scene label ("04 | Full-text search")
at the bottom left. Dots move along a line only where data really moves (a network, a process boundary)
or to show a rate (the speed rows). The cold open ends on a landing page: the title at the left, the two
systems and the workloads at the right. Freshness, the one result measured round by round, is drawn as a
chart with the results beside it.

| File | What |
|---|---|
| `narration_src/script_content.py` | the source: the spoken text, what is on screen per beat, the visual rules |
| `narration_src/build_docx.py` | builds the two files below from the source (needs python-docx) |
| `Vertica_vs_MongoDB_Narration.docx` | the narration, to read from while recording |
| `narration.md` | the same as Markdown |
| `AUDIO/voice_NN.mp3` | the recorded takes, one per scene (01 to 13) |
| `work/whisper/`, `work/voice_words.json` | when every word is spoken (`manim/words.py`) |
| `manim/narration.py` | the takes, the top-bar label of each, the five chapters |
| `manim/timeline.py` | the clock: the voice is the master; every picture cue is a phrase of a take |
| `manim/audio.py` | the voice at one loudness, the music bed fitted to the film, the mix |
| `manim/film.py` | the picture: opening, chapter cards, the takes, the ending; rendered in parallel parts |
| `manim/scenes/` | one `build(film, take)` per take (`t01_mongodb.py` ... `t12_github.py`), the cold open, chapter card, disclaimer |
| `manim/kit.py`, `manim/style.py` | the look: fonts, colours, scene label, headline, cards, pills, speed rows, icons |
| `manim/facts.py` | every number on screen, copied from `results/summary.md` |
| `manim/squeeze_data.py`, `manim/writes_data.py` | the per-second series of the two live dashboards (take 09: memory taken away while it runs; take 10: 100,000 new emails), from the recorded runs (kept outside the repository) into `manim/data/squeeze.json` and `manim/data/writes.json`; every point is a recorded second or half-second |
| `manim/render.sh` | renders the parts in parallel, joins them, mixes the sound |
| `subtitles/` | the Hebrew subtitles for YouTube: `segments.py` (when each sentence is spoken), `he_text.py` (the Hebrew), `build_srt.py` (the .srt) |
| `previous/` | earlier narrations (v1, v2), the v1 picture code, an unused take |

## Edit the words

Only in `narration_src/script_content.py`, then rebuild the Word file and `narration.md`:

    python narration_src/build_docx.py Vertica_vs_MongoDB_Narration.docx

## Record

Each scene as `AUDIO/voice_01.mp3` ... `AUDIO/voice_12.mp3`.

## Render

With a Python that has manim 0.21, numpy and Pillow; ffmpeg, and whisper.cpp (`whisper-cli`, model
large-v3-turbo) for the word times. This machine's paths go into `manim/local.env` (not in the
repository), one `KEY=value` per line: `PY` (that Python), `WHISPER_MODEL` (the model file) and
`MUSIC_SRC` (the music track).

    cd VIDEO/manim
    python words.py            # word times of the takes -> ../work/voice_words.json
    python audio.py voice      # the takes at -16 LUFS -> output/audio/vNN.wav
    python audio.py music      # the music bed: the track looped at seams that sound alike, as long as the film
    python timeline.py         # print the clock
    ./render.sh draft          # 480p15, about 20 s on 15 cores -> output/draft_Vertica_vs_MongoDB_Measured.mp4
    ./render.sh final          # 1080p60 -> output/Vertica_vs_MongoDB_Measured.mp4
    python audio.py mix --no-music   # the same film with the voice only

The Hebrew subtitles (upload to YouTube as a Hebrew track), after any change to the takes or the clock:

    cd VIDEO/subtitles
    python segments.py > segments_en.json
    python build_srt.py ../manim/output/Vertica_vs_MongoDB_Measured.he.srt

A preview of some takes, or of the opening or the ending:

    ONLY=04,07 python -m manim -ql film.py Film
    ONLY=open python -m manim -ql film.py Film
    ONLY=end python -m manim -ql film.py Film

The music is the track named by `MUSIC_SRC` in `manim/local.env` (not in the repository). It starts with the
opening mark and ends with the closing mark; the disclaimer after it is silent. Under the voice it is
ducked by 12 dB and comes up in the cold open, the chapter cards and the logos.
