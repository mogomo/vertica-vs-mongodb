#!/bin/bash
# render.sh [draft|final] - the picture in parallel parts, joined, then the sound mixed in.
#   draft: 480p15 -> output/draft_picture.mp4 + output/draft_<film>.mp4
#   final: 1080p60 -> output/picture.mp4 + output/<film>.mp4
# Before the first render: python words.py; python audio.py voice; python audio.py music
set -e
cd "$(dirname "$0")"
[ -f local.env ] && set -a && . ./local.env && set +a      # this machine's paths (not in the repository)
PY=${PY:-python3}
MODE=${1:-draft}
if [ "$MODE" = final ]; then Q="-qh --fps 60"; RES=1080p60; PIC=picture.mp4; MIX=""; else Q="-ql"; RES=480p15; PIC=draft_picture.mp4; MIX="--draft"; fi
N=$($PY -c "import film; print(len(film.PARTS))")
mkdir -p output/logs
pids=()
for k in $(seq 1 $N); do
  PART=$k $PY -m manim $Q --disable_caching --media_dir media/part$k -o part$k film.py Film > output/logs/${MODE}_part$k.log 2>&1 &
  pids+=($!)
done
fail=0
for p in "${pids[@]}"; do wait $p || fail=1; done
grep -h "late by" output/logs/${MODE}_part*.log || true
[ $fail = 0 ] || { echo "a part failed: see output/logs"; exit 1; }
: > output/parts.txt
for k in $(seq 1 $N); do echo "file '$PWD/media/part$k/videos/film/$RES/part$k.mp4'" >> output/parts.txt; done
ffmpeg -v error -y -f concat -safe 0 -i output/parts.txt -c copy output/$PIC
$PY audio.py mix $MIX
