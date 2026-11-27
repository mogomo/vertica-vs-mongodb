#!/usr/bin/env python3
"""The build time of each $text index, from MongoDB's own log (the last build per collection:
"Index build: starting" to "Index build: done building"), and the index sizes.

    python3 -I bench/mongo/text_times.py [~/mongo_bench/logs/mongod.log]

Appends to results/mongo_load.jsonl (step text_index_log).
"""
import datetime
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common  # noqa: E402


def ts(d):
    return datetime.datetime.fromisoformat(d["t"]["$date"])


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else str(common.HOME / "logs" / "mongod.log")
    start, done, ns_of = {}, {}, {}
    for line in open(path, encoding="utf-8", errors="replace"):
        if '"Index build: ' not in line:
            continue
        d = json.loads(line)
        a = d.get("attr", {})
        u = ((a.get("buildUUID") or {}).get("uuid") or {}).get("$uuid")
        if d["msg"] == "Index build: starting" and "body_text" in json.dumps(a.get("indexes", a)):
            start[u] = ts(d)
            ns_of[u] = a.get("namespace")
        elif d["msg"] == "Index build: done building" and u in start:
            done[u] = ts(d)
    last = {}
    for u, t in done.items():
        last[ns_of[u]] = (t - start[u]).total_seconds()
    db = common.client()[common.DB]
    res = pathlib.Path(__file__).resolve().parents[2] / "results" / "mongo_load.jsonl"
    for ns, secs in sorted(last.items()):
        name = ns.split(".", 1)[1]
        st = db.command("collStats", name)
        common.emit(res, {"set": name, "step": "text_index_log", "secs": round(secs, 1),
                          "text_index_mb": round(st["indexSizes"].get("body_text", 0) / 2**20, 1)})


if __name__ == "__main__":
    main()
