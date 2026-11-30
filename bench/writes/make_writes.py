#!/usr/bin/env python3
"""Write requests for bench/writes/run_writes.sh, the same documents for MongoDB and for vfts.

    python3 -I bench/writes/make_writes.py <set>

Reads the 20,000 new documents of bench/hometurf.py (out/ht/write_<set>.mongo.req: texts of
sampled documents, so their sizes are those of the collection) and writes into out/wr/:
  s1_<set>.{mongo,vfts}.req       one document per request (20,000 requests)
  b100_<set>.{mongo,vfts}.req     100 documents per request (2,000 requests, 200,000 documents)
  b1000_<set>.{mongo,vfts}.req    1,000 documents per request (200 requests, 200,000 documents)
MongoDB: the insert command (default write concern; batches unordered, as bench/mongo/load_mongo.py
loads). vfts: POST /<set>/_doc and /<set>/_bulk through vfts_broker. The batches use the 20,000
texts ten times, each time with new doc_ids. doc_ids from 10^9 up (removed after each run).
Every file starts with a request that writes nothing (MongoDB: ping; vfts: _count without a
query, the broker's connection check): the load generators send the first request once per
client to set up the connection, and that must not be a write.
"""
import json
import pathlib
import sys

NEW_ID = 10**9
ROOT = pathlib.Path(__file__).resolve().parents[2]


def main():
    name = sys.argv[1]
    docs, db = [], None
    with open(ROOT / "out" / "ht" / f"write_{name}.mongo.req", encoding="utf-8") as f:
        for line in f:
            db, cmd = line.rstrip("\n").split("\t", 1)
            d = json.loads(cmd)["documents"][0]
            docs.append((d["lang"], d["body"]))
    out = ROOT / "out" / "wr"
    out.mkdir(parents=True, exist_ok=True)
    plans = {"s1": (1, 1), "b100": (100, 10), "b1000": (1000, 10)}    # documents per request, passes over the texts
    for tag, (per, passes) in plans.items():
        with open(out / f"{tag}_{name}.mongo.req", "w", encoding="utf-8") as fm, open(out / f"{tag}_{name}.vfts.req", "w", encoding="utf-8") as fv:
            fm.write(db + "\t" + json.dumps({"ping": 1}) + "\n")
            fv.write(f"/{name}/_count\t{{}}\n")
            k = 0
            batch = []
            for _ in range(passes):
                for lang, body in docs:
                    batch.append((NEW_ID + k, lang, body))
                    k += 1
                    if len(batch) == per:
                        if per == 1:
                            i, lg, b = batch[0]
                            fm.write(db + "\t" + json.dumps({"insert": name, "documents": [{"_id": i, "lang": lg, "body": b}]}, ensure_ascii=False) + "\n")
                            fv.write(f"/{name}/_doc\t" + json.dumps({"id": i, "body": b}, ensure_ascii=False) + "\n")
                        else:
                            fm.write(db + "\t" + json.dumps({"insert": name, "ordered": False,
                                                             "documents": [{"_id": i, "lang": lg, "body": b} for i, lg, b in batch]}, ensure_ascii=False) + "\n")
                            fv.write(f"/{name}/_bulk\t" + json.dumps({"docs": [{"id": i, "body": b} for i, _, b in batch]}, ensure_ascii=False) + "\n")
                        batch = []
        print(json.dumps({"set": name, "file": tag, "documents": k, "per_request": per}))


if __name__ == "__main__":
    main()
