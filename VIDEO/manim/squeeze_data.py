"""squeeze_data.py - per-second series of the memory squeeze runs, for take 09 (a dashboard replayed from them).

    python squeeze_data.py        -> data/squeeze.json

Source: the recorded runs (private/story/scene_data/squeeze/<label>_<set>/, gitignored): trace.tsv (one line per
request: end ms since the epoch, ms, run, client, status: 200 or 1 = answered), samples.tsv (every 0.5 s: epoch ms,
cgroup memory, file bytes, major faults, bytes read (cumulative), budget MB), events.tsv (budget steps).
Per second since the run's start: searches answered, MB read from disk, the budget. Nothing is interpolated.
"""
import json
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "private" / "story" / "scene_data" / "squeeze"
RUNS = [("vfts", "vfts-0.7.0"), ("mongo", "mongodb")]


def series(d: Path):
    ev = [l.split("\t") for l in (d / "events.tsv").read_text().splitlines() if l.strip()]
    t0 = float(ev[0][0])
    end = next(float(t) for t, e in ev if e == "end")
    n = int((end - t0) // 1000)
    qps = [0] * n
    for line in open(d / "trace.tsv"):
        f = line.split("\t")
        if len(f) >= 5 and f[4].strip() in ("200", "1"):
            s = int((float(f[0]) - t0) // 1000)
            if 0 <= s < n:
                qps[s] += 1
    read = [None] * n
    budget = [None] * n
    prev = None
    for line in open(d / "samples.tsv"):
        f = line.split()
        t, rb, bud = float(f[0]), int(f[4]), f[5]
        s = int((t - t0) // 1000)
        if prev and 0 <= s < n:
            dt = (t - prev[0]) / 1000
            mb = (rb - prev[1]) / dt / 1e6 if dt > 0 else 0
            read[s] = round(max(read[s] or 0, mb), 1)
        if 0 <= s < n:
            budget[s] = None if bud == "max" else int(bud)
        prev = (t, rb)
    steps = []
    for t, e in ev:
        if e.startswith("budget"):
            _, lvl, mb = e.split()
            steps.append({"t": round((float(t) - t0) / 1000, 1), "level": lvl, "mb": None if mb == "max" else int(mb)})
    return {"seconds": n, "qps": qps, "read_mb_s": read, "budget_mb": budget, "steps": steps}


out = {}
for ds in ("enron", "msmarco"):
    for key, label in RUNS:
        out[f"{key}_{ds}"] = series(SRC / f"{label}_{ds}")
p = Path(__file__).resolve().parent / "data" / "squeeze.json"
p.write_text(json.dumps(out))
for k, v in out.items():
    print(k, v["seconds"], "s, steps", [(s["t"], s["level"]) for s in v["steps"]], "max qps", max(v["qps"]))
