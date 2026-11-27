#!/usr/bin/env python3
"""Search next to other data on MongoDB: the J1-J4 tests of the vfts benchmark (bench/join_test.py).

    python3 -I bench/mongo/join_mongo.py <set> <queries.tsv> [--plain] [--limit 40] [--mode stem]

Every document gets the attribute custodian = doc_id % 150; 10 custodians are on legal hold.
    J1  add it to every document: updateMany with a pipeline $set, until searchable (mongot has
        indexed every changed document: a $searchMeta count over the field equals the collection)
    J2  move 1% of the documents to another custodian (doc_id % 100 = 7), until searchable
    J3  top 10 of a query among the custodians on hold: $search compound must + filter in
    J4  matches per custodian: $searchMeta facet (number facet, one bucket per custodian)
J1 and J2 are timed once; J3 and J4 are written as mongoload requests (out/join_mongo_<set>_j3.req,
_j4.req) and their answers to out/join_mongo_<set>_j3.tsv, _j4.tsv. MongoDB Search keeps no query
cache, so there is one configuration only. Appends to results/mongo_join.jsonl.
"""
import json
import pathlib
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common  # noqa: E402
import translate  # noqa: E402

CUSTODIANS, HOLD = 150, [3, 17, 29, 42, 58, 71, 86, 99, 113, 140]
ROOT = pathlib.Path(__file__).resolve().parents[2]


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def searchable(coll, flt, want, timeout=7200):
    """Seconds until mongot answers a count of documents matching flt (a MongoDB Search operator) equal to want."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        r = list(coll.aggregate([{"$searchMeta": {"index": "vf", **flt, "count": {"type": "total"}}}]))
        if r and r[0]["count"]["total"] == want:
            return time.time() - t0
        time.sleep(0.05)
    raise SystemExit("not searchable in time")


def main():
    name, qpath = sys.argv[1], sys.argv[2]
    plain = "--plain" in sys.argv
    limit = int(arg("--limit", 40))
    mode = arg("--mode", "stem")
    db = common.client()[common.DB]
    coll = db[name]
    n = coll.estimated_document_count()
    res = ROOT / "results" / "mongo_join.jsonl"
    out = ROOT / "out"
    out.mkdir(exist_ok=True)

    if "--skip-updates" not in sys.argv:
        coll.update_many({}, [{"$unset": "custodian"}])
        searchable(coll, {"range": {"path": "custodian", "gte": 0}}, 0)
        # J1: every document
        t0 = time.time()
        coll.update_many({}, [{"$set": {"custodian": {"$mod": ["$_id", CUSTODIANS]}}}])
        write = time.time() - t0
        wait = searchable(coll, {"range": {"path": "custodian", "gte": 0}}, n)
        common.emit(res, {"set": name, "test": "J1", "write_s": round(write, 3), "until_searchable_s": round(write + wait, 3), "docs": n})
        # J2: 1% of the documents to the next custodian
        moved = coll.count_documents({"_id": {"$mod": [100, 7]}})
        on3 = coll.count_documents({"custodian": 3}) - coll.count_documents({"custodian": 3, "_id": {"$mod": [100, 7]}}) + \
            coll.count_documents({"custodian": 2, "_id": {"$mod": [100, 7]}})
        t0 = time.time()
        coll.update_many({"_id": {"$mod": [100, 7]}}, [{"$set": {"custodian": {"$mod": [{"$add": ["$custodian", 1]}, CUSTODIANS]}}}])
        write = time.time() - t0
        wait = searchable(coll, {"equals": {"path": "custodian", "value": 3}}, on3)
        common.emit(res, {"set": name, "test": "J2", "write_s": round(write, 3), "until_searchable_s": round(write + wait, 3), "docs": moved})

    # J3 / J4 requests (the first `limit` queries), translated as in the main benchmark
    qs = [l.rstrip("\n").split("\t", 1) for l in open(qpath, encoding="utf-8") if "\t" in l][:limit]
    tmp = out / f"join_{name}.tsv"
    tmp.write_text("".join(f"{q}\t{t}\n" for q, t in qs), encoding="utf-8")
    tr = translate.SearchTr(mode)
    if plain:
        ops = [{"text": {"query": t, "path": tr.path()}} for _, t in qs]
    else:
        cli = str(pathlib.Path.home() / "vfts/build/tools/vfts_cli")
        cache = next(iter(sorted(pathlib.Path.home().glob("VDB/*_catalog/vfts"))), None)
        tr.expander = translate.vfts_expander(cli, name, str(cache)) if cache else None
        lines = subprocess.run([cli, "explain", str(tmp), "--lang", common.LANG[name]], capture_output=True, text=True, check=True).stdout
        ops = [tr.op(json.loads(l)["tree"]) for l in lines.splitlines()]
    j3 = [{"aggregate": name, "pipeline": [
        {"$search": {"index": "vf", "compound": {"must": [op], "filter": [{"in": {"path": "custodian", "value": HOLD}}]},
                     "returnStoredSource": True}},
        {"$limit": 10}, {"$project": {"_id": 1, "score": {"$meta": "searchScore"}}}], "cursor": {}} for op in ops]
    j4 = [{"aggregate": name, "pipeline": [
        {"$searchMeta": {"index": "vf", "facet": {"operator": op, "facets": {
            "c": {"type": "number", "path": "custodian", "boundaries": list(range(CUSTODIANS + 1))}}}}}], "cursor": {}} for op in ops]
    for tag, reqs in (("j3", j3), ("j4", j4)):
        (out / f"join_mongo_{name}_{tag}.req").write_text(
            "".join(common.DB + "\t" + json.dumps(r, ensure_ascii=False) + "\n" for r in reqs), encoding="utf-8")
    with open(out / f"join_mongo_{name}_j3.tsv", "w") as f:
        for (qid, _), r in zip(qs, j3):
            for rank, d in enumerate(db.command(r)["cursor"]["firstBatch"], 1):
                f.write(f"{qid}\t{d['_id']}\t{rank}\t{d['score']:.7g}\n")
    with open(out / f"join_mongo_{name}_j4.tsv", "w") as f:
        for (qid, _), r in zip(qs, j4):
            b = db.command(r)["cursor"]["firstBatch"][0]["facet"]["c"]["buckets"]
            for x in b:
                if x["count"]:
                    f.write(f"{qid}\t{int(x['_id'])}\t{x['count']}\n")
    print(json.dumps({"set": name, "j3": len(j3), "j4": len(j4)}))


if __name__ == "__main__":
    main()
