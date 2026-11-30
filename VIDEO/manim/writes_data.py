"""writes_data.py - the recorded writes runs for take 10 (a dashboard replayed from them).

    python writes_data.py        -> data/writes.json

Source: private/story/scene_data/scene_writes/ (private/tools/scene_writes.sh, gitignored): per system
trace.tsv (one line per request: end ms since the epoch, ms, run, client, status: 200 or 1 = answered) and
rows.tsv (every 0.5 s: epoch ms, new documents in the collection / table), events.tsv.
Per 0.5 s since each system's start: documents acknowledged (cumulative) and documents in the collection / table.
"""
import json
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "private" / "story" / "scene_data" / "scene_writes"
STEP = 0.5


def one(sysname: str):
    ev = {e: float(t) for t, e in (l.split("\t", 1) for l in (SRC / "events.tsv").read_text().splitlines() if l.strip())}
    t0 = ev[f"{sysname} start"]
    acks = sorted(float(f[0]) for f in (l.split("\t") for l in open(SRC / sysname / "trace.tsv") if l.strip())
                  if len(f) >= 5 and f[4].strip() in ("200", "1"))
    rows = [(float(a), int(b)) for a, b in (l.split("\t") for l in open(SRC / sysname / "rows.tsv") if l.strip())]
    # MongoDB: no row samples (an insert is in the collection once acknowledged; its search index follows later)
    t_end = max(acks[-1], min(t for t, n in rows if n == rows[-1][1])) if rows else acks[-1]
    n = int((t_end - t0) / 1000 / STEP) + 2
    ack, k = [], 0
    for i in range(n):
        lim = t0 + (i + 1) * STEP * 1000
        while k < len(acks) and acks[k] <= lim:
            k += 1
        ack.append(max(0, k - 1))        # the first request of the file writes nothing (ping, _count)
    tab, j, last = [], 0, 0
    for i in range(n if rows else 0):
        lim = t0 + (i + 1) * STEP * 1000
        while j < len(rows) and rows[j][0] <= lim:
            last = rows[j][1]
            j += 1
        tab.append(last)
    done_ack = next((round((i + 1) * STEP, 1) for i, v in enumerate(ack) if v >= ack[-1]), None)
    done_tab = next((round((i + 1) * STEP, 1) for i, v in enumerate(tab) if v >= 100000), None) if rows else None
    return {"step": STEP, "acked": ack, "in_table": tab, "acked_all_s": done_ack, "in_table_all_s": done_tab}


out = {s: one(s) for s in ("mongo", "vfts")}
p = Path(__file__).resolve().parent / "data" / "writes.json"
p.write_text(json.dumps(out))
for s, v in out.items():
    print(s, "acked all after", v["acked_all_s"], "s; all in the table after", v["in_table_all_s"], "s; points", len(v["acked"]))
