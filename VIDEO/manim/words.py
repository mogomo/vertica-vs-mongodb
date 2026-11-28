"""
words.py - when every word of every take is spoken: work/voice_words.json.

    python words.py            # transcribe the takes that have no transcription yet, then write the file
    python words.py --again    # transcribe every take again

whisper.cpp (whisper-cli, model large-v3-turbo) gives one segment per word (-ml 1 -sow). A word's start
that falls inside a pause (ffmpeg silencedetect, -38 dB, 0.12 s) is moved to the end of the pause, so a
picture cue never comes early after a breath. timeline.py aligns these words to the script.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

def _local_env() -> None:
    """KEY=VALUE lines of local.env (this machine's paths, not in the repository) into the environment."""
    f = Path(__file__).resolve().parent / "local.env"
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


_local_env()


ROOT = Path(__file__).resolve().parent
PROD = ROOT.parent
VOICE = PROD / "AUDIO"
WORK = PROD / "work"
TR = WORK / "whisper"
OUT = WORK / "voice_words.json"
WHISPER = os.environ.get("WHISPER", "whisper-cli")
MODEL = os.environ.get("WHISPER_MODEL", "ggml-large-v3-turbo.bin")   # its path in local.env


def transcribe(mp3: Path, dst: Path) -> None:
    wav = dst.with_suffix(".wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ar", "16000", "-ac", "1", wav], check=True)
    subprocess.run([WHISPER, "-m", MODEL, "-f", wav, "-l", "en", "-ml", "1", "-sow", "-oj", "-of",
                    str(dst.with_suffix("")), "-np"], check=True, capture_output=True)
    wav.unlink()
    d = json.loads(dst.read_text())                 # keep the words only (no local paths)
    dst.write_text(json.dumps({"transcription": d["transcription"]}, indent=1))


def pauses(mp3: Path) -> list[tuple[float, float]]:
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", mp3, "-af", "silencedetect=n=-38dB:d=0.12", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    s = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    e = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    return list(zip(s, e))


def main() -> None:
    TR.mkdir(parents=True, exist_ok=True)
    out = {}
    for mp3 in sorted(VOICE.glob("voice_*.mp3")):
        tid = mp3.stem.split("_")[1]
        js = TR / f"{mp3.stem}.json"
        if "--again" in sys.argv or not js.exists():
            print("  transcribing", mp3.name)
            transcribe(mp3, js)
        segs = json.loads(js.read_text())["transcription"]
        ps = pauses(mp3)
        words = []
        for sg in segs:
            w = sg["text"].strip()
            if not w:
                continue
            s, e = sg["offsets"]["from"] / 1000, sg["offsets"]["to"] / 1000
            for a, b in ps:
                if a - 0.02 <= s < b:
                    s = min(b, e - 0.05)
            words.append({"w": w, "s": round(s, 3), "e": round(e, 3)})
        out[tid] = {"words": words}
        print(f"  voice_{tid}: {len(words)} words, {len(ps)} pauses")
    OUT.write_text(json.dumps(out, indent=1))
    print("  ->", OUT)


if __name__ == "__main__":
    main()
