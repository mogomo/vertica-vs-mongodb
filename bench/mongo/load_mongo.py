#!/usr/bin/env python3
"""Load a prepared collection (the docs.dat that Vertica and the search engines loaded) into MongoDB.

    python3 -I bench/mongo/load_mongo.py <set> [--procs 8] [--batch 1000]

One document per record: {_id: doc_id, lang, body}. Unordered insert_many batches from several
processes, default write concern (majority, journaled), default WiredTiger settings (snappy).
Appends the time and the sizes to results/mongo_load.jsonl.
"""
import multiprocessing as mp
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common  # noqa: E402


def arg(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def worker(job):
    path, start, end, name, batch = job
    coll = common.client()[common.DB][name]
    n, docs = 0, []
    for doc_id, lang, body in common.records(path, start, end):
        docs.append({"_id": doc_id, "lang": lang or None, "body": body})
        if len(docs) >= batch:
            coll.insert_many(docs, ordered=False)
            n += len(docs)
            docs = []
    if docs:
        coll.insert_many(docs, ordered=False)
        n += len(docs)
    return n


def main():
    name = sys.argv[1]
    procs, batch = arg("--procs", 8), arg("--batch", 1000)
    path = common.DATA / name / "docs.dat"
    size = os.path.getsize(path)
    db = common.client()[common.DB]
    db.drop_collection(name)
    db.create_collection(name)
    cuts = [size * i // procs for i in range(procs + 1)]
    jobs = [(str(path), cuts[i], cuts[i + 1], name, batch) for i in range(procs)]
    t0 = time.time()
    with mp.Pool(procs) as pool:
        n = sum(pool.map(worker, jobs))
    secs = time.time() - t0
    st = db.command("collStats", name)
    common.emit(pathlib.Path(__file__).resolve().parents[2] / "results" / "mongo_load.jsonl", {
        "set": name, "step": "insert", "docs": n, "secs": round(secs, 1), "procs": procs, "batch": batch,
        "data_mb": round(st["size"] / 2**20, 1), "storage_mb": round(st["storageSize"] / 2**20, 1),
        "id_index_mb": round(st["totalIndexSize"] / 2**20, 1)})


if __name__ == "__main__":
    main()
