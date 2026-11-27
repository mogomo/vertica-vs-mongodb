#!/usr/bin/env python3
"""Translate the benchmark's queries into MongoDB requests, and run them once for their answers.

    python3 -I bench/mongo/translate.py <set> <queries.tsv> --kind K [--plain] [--mode stem|exact]
            [--lang en] [--k 10] [--dump FILE] [--min N] [--run FILE] [--cli vfts_cli]

    --kind search      $search (MongoDB Search, mongot): the top k, ids and scores
           fetch       $search: the top k with their documents (the request a search page sends)
           count       $searchMeta: the number of matches
           text        $text (the built-in text index): the top k by textScore, ids and scores
           text_fetch  $text: the top k with their documents
           text_count  $text: the number of matches
    --dump FILE  write mongoload requests ("bench<TAB>command") and stop; --min N repeats the set
                 until there are at least N requests (as the vfts benchmark does for 32 clients)
    --run FILE   run every query once and write "qid<TAB>doc_id<TAB>rank<TAB>score" (counts:
                 "qid<TAB>count"); queries a kind cannot express are written to FILE.unsupported

Queries are parsed by vfts's own parser (vfts_cli explain, as the Elasticsearch / OpenSearch
translation of the vfts benchmark does), so MongoDB gets exactly the query vfts runs.

$search (Lucene): a word is a text query on the stemmed field (body) or the exact one
(body, multi exact); phrases are phrase queries with their slop; w/N and pre/N are span near
queries (slop N - 1, in order for pre/N); prefixes and wildcards are wildcard queries on the exact
field (constant score, as in the engines); fuzzy words are text queries with fuzzy; AND, OR, NOT
are compound must, should, mustNot. Inside a span, a prefix, wildcard or fuzzy word has no span
form in MongoDB Search: it is expanded to the terms vfts expands it to (span or), see expand().

$text: words (OR), "phrases" (AND), -word (NOT): a query that needs anything else (AND of OR
groups, proximity, prefixes, wildcards, fuzzy words) cannot be written, and is reported as such.
"""
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common  # noqa: E402


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


class Unsupported(Exception):
    pass


class SearchTr:
    """vfts query tree -> MongoDB Search operator."""

    def __init__(self, mode, expander=None):
        self.stem = mode == "stem"
        self.expander = expander

    def path(self, exact=False):
        return {"value": "body", "multi": "exact"} if (exact or not self.stem) else "body"

    def span_word(self, w, exact):
        # a word of a span on the exact field (the span has a pattern) in stem mode: the terms of
        # its stem group, so that it matches what the stemmed field would (Elasticsearch did this
        # with field_masking_span, which MongoDB Search does not have)
        if exact and self.stem and self.expander:
            terms = self.expander({"k": "stem", "w": w}) or [w]
            if len(terms) > 1:
                return {"or": {"clauses": [{"term": {"path": self.path(True), "query": x}} for x in terms]}}
        return {"term": {"path": self.path(exact), "query": w}}

    def span(self, t, exact):
        k = t["k"]
        if k == "term":
            return self.span_word(t["w"], exact)
        if k == "phrase":
            return {"near": {"clauses": [self.span_word(w, exact) for w in t["w"] if w],
                             "slop": t["slop"], "inOrder": True}}
        if k in ("prefix", "wildcard", "fuzzy"):
            terms = self.expander(t) if self.expander else []
            if not terms:
                raise Unsupported(f"span with {k} and no expansion")
            return {"or": {"clauses": [{"term": {"path": self.path(True), "query": w}} for w in terms]}}
        if k == "bool":
            return {"or": {"clauses": [self.span(x, exact) for x in t["should"]]}}
        if k == "near":
            return {"near": {"clauses": [self.span(t["a"], exact), self.span(t["b"], exact)],
                             "slop": t["dist"] - 1, "inOrder": t["ordered"]}}
        raise Unsupported(f"not positional: {k}")

    @staticmethod
    def has_pattern(t):
        if t["k"] in ("prefix", "wildcard", "fuzzy"):
            return True
        return any(SearchTr.has_pattern(t[x]) for x in ("a", "b") if x in t) or \
            any(SearchTr.has_pattern(x) for o in ("must", "should", "must_not") for x in t.get(o, []))

    def op(self, t):
        k = t["k"]
        if k == "none":
            return {"exists": {"path": "_no_such_field"}}
        if k == "term":
            return {"text": {"query": t["w"], "path": self.path()}}
        if k == "phrase":
            return {"phrase": {"query": " ".join(w for w in t["w"] if w), "path": self.path(), "slop": t["slop"]}}
        if k == "prefix":
            return {"wildcard": {"query": escape_wild(t["p"]) + "*", "path": self.path(True), "allowAnalyzedField": True}}
        if k == "wildcard":
            return {"wildcard": {"query": t["p"], "path": self.path(True), "allowAnalyzedField": True}}
        if k == "fuzzy":
            return {"text": {"query": t["w"], "path": self.path(True),
                             "fuzzy": {"maxEdits": t["edits"], "prefixLength": 0, "maxExpansions": 1000}}}
        if k == "near":
            # one field per span query: the exact one when a pattern is inside (as for the engines)
            return {"span": self.span(t, exact=self.has_pattern(t))}
        if k == "bool":
            c = {}
            for occ, key in (("must", "must"), ("should", "should"), ("must_not", "mustNot")):
                if t[occ]:
                    c[key] = [self.op(x) for x in t[occ]]
            if c.get("should") and not c.get("must"):
                c["minimumShouldMatch"] = 1
            if c.get("mustNot") and not c.get("must") and not c.get("should"):
                raise Unsupported("only NOT")
            return {"compound": c}
        raise Unsupported(f"cannot translate {k}")


