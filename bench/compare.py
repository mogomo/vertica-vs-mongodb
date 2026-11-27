#!/usr/bin/env python3
"""Compare the answers of two systems, query by query (the criteria of the vfts benchmark).

    python3 -I bench/compare.py hits  <reference.run> <other.run> [--tol 1e-4]
    python3 -I bench/compare.py count <reference_count.run> <other_count.run>

hits: "qid doc_id rank score" lines. Per query: the same scores at every rank (relative tolerance),
and the same documents above the 10th score (ties at the last score may be broken differently).
count: "qid count" lines; equal counts, and within 0.1%.
Prints one JSON line.
"""
import json
import sys
from collections import defaultdict


def hits(path):
    q = defaultdict(list)
    for line in open(path):
        p = line.split()
        if len(p) >= 4:
            q[p[0]].append((int(p[2]), p[1], float(p[3])))
    return {k: sorted(v) for k, v in q.items()}


def counts(path):
    out = {}
    for line in open(path):
        p = line.split()
        if len(p) >= 2:
            out[p[0]] = int(p[1])
    return out


def main():
    kind, a, b = sys.argv[1], sys.argv[2], sys.argv[3]
    tol = float(sys.argv[sys.argv.index("--tol") + 1]) if "--tol" in sys.argv else 1e-4
    if kind == "count":
        ca, cb = counts(a), counts(b)
        qs = sorted(set(ca) & set(cb), key=lambda x: (len(x), x))
        same = [q for q in qs if ca[q] == cb[q]]
        close = [q for q in qs if abs(ca[q] - cb[q]) <= 0.001 * max(ca[q], 1)]
        diff = [(q, ca[q], cb[q]) for q in qs if ca[q] != cb[q]]
        print(json.dumps({"queries": len(qs), "same_count": len(same), "within_0.1pct": len(close),
                          "only_reference": len(set(ca) - set(cb)), "diff": diff[:20]}))
        return
    ha, hb = hits(a), hits(b)
    qs = sorted(set(ha) | set(hb), key=lambda x: (len(x), x))
    both = [q for q in qs if q in ha and q in hb]
    same_scores = same_docs = 0
    diff = []
    for q in both:
        x, y = ha[q], hb[q]
        ok = len(x) == len(y) and all(abs(s1 - s2) <= tol * max(abs(s1), 1e-9) for (_, _, s1), (_, _, s2) in zip(x, y))
        same_scores += ok
        last = min(x[-1][2], y[-1][2]) if x and y else 0
        da = {d for _, d, s in x if s > last * (1 + tol)}
        db = {d for _, d, s in y if s > last * (1 + tol)}
        same_docs += da == db
        if not ok:
            diff.append(q)
    print(json.dumps({"queries_with_hits": len(both), "only_reference": len(set(ha) - set(hb)),
                      "only_other": len(set(hb) - set(ha)), "same_scores_every_rank": same_scores,
                      "same_docs_above_10th": same_docs, "diff": diff[:20]}))


if __name__ == "__main__":
    main()
