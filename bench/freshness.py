#!/usr/bin/env python3
"""Time until a new document is searchable.

    python3 -I bench/freshness.py mongo <set> [--n 20]
    python3 -I bench/freshness.py vfts  <set> [--n 20] [--port 9301]
    [--res results/<file>.jsonl] [--label "<what vfts wrote through>"]

Each round writes one new document with a word of its own and searches for that word until the
document is found. Two times per round: the write (until acknowledged) and from the start of the
write until the first search that finds it.
  mongo: insert (default write concern), then $search (MongoDB Search follows the change stream
         of the collection: eventually consistent) and, in a second series, $text (the built-in
         index is updated in the write itself)
  vfts:  POST /<set>/_doc through vfts_broker (group commit: COPY, which commits), then
         POST /<set>/_search through a vfts_broker in --mode sql --view live (the live view
         reads every committed row)
New documents get ids from 2 * 10^9 up and are removed at the end. Appends to results/freshness.jsonl.
"""
import http.client
import json
import pathlib
import statistics
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "mongo"))
import common  # noqa: E402

BASE = 2 * 10**9
RES = pathlib.Path(__file__).resolve().parents[1] / "results" / "freshness.jsonl"
if "--res" in sys.argv:
    RES = pathlib.Path(sys.argv[sys.argv.index("--res") + 1]).resolve()


def arg(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def summary(system, name, how, writes, seen):
    common.emit(RES, {"system": system, "set": name, "search": how, "rounds": len(seen),
                      "write_ms_median": round(statistics.median(writes), 3), "searchable_ms_median": round(statistics.median(seen), 3),
                      "searchable_ms_max": round(max(seen), 3), "searchable_ms_all": [round(x, 2) for x in seen]})


def mongo(name, n):
    coll = common.client()[common.DB][name]
    coll.delete_many({"_id": {"$gte": BASE}})
    for how in ("search", "text"):
        writes, seen = [], []
        for i in range(n):
            word = f"zqfresh{how}{i}x{int(time.time())}"
            t0 = time.perf_counter()
            coll.insert_one({"_id": BASE + len(writes) + (0 if how == "search" else 10000), "lang": common.LANG[name], "body": f"fresh document {word}"})
            t1 = time.perf_counter()
            while True:
                if how == "search":
                    r = list(coll.aggregate([{"$search": {"index": "vf", "text": {"query": word, "path": {"value": "body", "multi": "exact"}}}},
                                             {"$limit": 1}, {"$project": {"_id": 1}}]))
                else:
                    r = list(coll.find({"$text": {"$search": word}}, {"_id": 1}).limit(1))
                if r:
                    break
            t2 = time.perf_counter()
            writes.append((t1 - t0) * 1e3)
            seen.append((t2 - t0) * 1e3)
            time.sleep(0.2)
        summary("mongodb", name, "$search" if how == "search" else "$text", writes, seen)
    coll.delete_many({"_id": {"$gte": BASE}})


def vfts(name, n, port_w, port_s):
    cw = http.client.HTTPConnection("127.0.0.1", port_w, timeout=60)
    cs = http.client.HTTPConnection("127.0.0.1", port_s, timeout=60)

    def post(c, path, body):
        c.request("POST", path, body=json.dumps(body), headers={"Content-Type": "application/json"})
        r = c.getresponse()
        return r.status, json.loads(r.read())

    writes, seen = [], []
    for i in range(n):
        word = f"zqfresh{i}x{int(time.time())}"
        t0 = time.perf_counter()
        st, out = post(cw, f"/{name}/_doc", {"id": BASE + i, "body": f"fresh document {word}"})
        if st != 200:
            raise SystemExit(f"write failed: {out}")
        t1 = time.perf_counter()
        while True:
            st, out = post(cs, f"/{name}/_search", {"query": word})
            if st == 200 and out.get("hits"):
                break
        t2 = time.perf_counter()
        writes.append((t1 - t0) * 1e3)
        seen.append((t2 - t0) * 1e3)
        time.sleep(0.2)
    summary("vfts", name, arg("--label", "tsearch, live view"), writes, seen)


if __name__ == "__main__":
    system, name = sys.argv[1], sys.argv[2]
    if system == "mongo":
        mongo(name, arg("--n", 20))
    else:
        vfts(name, arg("--n", 20), arg("--port", 9301), arg("--search-port", 9302))