def escape_wild(s):
    return "".join("\\" + ch if ch in "*?\\" else ch for ch in s)


def text_string(t):
    """vfts query tree -> $text search string, or Unsupported."""
    k = t["k"]
    q = lambda w: '"' + w.replace('"', "") + '"'
    if k == "term":
        return t["w"]
    if k == "phrase" and t["slop"] == 0:
        return q(" ".join(w for w in t["w"] if w))
    if k == "bool":
        must, should, nots = t["must"], t["should"], t["must_not"]
        if any(x["k"] not in ("term", "phrase") or (x["k"] == "phrase" and x["slop"]) for x in must + should + nots):
            raise Unsupported("nested or positional operands")
        if must and should:
            raise Unsupported("required and optional words together")
        neg = " ".join("-" + (x["w"] if x["k"] == "term" else q(" ".join(x["w"]))) for x in nots)
        if must:     # AND: every operand as a phrase (phrases in $text are combined with AND)
            pos = " ".join(q(x["w"]) if x["k"] == "term" else q(" ".join(x["w"])) for x in must)
        elif should:  # OR: plain words; a phrase would make the whole query AND
            if any(x["k"] == "phrase" for x in should):
                raise Unsupported("phrase in an OR")
            pos = " ".join(x["w"] for x in should)
        else:
            raise Unsupported("only NOT")
        return (pos + " " + neg).strip()
    raise Unsupported(f"$text has no {k}")


def pipeline(kind, coll, op_or_text, k):
    if kind in ("search", "fetch"):
        p = [{"$search": {"index": "vf", **op_or_text, **({"returnStoredSource": True} if kind == "search" else {})}},
             {"$limit": k}]
        p.append({"$project": {"_id": 1, "score": {"$meta": "searchScore"}}} if kind == "search"
                 else {"$addFields": {"score": {"$meta": "searchScore"}}})
        return {"aggregate": coll, "pipeline": p, "cursor": {}}
    if kind == "count":
        return {"aggregate": coll, "pipeline": [{"$searchMeta": {"index": "vf", **op_or_text, "count": {"type": "total"}}}],
                "cursor": {}}
    m = {"$match": {"$text": {"$search": op_or_text}}}
    if kind == "text_count":
        return {"aggregate": coll, "pipeline": [m, {"$count": "n"}], "cursor": {}}
    p = [m, {"$sort": {"score": {"$meta": "textScore"}}}, {"$limit": k}]
    p.append({"$project": {"_id": 1, "score": {"$meta": "textScore"}}} if kind == "text"
             else {"$addFields": {"score": {"$meta": "textScore"}}})
    return {"aggregate": coll, "pipeline": p, "cursor": {}}


