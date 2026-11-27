#!/usr/bin/env python3
"""Requests for the tests on MongoDB's home ground, the same for MongoDB and for vfts.

    python3 -I bench/hometurf.py <set> [--n 20000] [--writes 20000]

Writes into out/ht/ (mongoload: "bench<TAB>command"; vfts_broker through httpload: "path<TAB>body"):
  ids_<set>.txt              n doc_ids sampled once from the collection (the same for both)
  get_<set>.mongo.req        point read: find {_id} (limit 1)
  get_<set>.vfts.req         point read: POST /<set>/_mget {"ids": [id]}
  write_<set>.mongo.req      new documents: insert, one per request (default write concern)
  write_<set>.vfts.req       new documents: POST /<set>/_doc {"id", "body"}
  fetch requests are made by bench/mongo/translate.py --kind fetch and by adding "fetch": true to
  the vfts search requests (bench/run_hometurf.sh).
New documents get ids from 10^9 up (removed again after the test) and the text of a sampled
document, so that their sizes are those of the collection.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "mongo"))
import common  # noqa: E402

NEW_ID = 10**9


def arg(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def main():
    name = sys.argv[1]
    n, nw = arg("--n", 20000), arg("--writes", 20000)
    out = pathlib.Path(__file__).resolve().parents[1] / "out" / "ht"
    out.mkdir(parents=True, exist_ok=True)
    db = common.client()[common.DB]
    coll = db[name]
    idf = out / f"ids_{name}.txt"
    if not idf.exists():
        ids = [d["_id"] for d in coll.aggregate([{"$match": {"_id": {"$lt": NEW_ID}}}, {"$sample": {"size": n}}, {"$project": {"_id": 1}}])]
        idf.write_text("".join(f"{i}\n" for i in ids))
    ids = [int(l) for l in idf.read_text().split()]
    with open(out / f"get_{name}.mongo.req", "w") as f:
        for i in ids:
            f.write(common.DB + "\t" + json.dumps({"find": name, "filter": {"_id": i}, "limit": 1, "singleBatch": True}) + "\n")
    with open(out / f"get_{name}.vfts.req", "w") as f:
        for i in ids:
            f.write(f"/{name}/_mget\t" + json.dumps({"ids": [i]}) + "\n")
    lang = common.LANG[name]
    with open(out / f"write_{name}.mongo.req", "w", encoding="utf-8") as fm, open(out / f"write_{name}.vfts.req", "w", encoding="utf-8") as fv:
        src = ids[:nw]
        k = 0
        for chunk in range(0, len(src), 1000):
            for d in coll.find({"_id": {"$in": src[chunk:chunk + 1000]}}, {"body": 1}):
                new = NEW_ID + k
                k += 1
                fm.write(common.DB + "\t" + json.dumps({"insert": name, "documents": [{"_id": new, "lang": lang, "body": d["body"]}]},
                                                       ensure_ascii=False) + "\n")
                fv.write(f"/{name}/_doc\t" + json.dumps({"id": new, "body": d["body"]}, ensure_ascii=False) + "\n")
    print(json.dumps({"set": name, "ids": len(ids), "writes": k}))


if __name__ == "__main__":
    main()
