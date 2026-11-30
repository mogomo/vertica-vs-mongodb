"""narration.py - the spoken text of every take, the master of the clock.

Taken from narration_src/script_content.py (the words of Vertica_vs_MongoDB_Narration.docx as recorded).
One recording per scene: VIDEO/AUDIO/voice_<id>.mp3.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "narration_src"))
from script_content import DISCLAIMER, SCENES  # noqa: E402,F401

TAKES = [(f"{int(n):02d}", title, " ".join(paras)) for n, title, _mp3, _on, paras in SCENES]

# the scene label at the bottom left during each take
LABELS = {"01": "01 | MongoDB", "02": "02 | Vertica", "03": "03 | The comparison", "04": "04 | Full-text search",
          "05": "05 | Search with documents", "06": "06 | Lookup by key", "07": "07 | Filters and facets",
          "08": "08 | Freshness", "09": "09 | Less memory", "10": "10 | Writes, build and size",
          "11": "11 | What vfts added", "12": "12 | Summary", "13": "13 | Reproduce"}

# the chapters of the film; a music-only chapter card before the first take of each
CHAPTERS = [("01", "The contenders"), ("03", "The comparison"), ("04", "The results"),
            ("10", "The trade-offs"), ("12", "The verdict")]