def vfts_expander(cli, set_name, cache_dir):
    """Every term a prefix, wildcard or fuzzy word matches in the index (as the benchmark's vfts and
    Elasticsearch / OpenSearch runs expanded them: all of them), read from vfts's node cache with
    vfts_cli terms; used inside span queries only, where MongoDB Search takes terms only."""
    def expand(t):
        k = t["k"]
        cmd = [cli, "terms", cache_dir, set_name, k, t["w"] if k in ("fuzzy", "stem") else t["p"]]
        if k == "fuzzy":
            cmd += ["--edits", str(t["edits"])]
        out = subprocess.run(cmd, capture_output=True, text=True)
        return [w for w in out.stdout.split("\n") if w] if out.returncode == 0 else []
    return expand


def main():
    name, qpath = sys.argv[1], sys.argv[2]
    kind = arg("--kind", "search")
    plain = "--plain" in sys.argv
    mode = arg("--mode", "stem")
    lang = arg("--lang", common.LANG[name])
    k = int(arg("--k", 10))
    cli = arg("--cli", str(pathlib.Path.home() / "vfts/build/tools/vfts_cli"))
    queries = []
    with open(qpath, encoding="utf-8") as f:
        for line in f:
            qid, _, text = line.rstrip("\n").partition("\t")
            if text:
                queries.append((qid, text))
    if plain:
        trees = [{"k": "bool", "must": [], "must_not": [], "should": [{"k": "term", "w": w} for w in text.split()]}
                 for _, text in queries]
        if kind.startswith("text"):
            trees = [{"k": "plain", "text": text} for _, text in queries]
    else:
        out = subprocess.run([cli, "explain", qpath, "--lang", lang], capture_output=True, text=True, check=True).stdout
        trees = [json.loads(l)["tree"] for l in out.splitlines()]
    cache = arg("--cache", next(iter(sorted(pathlib.Path.home().glob("VDB/*_catalog/vfts"))), None))
    expander = vfts_expander(cli, name, str(cache)) if cache else None
    tr = SearchTr(mode, expander)
    reqs, unsupported = [], []
    for (qid, text), t in zip(queries, trees):
        try:
            if plain and not kind.startswith("text"):
                # MS MARCO: a plain-text match (every word an OR clause), like Elasticsearch's match query
                body = {"text": {"query": text, "path": tr.path()}}
            elif kind.startswith("text"):
                body = t["text"] if t.get("k") == "plain" else text_string(t)
            else:
                body = tr.op(t)
            reqs.append((qid, pipeline(kind, name, body, k)))
        except Unsupported as e:
            unsupported.append((qid, text, str(e)))
    dump = arg("--dump")
    if dump:
        lines = [common.DB + "\t" + json.dumps(r, ensure_ascii=False) for _, r in reqs]
        n = int(arg("--min", 0))
        out_lines = list(lines)
        while lines and len(out_lines) < n:
            out_lines += lines
        pathlib.Path(dump).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
        print(json.dumps({"set": name, "kind": kind, "requests": len(out_lines), "queries": len(lines),
                          "unsupported": len(unsupported)}))
    run = arg("--run")
    if run:
        db = common.client()[common.DB]
        with open(run, "w") as f:
            for qid, r in reqs:
                docs = db.command(r)["cursor"]["firstBatch"]
                if kind == "count":
                    f.write(f"{qid}\t{docs[0]['count']['total'] if docs else 0}\n")
                elif kind == "text_count":
                    f.write(f"{qid}\t{docs[0]['n'] if docs else 0}\n")
                else:
                    for rank, d in enumerate(docs, 1):
                        f.write(f"{qid}\t{d['_id']}\t{rank}\t{d['score']:.7g}\n")
        with open(run + ".unsupported", "w") as f:
            for qid, text, why in unsupported:
                f.write(f"{qid}\t{text}\t{why}\n")
        print(json.dumps({"set": name, "kind": kind, "run": run, "queries": len(reqs), "unsupported": len(unsupported)}))


if __name__ == "__main__":
    main()
