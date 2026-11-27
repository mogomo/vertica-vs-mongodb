#!/usr/bin/env python3
"""Same answers: MongoDB Search against vfts (and OpenSearch, which shares its BM25 scale), from the
run files of bench/mongo/translate.py --run and the published run files of the vfts benchmark.

    python3 -I bench/answers.py [--runs ~/vfts/bench/results/runs] [--qrels ~/vfts_data/msmarco/qrels.dev.small.tsv]

Counts: equal, and within 0.1%. Top 10: the same scores at every rank (relative 1e-3: mongot's
statistics differ from Lucene's single segment by about 1e-4) and the same documents above the
10th score. MS MARCO: MRR@10 as vfts's bench/eval.py computes it. Writes results/answers.jsonl.
"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def run(*a):
    return json.loads(subprocess.run([sys.executable, "-I", *a], capture_output=True, text=True, check=True).stdout.splitlines()[-1])


def main():
    runs = pathlib.Path(arg("--runs", str(pathlib.Path.home() / "vfts/bench/results/runs")))
    qrels = arg("--qrels", str(pathlib.Path.home() / "vfts_data/msmarco/qrels.dev.small.tsv"))
    out = ROOT / "results" / "answers.jsonl"
    cmp_ = str(ROOT / "bench" / "compare.py")
    lines = []
    for ds in ("enron", "pubmed", "msmarco", "wiki_he", "wiki_ar"):
        m = ROOT / "out" / f"mongo_{ds}.run"
        if not m.exists():
            continue
        mc = ROOT / "out" / f"mongo_{ds}_count.run"
        if mc.exists():
            c = run(cmp_, "count", str(runs / f"vfts_{ds}_count.run"), str(mc))
            lines.append({"set": ds, "what": "match counts, MongoDB Search vs vfts",
                          "result": f"{c['same_count']} of {c['queries']} equal, {c['within_0.1pct']} within 0.1%"})
        for ref, name in (("vfts", "vfts"), ("os", "OpenSearch")):
            h = run(cmp_, "hits", str(runs / f"{ref}_{ds}.run"), str(m), "--tol", "1e-3")
            lines.append({"set": ds, "what": f"top 10, MongoDB Search vs {name}",
                          "result": f"same scores at every rank {h['same_scores_every_rank']} of {h['queries_with_hits']}, "
                                    f"same documents above the 10th score {h['same_docs_above_10th']}"})
        if ds == "msmarco":
            ev = subprocess.run([sys.executable, "-I", str(pathlib.Path.home() / "vfts/bench/eval.py"), qrels, str(m)],
                                capture_output=True, text=True, check=True).stdout.splitlines()
            mrr = json.loads(ev[-1])["mrr@10"]
            lines.append({"set": ds, "what": "MRR@10 (relevance)", "result": f"MongoDB Search {mrr:.4f}; vfts 0.1815, Elasticsearch 0.1815, OpenSearch 0.1813 (published)"})
        t = ROOT / "out" / f"mongo_text_{ds}_count.run"
        if t.exists():
            c = run(cmp_, "count", str(runs / f"vfts_{ds}_count.run"), str(t))
            unsup = len((ROOT / "out" / f"mongo_text_{ds}_count.run.unsupported").read_text().splitlines())
            lines.append({"set": ds, "what": "MongoDB $text vs vfts",
                          "result": f"{unsup} of {c['queries'] + unsup} queries cannot be written in $text; of the others {c['same_count']} have equal counts"})
    with open(out, "w") as f:
        for l in lines:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")
            print(json.dumps(l, ensure_ascii=False))


if __name__ == "__main__":
    main()
