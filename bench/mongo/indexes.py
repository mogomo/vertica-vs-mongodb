#!/usr/bin/env python3
"""Build the MongoDB indexes of a collection and time them.

    python3 -I bench/mongo/indexes.py <set> search      # MongoDB Search index (mongot, Lucene)
    python3 -I bench/mongo/indexes.py <set> text        # the built-in $text index
    python3 -I bench/mongo/indexes.py <set> definition  # print the search index definition

The search index uses analyzers equivalent to those of the Elasticsearch / OpenSearch benchmark
(bench/load_engines.py in vfts): Unicode word boundaries, NFKC, lower case, accents of Latin letters
removed, Arabic and Persian normalization (as Lucene's), Hebrew points removed, English Snowball on
the stemmed field, and an exact field next to it (multi "exact"). Times go to results/mongo_load.jsonl.
"""
import pathlib
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common  # noqa: E402

RESULTS = pathlib.Path(__file__).resolve().parents[2] / "results" / "mongo_load.jsonl"


def rx(pattern, replacement=""):
    return {"type": "regex", "pattern": pattern, "replacement": replacement, "matches": "all"}


def analyzers(lang):
    quotes = {"type": "mapping", "mappings": {"’": "'", "ʼ": "'", "＇": "'", "״": '"', "׳": "'"}}
    base = [
        {"type": "icuNormalizer", "normalizationForm": "nfkc"},
        {"type": "lowercase"},
        # accents of Latin letters only (the engines: icu_transform [Latin] NFD; remove marks; NFC)
        {"type": "icuNormalizer", "normalizationForm": "nfd"},
        rx("(?<=\\p{IsLatin})\\p{M}+"),
        {"type": "icuNormalizer", "normalizationForm": "nfc"},
    ]
    if lang == "ar":
        base += [   # Lucene's ArabicNormalizer and PersianNormalizer, and U+0654 (vf_arabic_extra)
            rx("[آأإ]", "ا"), rx("ى", "ي"), rx("ة", "ه"),
            rx("[ـً-ْٔ]"),
            rx("ی", "ي"), rx("ک", "ك"), rx("[ۀہ]", "ه"),
        ]
    if lang == "he":
        base += [rx("[֑-ׇ]")]
    tok = {"type": "standard", "maxTokenLength": 255}
    exact = {"name": "vf_exact", "charFilters": [quotes], "tokenizer": tok, "tokenFilters": base}
    out = [exact]
    if lang == "en":
        out.append({"name": "vf_stem", "charFilters": [quotes], "tokenizer": tok,
                    "tokenFilters": base + [{"type": "snowballStemming", "stemmerName": "english"}]})
    return out


def definition(lang):
    stem = "vf_stem" if lang == "en" else "vf_exact"
    return {
        "analyzer": stem,
        "searchAnalyzer": stem,
        # a tiny stored source, so that a search for ids and scores (returnStoredSource) needs no
        # lookup of every hit in the collection: MongoDB's fastest form of an ids-only search
        "storedSource": {"include": ["lang"]},
        "mappings": {
            "dynamic": False,
            "fields": {
                "body": {"type": "string", "analyzer": stem, "searchAnalyzer": stem, "indexOptions": "positions",
                         "store": False, "norms": "include",
                         "multi": {"exact": {"type": "string", "analyzer": "vf_exact", "searchAnalyzer": "vf_exact",
                                             "indexOptions": "positions", "store": False, "norms": "include"}}},
                # the attribute of the "search next to other data" tests (empty until J1 sets it)
                "custodian": [{"type": "number", "representation": "int64", "indexDoubles": False}, {"type": "token"}],
                "custodian_s": {"type": "token"},
            },
        },
        "analyzers": analyzers(lang),
    }


def du_mb(path):
    out = subprocess.run(["du", "-sm", str(path)], capture_output=True, text=True).stdout.split()
    return int(out[0]) if out else 0


def search_index(name):
    db = common.client()[common.DB]
    lang = common.LANG[name]
    coll = db[name]
    for ix in coll.list_search_indexes():
        coll.drop_search_index(ix["name"])
    while list(coll.list_search_indexes()):
        time.sleep(1)
    before = du_mb(common.HOME / "mongot_data")
    t0 = time.time()
    coll.create_search_index({"name": "vf", "definition": definition(lang)})
    status = None
    while True:
        ix = next(iter(coll.list_search_indexes("vf")), None)
        status = ix and ix.get("status")
        if ix and ix.get("queryable") and status == "READY":
            break
        if status == "FAILED":
            raise SystemExit(f"search index failed: {ix}")
        time.sleep(1)
    secs = time.time() - t0
    time.sleep(5)
    common.emit(RESULTS, {"set": name, "step": "search_index", "secs": round(secs, 1),
                          "mongot_data_mb": du_mb(common.HOME / "mongot_data") - before})


def text_index(name):
    db = common.client()[common.DB]
    coll = db[name]
    try:
        coll.drop_index("body_text")
    except Exception:
        pass
    lang = "english" if common.LANG[name] == "en" else "none"
    t0 = time.time()
    coll.create_index([("body", "text")], name="body_text", default_language=lang, language_override="_no_lang_override")
    secs = time.time() - t0
    st = db.command("collStats", name)
    common.emit(RESULTS, {"set": name, "step": "text_index", "secs": round(secs, 1), "language": lang,
                          "text_index_mb": round(st["indexSizes"].get("body_text", 0) / 2**20, 1)})


if __name__ == "__main__":
    name, what = sys.argv[1], sys.argv[2]
    if what == "definition":
        import json
        print(json.dumps(definition(common.LANG[name]), indent=1, ensure_ascii=False))
    elif what == "search":
        search_index(name)
    elif what == "text":
        text_index(name)
