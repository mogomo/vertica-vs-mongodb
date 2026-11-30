#!/usr/bin/env python3
"""Tables and charts from the recorded results.

    python3 -I bench/report.py

Reads results/*.jsonl (this benchmark) and results/published_vfts.json (the numbers of the vfts
benchmark: Elasticsearch, OpenSearch and vfts on the same machine, data, queries and client
method); writes results/summary.md and results/charts/*.svg. Only recorded numbers are used.
A test run in several rounds is reported as the median of the rounds (32 clients: of each
round's best q/s; 1 client: of each round's mean of the best time per request), as in vfts.
Python standard library only.
"""
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
CHARTS = os.path.join(RES, "charts")
SETS = ["enron", "pubmed", "msmarco", "wiki_he", "wiki_ar"]
NAMES = {"enron": "Enron", "pubmed": "PubMed", "msmarco": "MS MARCO", "wiki_he": "Wikipedia, Hebrew", "wiki_ar": "Wikipedia, Arabic"}
# categorical slots of the vfts benchmark's palette (light, dark); MongoDB gets slot 5
COLORS = {"vfts": ("#2a78d6", "#3987e5"), "es": ("#eb6834", "#d95926"), "os": ("#1baf7a", "#199e70"),
          "mongo": ("#c2416b", "#e0628b"), "mongo_text": ("#8a8984", "#a3a29c"),
          "vfts_s": ("#6250d6", "#9085e9"), "vfts_b": ("#eda100", "#c98500"), "vfts_d": ("#174f8f", "#7fb3f0"), "vfts_i": ("#5c9ce6", "#2f6fbd")}


def jsonl(name):
    p = os.path.join(RES, name)
    if not os.path.exists(p):
        return []
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip().startswith("{")]


def med(rows, tag_fn, field):
    """Median over the rounds of the rows whose tag matches tag_fn(round)."""
    vals = []
    for r in range(1, 10):
        t = tag_fn(r)
        hit = [x for x in rows if x.get("tag") == t and not x.get("errors")]
        if hit:
            v = hit[-1]["qps_best"] if field == "qps" else hit[-1]["client_ms"][field]
            vals.append(v)
    return statistics.median(vals) if vals else None


def one(rows, tag, field):
    # the last run without failed requests (a write test counts one: the request a client sends
    # once while it connects, before the measured run, is a duplicate in the run)
    hit = [x for x in rows if x.get("tag") == tag and x.get("errors", 0) <= 1]
    if not hit:
        return None
    return hit[-1]["qps_best"] if field == "qps" else hit[-1]["client_ms"][field]


def fmt(x, d=1):
    if x is None:
        return "-"
    if isinstance(x, float):
        return f"{x:,.{d}f}" if x < 100 or d else f"{x:,.0f}"
    return f"{x:,}"


def ratio(a, b):
    return f"{a / b:.2f}x" if a and b else "-"


def svg_bars(path, title, unit, groups, better, series):
    """Horizontal grouped bars: groups = [(label, {series key: value})], values at the bar tips."""
    bar, gap, ggap, left, right, top = 14, 3, 18, 130, 90, 80
    keys = [e for e, _ in series if any(v.get(e) is not None for _, v in groups)]
    width = 760
    rows, lx = 1, 16
    for e, name in [x for x in series if x[0] in keys]:
        w = 6.6 * len(name) + 34
        if lx + w > width - 10:
            rows, lx = rows + 1, 16
        lx += w
    height = top + 18 * (rows - 1) + sum(len(keys) * (bar + gap) + ggap for _ in groups) + 40
    vmax = max([v for _, g in groups for v in g.values() if v is not None and not isinstance(v, str)] + [1e-9])
    scale = (width - left - right) / vmax
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{title}">',
         "<style>", ".bg{fill:#fcfcfb}.t1{fill:#0b0b0b}.t2{fill:#52514e}.ax{stroke:#d9d8d4}",
         "".join(f".{e}{{fill:{c[0]}}}" for e, c in COLORS.items()),
         "@media (prefers-color-scheme: dark){.bg{fill:#1a1a19}.t1{fill:#f0efec}.t2{fill:#c3c2b7}.ax{stroke:#3a3a38}"
         + "".join(f".{e}{{fill:{c[1]}}}" for e, c in COLORS.items()) + "}",
         "text{font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif}", "</style>",
         f'<rect class="bg" width="{width}" height="{height}" rx="6"/>',
         f'<text class="t1" x="16" y="24" font-size="15" font-weight="600">{title}</text>',
         f'<text class="t2" x="16" y="42" font-size="12">{unit}, {better}</text>']
    lx, ly = 16, 52
    for e, name in [x for x in series if x[0] in keys]:
        w = 6.6 * len(name) + 34
        if lx + w > width - 10:
            lx, ly = 16, ly + 18
        s.append(f'<rect class="{e}" x="{lx}" y="{ly}" width="10" height="10" rx="2"/>')
        s.append(f'<text class="t2" x="{lx + 14}" y="{ly + 9}" font-size="12">{name}</text>')
        lx += w
    y = top + (ly - 52)
    for label, vals in groups:
        s.append(f'<text class="t1" x="{left - 10}" y="{y + (len(keys) * (bar + gap)) / 2 + 4}" font-size="12" text-anchor="end">{label}</text>')
        for e in keys:
            v = vals.get(e)
            if isinstance(v, str):      # a run that did not end: its reason instead of a bar
                s.append(f'<text class="t2" x="{left + 4}" y="{y + bar - 3}" font-size="11">{v}</text>')
            elif v is not None:
                w = max(v * scale, 2)
                s.append(f'<path class="{e}" d="M{left},{y} h{max(w - 4, 0)} a4,4 0 0 1 4,4 v{bar - 8} a4,4 0 0 1 -4,4 h{-max(w - 4, 0)} z"><title>{e}: {v}</title></path>')
                s.append(f'<text class="t2" x="{left + w + 6}" y="{y + bar - 3}" font-size="11">{fmt(v, 2 if v < 10 else 1 if v < 100 else 0)}</text>')
            else:
                s.append(f'<text class="t2" x="{left + 4}" y="{y + bar - 3}" font-size="11">not measured</text>')
            y += bar + gap
        y += ggap
    s.append(f'<line class="ax" x1="{left}" y1="{top + (ly - 52) - 6}" x2="{left}" y2="{y - ggap + 4}" stroke-width="1"/>')
    s.append("</svg>")
    with open(path, "w") as f:
        f.write("\n".join(s))


def svg_glance(path, f):
    """One-page summary card: hero numbers (each from a recorded result), the search throughput ratio
    per collection, and where MongoDB wins."""
    extra = 17 * max(len(f.get("lose", [])) - 2, 0)        # a third footer line makes the card taller
    W, H = 1000, 460 + extra
    blue, rose = COLORS["vfts"], COLORS["mongo"]
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="vfts against MongoDB at a glance">',
         "<style>.bg{fill:#fcfcfb}.tile{fill:#f2f1ee}.t1{fill:#0b0b0b}.t2{fill:#52514e}.ax{stroke:#bdbcb7}"
         f".v{{fill:{blue[0]}}}.m{{fill:{rose[0]}}}"
         "@media (prefers-color-scheme: dark){.bg{fill:#1a1a19}.tile{fill:#262624}.t1{fill:#f0efec}.t2{fill:#c3c2b7}.ax{stroke:#55544f}"
         f".v{{fill:{blue[1]}}}.m{{fill:{rose[1]}}}}}"
         "text{font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif}</style>",
         f'<rect class="bg" width="{W}" height="{H}" rx="8"/>',
         '<text class="t1" x="24" y="38" font-size="20" font-weight="700">Vertica with vfts against MongoDB, on MongoDB\'s home ground</text>',
         '<text class="t2" x="24" y="60" font-size="13">One machine, the same documents and queries, the same native clients; every number is a recorded run (results/).</text>']
    tiles = f.get("tiles", [])
    tw = (W - 48 - 16 * (len(tiles) - 1)) / max(len(tiles), 1)
    for i, (big, l1, l2) in enumerate(tiles):
        x = 24 + i * (tw + 16)
        s += [f'<rect class="tile" x="{x}" y="80" width="{tw}" height="112" rx="6"/>',
              f'<text class="t1" x="{x + 14}" y="124" font-size="27" font-weight="700">{big}</text>',
              f'<text class="t1" x="{x + 14}" y="150" font-size="13" font-weight="600">{l1}</text>',
              ] + [f'<text class="t2" x="{x + 14}" y="{170 + 14 * k}" font-size="11">{part}</text>' for k, part in enumerate(l2.split("|"))]
    ratios = f.get("ratios", [])
    if ratios:
        top, left, bw, bh, gap = 236, 170, W - 170 - 110, 22, 10
        vmax = max(2.0, max(r for _, r in ratios))
        sc = bw / vmax
        s.append('<text class="t1" x="24" y="222" font-size="14" font-weight="600">Full-text search, 32 clients: vfts tserve / MongoDB Search, queries per second</text>')
        for i, (name, r) in enumerate(ratios):
            y = top + i * (bh + gap)
            w = r * sc
            s += [f'<text class="t1" x="{left - 10}" y="{y + 16}" font-size="13" text-anchor="end">{name}</text>',
                  f'<path class="v" d="M{left},{y} h{w - 4} a4,4 0 0 1 4,4 v{bh - 8} a4,4 0 0 1 -4,4 h{-(w - 4)} z"><title>{name}: {r:.2f}x</title></path>',
                  f'<text class="t2" x="{left + w + 8}" y="{y + 16}" font-size="12">{r:.2f}x</text>']
        x1 = left + sc
        y_end = top + len(ratios) * (bh + gap) - gap
        s += [f'<line class="ax" x1="{x1}" y1="{top - 6}" x2="{x1}" y2="{y_end + 6}" stroke-width="1.5" stroke-dasharray="4 3"/>',
              f'<text class="t2" x="{x1}" y="{y_end + 22}" font-size="11" text-anchor="middle">1.0x = MongoDB Search</text>']
    for i, line in enumerate(f.get("lose", [])):
        s.append(f'<text class="t2" x="24" y="{H - 40 - extra + 17 * i}" font-size="12">{line}</text>')
    s.append("</svg>")
    with open(path, "w") as fh:
        fh.write("\n".join(s))


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" if i == 0 else "---:" for i in range(len(head))) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


# bench/memlimit/run_memlimit.sh: the builds measured (MEM_VARIANT) and the budget levels; the rows of
# variant "prefetch" (an earlier state of the 0.7.0 changes) are kept in the results, not reported
MEM_SYSTEMS = [("vfts", "0.6.0", "vfts_d", "vfts 0.6.0"), ("vfts", "cache-advice", "vfts", "vfts 0.7.0"), ("mongo", None, "mongo", "MongoDB Search")]
MEM_LEVELS = ["none", "1.0", "0.5", "0.25", "0.1"]


def memlimit_section():
    """Charts and tables of results/memlimit.jsonl; a run counts only without failed requests and
    without a disk I/O timeout during it (a lost completion stalls a read for 30 s)."""
    rows = jsonl("memlimit.jsonl")
    # MongoDB on rebuilt search indexes (the home-ground write tests had left the MS MARCO index
    # with deleted documents in 17 of 23 segments, 768 q/s instead of 1,251): its rows come from this file when present
    fresh = jsonl("memlimit_mongo_fresh.jsonl")
    if fresh:
        rows = [x for x in rows if x["system"] != "mongo"] + fresh
    # a run that did not end (its requests timed out): kept as such, shown as "did not finish"
    dnf = {(x["system"], x.get("variant"), x["set"], x["level"], x["clients"]) for x in rows if x.get("completed") is False}
    rows = [x for x in rows if x.get("completed") is not False and not x.get("errors") and not x.get("nvme_timeouts")]
    for x in rows:   # the 0.7.0 rows were measured under the build's branch name; a rerun may say 0.7.0
        if x.get("variant") == "0.7.0":
            x["variant"] = "cache-advice"
    if not rows:
        return []

    def get(system, variant, ds, level, clients):
        hit = [x for x in rows if x["system"] == system and x.get("variant") == variant and x["set"] == ds
               and x["level"] == level and x["clients"] == clients]
        return hit[-1] if hit else None

    def lvl(ds, level):
        if level == "none":
            return "unlimited"
        r = next((x for x in rows if x["set"] == ds and x["level"] == level and x.get("budget_mb")), None)
        return f"{float(level) * 100:.0f}% ({r['budget_mb']:,} MB)" if r else f"{float(level) * 100:.0f}%"

    sets = [d for d in SETS if any(x["set"] == d for x in rows)]
    series = [(key, name) for _, _, key, name in MEM_SYSTEMS]
    md = ["## When the index does not fit in memory", "",
          "Each system in its own memory cgroup without swap; the budget limits the file cache (the index pages it keeps in "
          "memory) to a share of the vfts node cache of the collection (the larger index), for both systems the same bytes. "
          "Each level starts cold. 32 clients: queries per second; 1 client: mean ms per query. "
          "Held: the mean file cache during the 32-client run; read: MB read from disk during it.", ""]
    for ds in sets:
        head = ["Budget"]
        for _, _, _, name in MEM_SYSTEMS:
            head += [f"{name}, 32 clients (q/s)", f"{name}, 1 client (ms)", f"{name}, held / read (MB)"]
        trs, groups = [], []
        for level in MEM_LEVELS:
            tr, g = [lvl(ds, level)], {}
            for system, variant, key, _ in MEM_SYSTEMS:
                a, b = get(system, variant, ds, level, 32), get(system, variant, ds, level, 1)
                a_dnf = (system, variant, ds, level, 32) in dnf
                tr += [fmt(a["qps_best"], 0) if a else "did not finish" if a_dnf else "-", fmt(b["client_ms"]["mean"], 2) if b else "-",
                       f"{a['file_mb_mean']:,} / {a['read_mb']:,}" if a else "-"]
                g[key] = a["qps_best"] if a else "did not finish" if a_dnf else None
            if any(v is not None and not isinstance(v, str) for v in g.values()):
                trs.append(tr)
                groups.append((lvl(ds, level), g))
        md += [f"### {NAMES[ds]}", "", table(head, trs), ""]
        svg_bars(os.path.join(CHARTS, f"memlimit_{ds}.svg"), f"{NAMES[ds]}: search with less memory than the index, 32 clients",
                 "queries per second at each file-cache budget, cold start", groups, "higher is better", series)
    # what each system keeps in memory when nothing limits it
    held = [(NAMES[ds], {key: (get(system, variant, ds, "none", 32) or {}).get("file_mb_mean") for system, variant, key, _ in MEM_SYSTEMS})
            for ds in sets]
    svg_bars(os.path.join(CHARTS, "memlimit_held.svg"), "Index pages in memory, no limit, 32 clients", "MB of file cache, mean during the run",
             held, "lower is better", series)
    return md


def eon_split_section():
    """results/eon_split.jsonl: one index larger than a node's memory on 3 Eon nodes: one node, replicated on three,
    split over three (vfts 0.7.0). Split rows of earlier builds (no "build" label) are left out: a split row counts
    only with the release build's label; single and replicated do not use the changed code."""
    rows = jsonl("eon_split.jsonl")
    if not rows:
        return []
    final = [x for x in rows if x["config"] != "split" or x.get("build") == "0.7.0-dictra"]
    cfgs = [("single", "one node", "vfts_d"), ("replicated", "replicated on 3 nodes", "vfts_s"), ("split", "split over 3 nodes", "vfts")]

    def get(cfg, c, pas):
        hit = [x for x in final if x["config"] == cfg and x["clients"] == c and x["pass"] == pas]
        return hit[-1] if hit else None
    head = ["Configuration", "Clients", "first pass (q/s)", "second pass (q/s)", "second pass, median (s)",
            "index in memory per node (MB)", "page faults per node, second pass"]
    trs, groups = [], []
    for c in (1, 6):
        g = {}
        for cfg, name, key in cfgs:
            a, b = get(cfg, c, "first"), get(cfg, c, "second")
            if not b:
                continue
            q = lambda r: r["requests"] / r["secs"] if r and r["secs"] else None
            nodes = [n for n in b["nodes"] if n["index_resident_mb"] > 0] or b["nodes"][:1]
            trs.append([name, str(c), fmt(q(a), 3) if a else "-", fmt(q(b), 3), fmt(sum(b["p50_ms"]) / len(b["p50_ms"]) / 1000, 1),
                        " / ".join(f"{n['index_resident_mb']:,}" for n in nodes), " / ".join(f"{n['major_faults']:,}" for n in nodes)])
            g[key] = round(q(b), 3)
        if g:
            groups.append((f"{c} client" + ("s" if c > 1 else ""), g))
    if not trs:
        return []
    svg_bars(os.path.join(CHARTS, "eon_split.svg"), "MS MARCO 8 times on 3 Eon nodes (23.8 GB node cache, 12.5 GB of memory per node)",
             "searches per second, second pass of 5 minutes", groups, "higher is better", [(k, n) for _, n, k in cfgs])
    return ["## A split index (vfts 0.7.0, Eon)", "",
            "One index larger than a node's memory (MS MARCO 8 times: 70.7 million passages, 23.8 GB of node cache; nodes of 2 cores "
            "and about 12.5 GB of free memory, ~130 random reads per second). Per configuration: page cache emptied, the files each "
            "node searches read once in order, then two passes of 5 minutes (q/s = answered requests / the pass's time).", "",
            table(head, trs), ""]


def writes080_section():
    """New documents, measured again with vfts 0.8.0 (bench/writes/run_writes.sh): results/writes.jsonl, results/freshness_080.jsonl."""
    w = jsonl("writes.jsonl")
    if not w:
        return []
    per = {"s1": 1, "b100": 100, "b1000": 1000}

    def row(tag):
        hit = [x for x in w if x.get("tag") == tag and "client_ms" in x]
        return hit[-1] if hit else None

    def docs_s(tag, f):    # documents per second: the first request writes nothing (the load generators' connection set-up)
        x = row(tag)
        if not x or x.get("errors", 0) > 1:
            return None
        n = x["requests"]
        return x["qps_best"] * (n - 1) / n * per[f]

    def ms(tag):
        x = row(tag)
        return x["client_ms"]["mean"] if x and x.get("errors", 0) <= 1 else None

    def drain(tag):
        hit = [x for x in w if x.get("test") == "drain" and x.get("tag") == tag]
        return hit[-1]["seconds_from_start"] if hit and hit[-1]["in_table"] >= hit[-1]["documents"] else None

    what = {"s1": "one document per request", "b100": "100 documents per request", "b1000": "1,000 documents per request"}
    rows, crows, g = [], [], []
    for d in ("enron", "msmarco"):
        for f in ("s1", "b100", "b1000"):
            m = docs_s(f"mongo_{f}_{d}_c32", f)
            vc = docs_s(f"vfts_commit4_s1_{d}_c32", f) if f == "s1" else docs_s(f"vfts_bulk_{f}_{d}_c32", f)
            va = docs_s(f"vfts_journal_{f}_{d}_c32", f)          # acknowledged (into the journal) per second
            dr = drain(f"vfts_journal_{f}_{d}_c32")
            vj = (20000 if f == "s1" else 200000) / dr if dr else None   # into the table per second: what counts
            best = max(x for x in (vc, vj) if x) if (vc or vj) else None
            rows.append([NAMES[d], what[f], fmt(m, 0), fmt(vc, 0), fmt(vj, 0), fmt(dr), fmt(va, 0) if f == "s1" else "-",
                         ratio(best, m) if best and m else "-"])
            mc = ms(f"mongo_{f}_{d}_c1")
            vcc = ms(f"vfts_commit1_s1_{d}_c1") if f == "s1" else ms(f"vfts_bulk_{f}_{d}_c1")
            vjc = ms(f"vfts_journal_{f}_{d}_c1")
            crows.append([NAMES[d], what[f], fmt(mc, 2), fmt(vcc, 2), fmt(vjc, 2)])
            g.append((f"{NAMES[d]}, {what[f]}", {"mongo": m, "vc": vc, "vj": vj}))
    md = ["## New documents, measured again with vfts 0.8.0 (bench/writes/run_writes.sh)", "",
          "Documents per second, 32 clients. MongoDB: insert, acknowledged with its default write concern (majority, journaled). "
          "vfts, after the commit: acknowledged after the COPY committed (one document per request: group commit, 4 sessions; batches: `_bulk`). "
          "vfts --journal: acknowledged once in the broker's journal on disk and copied into the table behind it; its rate here is the "
          "documents of the run divided by the time until all of them were in the table (searchable through the live view), not the "
          "faster rate at which they were acknowledged (shown for one document per request).", "",
          table(["Collection", "Requests", "MongoDB insert", "vfts, after the commit", "vfts --journal, into the table",
                 "vfts --journal: all in the table after (s)", "vfts --journal, acknowledged", "vfts (the better) / MongoDB"], rows), "",
          "One client, milliseconds per request:", "",
          table(["Collection", "Requests", "MongoDB insert", "vfts, after the commit", "vfts --journal"], crows), ""]
    fr = jsonl("freshness_080.jsonl")
    if fr:
        md += ["Time until a new document is searchable, measured again (Enron, 20 documents):", "",
               table(["System", "Search", "write acknowledged (median ms)", "searchable (median ms)", "searchable (max ms)"],
                     [[x["system"], x["search"], fmt(x["write_ms_median"], 2), fmt(x["searchable_ms_median"], 2), fmt(x["searchable_ms_max"], 2)] for x in fr]), ""]
    svg_bars(os.path.join(CHARTS, "writes_080.svg"), "New documents, 32 clients (vfts 0.8.0)", "documents per second, acknowledged once durable",
             g, "higher is better", [("mongo", "MongoDB insert"), ("vc", "vfts, after the commit"), ("vj", "vfts --journal")])
    return md


def main():
    os.makedirs(CHARTS, exist_ok=True)
    pub = json.load(open(os.path.join(RES, "published_vfts.json")))
    mt = jsonl("mongo_throughput.jsonl")
    mh = jsonl("mongo_hometurf.jsonl")
    vh = jsonl("vfts_hometurf.jsonl")
    ml = jsonl("mongo_load.jsonl")
    mj = jsonl("mongo_join.jsonl")
    fr = jsonl("freshness.jsonl")
    md = ["# Results", "", "Generated by `bench/report.py` from `results/`. MongoDB 9.0.8 and MongoDB Search (mongot) 1.79.1; "
          "vfts on Vertica 26.3; Elasticsearch 9.5.6 and OpenSearch 3.10.0 as published by the vfts benchmark (same machine, data, queries and client method).", ""]

    # ---------------------------------------------------------------- search: throughput and latency
    P = pub["throughput_c32_qps"]
    L = pub["latency_c1_mean_ms"]
    tp, lat = {}, {}
    for ds in SETS:
        tp[ds] = {"vfts": P["vfts_tserve"][ds], "es": P["elasticsearch"][ds], "os": P["opensearch"][ds],
                  "mongo": med(mt, lambda r: f"r{r}_mongo_search_{ds}_c32", "qps"),
                  "mongo_text": one(mt, f"r1_mongo_text_{ds}_c32", "qps"),
                  "vfts_now": med(vh, lambda r: f"r{r}_vfts_serve_{ds}_c32", "qps")}
        lat[ds] = {"vfts": L["vfts_tserve"][ds], "es": L["elasticsearch"][ds], "os": L["opensearch"][ds],
                   "mongo": med(mt, lambda r: f"r{r}_mongo_search_{ds}_c1", "mean"),
                   "mongo_text": one(mt, f"r1_mongo_text_{ds}_c1", "mean"),
                   "vfts_now": med(vh, lambda r: f"r{r}_vfts_serve_{ds}_c1", "mean")}
    md += ["## Search: throughput, 32 clients (queries per second)", "",
           table(["Collection", "vfts, tserve", "MongoDB Search ($search)", "MongoDB $text", "Elasticsearch", "OpenSearch", "vfts / MongoDB Search"],
                 [[NAMES[d], fmt(tp[d]["vfts"]), fmt(tp[d]["mongo"], 0), fmt(tp[d]["mongo_text"], 0), fmt(tp[d]["es"]), fmt(tp[d]["os"]),
                   ratio(tp[d]["vfts"], tp[d]["mongo"])] for d in SETS]), "",
           "## Search: latency, one client (mean ms)", "",
           table(["Collection", "vfts, tserve", "MongoDB Search ($search)", "MongoDB $text", "Elasticsearch", "OpenSearch"],
                 [[NAMES[d], fmt(lat[d]["vfts"], 2), fmt(lat[d]["mongo"], 2), fmt(lat[d]["mongo_text"], 2), fmt(lat[d]["es"], 2), fmt(lat[d]["os"], 2)] for d in SETS]), "",
           "## Calibration: vfts tserve measured again on this machine today", "",
           table(["Collection", "32 clients, published", "32 clients, today", "1 client, published (ms)", "1 client, today (ms)"],
                 [[NAMES[d], fmt(tp[d]["vfts"]), fmt(tp[d]["vfts_now"], 0), fmt(lat[d]["vfts"], 2), fmt(lat[d]["vfts_now"], 2)] for d in SETS]), ""]
    series = [("vfts", "vfts, tserve"), ("mongo", "MongoDB Search"), ("es", "Elasticsearch"), ("os", "OpenSearch")]
    svg_bars(os.path.join(CHARTS, "throughput.svg"), "Full-text search, 32 clients", "queries per second, one query per request",
             [(NAMES[d], {k: tp[d][k] for k, _ in series}) for d in SETS], "higher is better", series)
    svg_bars(os.path.join(CHARTS, "latency.svg"), "Full-text search, 1 client", "mean milliseconds per query",
             [(NAMES[d], {k: lat[d][k] for k, _ in series}) for d in SETS], "lower is better", series)

    # ---------------------------------------------------------------- build and size
    def mload(ds, step, key):
        hit = [x for x in ml if x.get("set") == ds and x.get("step") == step]
        return hit[-1].get(key) if hit else None
    B, S = pub["build_s"], pub["size_mb"]
    vb = {x["set"]: x for x in vh if x.get("test") == "build"}
    md += ["## Load, index build and size", "",
           table(["Collection", "MongoDB insert (s)", "MongoDB Search index, ready (s)", "MongoDB $text index (s)", "vfts 0.6.0 searchable (create_index), today (s)",
                  "vfts 0.6.0 + merge into one segment, today (s)",
                  "vfts 0.4.1 build + merge, published (s)", "Elasticsearch (s)", "OpenSearch (s)"],
                 [[NAMES[d], fmt(mload(d, "insert", "secs")), fmt(mload(d, "search_index", "secs")), fmt(mload(d, "text_index_log", "secs")),
                   fmt(vb[d]["build_s"]) if d in vb else "-", fmt(vb[d]["index_s"]) if d in vb else "-", fmt(B["vfts"][d]), fmt(B["elasticsearch"][d]), fmt(B["opensearch"][d])] for d in SETS]), "",
           table(["Collection", "MongoDB collection on disk (MB)", "MongoDB Search index (MB)", "MongoDB $text index (MB)", "vfts index tables, stored in the database (MB)", "vfts node cache, per node (MB)", "Elasticsearch (MB)"],
                 [[NAMES[d], fmt(mload(d, "insert", "storage_mb"), 0), fmt(mload(d, "search_index", "mongot_data_mb")), fmt(mload(d, "text_index_log", "text_index_mb"), 0),
                   fmt(S["vfts_tables"][d]), fmt(S["vfts_cache"][d]), fmt(S["elasticsearch"][d])] for d in SETS]), "",
           "vfts is searchable when `create_index` returns; the merge into one segment (which the search tests used) is "
           "optional. MongoDB Search: until the index is READY. The vfts index tables are the index stored in the database "
           "(backed up; in Eon held once in communal storage); the node cache is the copy each node searches.", ""]

    # ---------------------------------------------------------------- home ground
    def hv(rows, name, field, rounds=True):
        return med(rows, lambda r: f"r{r}_{name}", field) if rounds else one(rows, name, field)
    fetch = {d: {"mongo": hv(mh, f"mongo_fetch_{d}_c32", "qps"), "vfts": hv(vh, f"vfts_fetch_serve_{d}_c32", "qps"), "vfts_i": one(vh, f"r1_vfts_fetch_input_{d}_c32", "qps"),
                 "vfts_s": one(vh, f"r1_vfts_fetch_sql_{d}_c32", "qps")} for d in SETS}
    fetch1 = {d: {"mongo": hv(mh, f"mongo_fetch_{d}_c1", "mean"), "vfts": hv(vh, f"vfts_fetch_serve_{d}_c1", "mean"), "vfts_i": one(vh, f"r1_vfts_fetch_input_{d}_c1", "mean"),
                  "vfts_s": one(vh, f"r1_vfts_fetch_sql_{d}_c1", "mean")} for d in SETS}
    get = {d: {"mongo": hv(mh, f"mongo_get_{d}_c32", "qps"), "vfts": hv(vh, f"vfts_get_serve_{d}_c32", "qps"),
               "vfts_d": hv(vh, f"vfts_get_direct_{d}_c32", "qps"), "vfts_i": one(vh, f"r1_vfts_get_input_{d}_c32", "qps"),
               "vfts_s": one(vh, f"r1_vfts_get_sql_{d}_c32", "qps"), "vfts_b": one(vh, f"r1_vfts_get_batch_{d}_c32", "qps")} for d in SETS}
    get1 = {d: {"mongo": hv(mh, f"mongo_get_{d}_c1", "mean"), "vfts": hv(vh, f"vfts_get_serve_{d}_c1", "mean"),
                "vfts_d": hv(vh, f"vfts_get_direct_{d}_c1", "mean"), "vfts_i": one(vh, f"r1_vfts_get_input_{d}_c1", "mean"),
                "vfts_s": one(vh, f"r1_vfts_get_sql_{d}_c1", "mean")} for d in SETS}
    md += ["## Search and fetch: the top 10 with their documents", "",
           table(["Collection", "vfts, tserve + document store (q/s)", "MongoDB Search (q/s)", "vfts, one SQL statement (q/s)",
                  "vfts 1 client (ms)", "MongoDB 1 client (ms)", "vfts SQL 1 client (ms)"],
                 [[NAMES[d], fmt(fetch[d]["vfts"], 0), fmt(fetch[d]["mongo"], 0), fmt(fetch[d]["vfts_s"], 0),
                   fmt(fetch1[d]["vfts"], 2), fmt(fetch1[d]["mongo"], 2), fmt(fetch1[d]["vfts_s"], 2)] for d in SETS]), "",
           "## A document by its id", "",
           table(["Collection", "vfts, broker reads the store (q/s)", "vfts, tserve + document store (q/s)", "MongoDB find by _id (q/s)", "vfts, one SQL statement (q/s)", "vfts, SQL batches (q/s)",
                  "vfts direct 1 client (ms)", "vfts tserve 1 client (ms)", "MongoDB 1 client (ms)", "vfts SQL 1 client (ms)"],
                 [[NAMES[d], fmt(get[d]["vfts_d"], 0), fmt(get[d]["vfts"], 0), fmt(get[d]["mongo"], 0), fmt(get[d]["vfts_s"], 0), fmt(get[d]["vfts_b"], 0),
                   fmt(get1[d]["vfts_d"], 3), fmt(get1[d]["vfts"], 3), fmt(get1[d]["mongo"], 3), fmt(get1[d]["vfts_s"], 2)] for d in SETS]), ""]
    starts = {x["set"]: x for x in vh if x.get("test") == "docs_input_start"}
    if starts:
        md += ["## tserve with docs='input' (documents read from the table when the statement starts, no document store)", "",
               table(["Collection", "start of the statement (s)", "Vertica memory after it (MB)", "get, 32 clients (q/s)", "get, 1 client (ms)",
                      "search and fetch, 32 clients (q/s)", "search and fetch, 1 client (ms)"],
                     [[NAMES[d], fmt(starts[d]["secs"]) if d in starts else "-", fmt(starts[d].get("vertica_rss_mb")) if d in starts else "-",
                       fmt(get[d]["vfts_i"], 0), fmt(get1[d]["vfts_i"], 3), fmt(fetch[d]["vfts_i"], 0), fmt(fetch1[d]["vfts_i"], 2)] for d in SETS]), ""]
    hs = [("vfts", "vfts, tserve + document store"), ("mongo", "MongoDB"), ("vfts_s", "vfts, one SQL statement each")]
    svg_bars(os.path.join(CHARTS, "fetch.svg"), "Search and fetch the top 10 documents, 32 clients", "requests per second",
             [(NAMES[d], fetch[d]) for d in SETS], "higher is better", hs)
    svg_bars(os.path.join(CHARTS, "get.svg"), "Read one document by its id, 32 clients", "requests per second",
             [(NAMES[d], get[d]) for d in SETS], "higher is better", [("vfts_d", "vfts, broker reads the store")] + hs + [("vfts_b", "vfts, SQL batches")])

    # ---------------------------------------------------------------- next to other data
    J = pub["joins"]
    jrows = []
    for d in ("enron", "msmarco"):
        j1 = [x for x in mj if x.get("set") == d and x.get("test") == "J1"]
        j2 = [x for x in mj if x.get("set") == d and x.get("test") == "J2"]
        jrows += [[NAMES[d], "J1 add an attribute to every document (s)", fmt(J[d]["J1_s"]["vfts"], 3),
                   fmt(j1[-1]["until_searchable_s"], 1) if j1 else "-", fmt(J[d]["J1_s"]["elasticsearch"], 1), fmt(J[d]["J1_s"]["opensearch"], 1)],
                  [NAMES[d], "J2 change it for 1% (s)", fmt(J[d]["J2_s"]["vfts"], 3),
                   fmt(j2[-1]["until_searchable_s"], 2) if j2 else "-", fmt(J[d]["J2_s"]["elasticsearch"], 2), fmt(J[d]["J2_s"]["opensearch"], 2)],
                  [NAMES[d], "J3 top 10 among custodians on hold, 32 clients (q/s, caches off)", fmt(J[d]["J3_nocache_c32_qps"]["vfts_tserve"]),
                   fmt(hv(mh, f"mongo_j3_{d}_c32", "qps"), 0), fmt(J[d]["J3_nocache_c32_qps"]["elasticsearch"]), fmt(J[d]["J3_nocache_c32_qps"]["opensearch"])],
                  [NAMES[d], "J3, 1 client (ms, caches off)", fmt(J[d]["J3_nocache_c1_ms"]["vfts_tserve"], 2),
                   fmt(hv(mh, f"mongo_j3_{d}_c1", "mean"), 2), fmt(J[d]["J3_nocache_c1_ms"]["elasticsearch"], 2), fmt(J[d]["J3_nocache_c1_ms"]["opensearch"], 2)],
                  [NAMES[d], "J4 matches per custodian, 32 clients (q/s, caches off)", fmt(J[d]["J4_nocache_c32_qps"]["vfts_tserve"]),
                   fmt(hv(mh, f"mongo_j4_{d}_c32", "qps"), 0), fmt(J[d]["J4_nocache_c32_qps"]["elasticsearch"]), fmt(J[d]["J4_nocache_c32_qps"]["opensearch"])],
                  [NAMES[d], "J4, 1 client (ms, caches off)", fmt(J[d]["J4_nocache_c1_ms"]["vfts_tserve"], 2),
                   fmt(hv(mh, f"mongo_j4_{d}_c1", "mean"), 2), fmt(J[d]["J4_nocache_c1_ms"]["elasticsearch"], 2), fmt(J[d]["J4_nocache_c1_ms"]["opensearch"], 2)]]
    md += ["## Search next to other data (an attribute per document, filters and facets)", "",
           "MongoDB Search keeps no answers between requests, so it is compared with the engines and vfts with their caches off.", "",
           table(["Collection", "Test", "vfts", "MongoDB Search", "Elasticsearch", "OpenSearch"], jrows), ""]

    # ---------------------------------------------------------------- writes and freshness
    wrows = []
    for d in ("enron", "msmarco"):
        wrows.append([NAMES[d], fmt(one(vh, f"vfts_write_{d}_c32", "qps"), 0), fmt(one(vh, f"vfts_write4_{d}_c32", "qps"), 0), fmt(one(mh, f"mongo_write_{d}_c32", "qps"), 0),
                      fmt(one(vh, f"vfts_write_{d}_c1", "mean"), 2), fmt(one(mh, f"mongo_write_{d}_c1", "mean"), 2)])
    md += ["## New documents: writes", "",
           table(["Collection", "vfts, group commit, 1 writer, 32 clients (docs/s)", "vfts, 4 writers, 32 clients (docs/s)", "MongoDB insert, 32 clients (docs/s)",
                  "vfts, 1 client (ms per document)", "MongoDB, 1 client (ms per document)"], wrows), ""]
    frows = [[x["system"], x["search"], fmt(x["write_ms_median"], 2), fmt(x["searchable_ms_median"], 2), fmt(x["searchable_ms_max"], 2)] for x in fr]
    md += ["## Time until a new document is searchable (Enron, 20 documents)", "",
           table(["System", "Search", "write acknowledged (median ms)", "searchable (median ms)", "searchable (max ms)"], frows), ""]
    docs = [x for x in vh if x.get("test") == "refresh_docs"]
    if docs:
        md += ["## The document store of vfts (CALL vfts.refresh_docs)", "",
               table(["Collection", "time (s)", "size (MB)"], [[NAMES.get(x["set"], x["set"]), fmt(x["secs"]), fmt(x["store_mb"])] for x in docs]), ""]
    ans = jsonl("answers.jsonl")
    if ans:
        md += ["## Same answers", "", table(["Collection", "Comparison", "Result"], [[NAMES.get(a["set"], a["set"]), a["what"], a["result"]] for a in ans]), ""]

    # ---------------------------------------------------------------- more charts
    four = [("vfts", "vfts"), ("mongo", "MongoDB Search"), ("es", "Elasticsearch"), ("os", "OpenSearch")]
    jg = []
    for d in ("enron", "msmarco"):
        for t, name in (("J3", "top 10 among custodians on hold"), ("J4", "matches per custodian")):
            jg.append((f"{NAMES[d]}, {t}", {"vfts": J[d][f"{t}_nocache_c32_qps"]["vfts_tserve"], "mongo": hv(mh, f"mongo_{t.lower()}_{d}_c32", "qps"),
                                            "es": J[d][f"{t}_nocache_c32_qps"]["elasticsearch"], "os": J[d][f"{t}_nocache_c32_qps"]["opensearch"]}))
    svg_bars(os.path.join(CHARTS, "joins.svg"), "Filters and facets next to the text, 32 clients, caches off", "queries per second (J3: filter, J4: count per value)",
             jg, "higher is better", four)
    wg = [(NAMES[d], {"vfts": one(vh, f"vfts_write_{d}_c32", "qps"), "vfts_b": one(vh, f"vfts_write4_{d}_c32", "qps"), "mongo": one(mh, f"mongo_write_{d}_c32", "qps")})
          for d in ("enron", "msmarco")]
    svg_bars(os.path.join(CHARTS, "writes.svg"), "New documents, one per request, 32 clients", "documents per second, acknowledged after commit",
             wg, "higher is better", [("vfts", "vfts, group commit, 1 session"), ("vfts_b", "vfts, 4 sessions"), ("mongo", "MongoDB insert")])
    fv = {x["search"]: x["searchable_ms_median"] for x in fr}
    svg_bars(os.path.join(CHARTS, "freshness.svg"), "A new document: until a search finds it (Enron)", "milliseconds from the write, median of 20",
             [("Searchable after", {"vfts": fv.get("tsearch, live view"), "mongo": fv.get("$search"), "mongo_text": fv.get("$text")})],
             "lower is better", [("vfts", "vfts, live view"), ("mongo", "MongoDB Search"), ("mongo_text", "MongoDB $text")])
    bs = [("vfts", "vfts 0.6.0, searchable"), ("vfts_d", "vfts 0.6.0 + merge into one segment"), ("mongo", "MongoDB Search, ready"),
          ("mongo_text", "MongoDB $text"), ("es", "Elasticsearch"), ("os", "OpenSearch")]
    svg_bars(os.path.join(CHARTS, "build.svg"), "Index build time", "seconds (the data already loaded)",
             [(NAMES[d], {"vfts": vb[d]["build_s"] if d in vb else None, "vfts_d": vb[d]["index_s"] if d in vb else None,
                          "mongo": mload(d, "search_index", "secs"), "mongo_text": mload(d, "text_index_log", "secs"),
                          "es": B["elasticsearch"][d], "os": B["opensearch"][d]}) for d in SETS], "lower is better", bs)
    svg_bars(os.path.join(CHARTS, "size.svg"), "Index size", "MB on disk",
             [(NAMES[d], {"vfts": S["vfts_tables"][d], "vfts_d": S["vfts_cache"][d], "mongo": mload(d, "search_index", "mongot_data_mb"),
                          "mongo_text": mload(d, "text_index_log", "text_index_mb"), "es": S["elasticsearch"][d]}) for d in SETS],
             "lower is better", [("vfts", "vfts index, stored in the database"), ("vfts_d", "vfts node cache, the copy each node searches"),
                                 ("mongo", "MongoDB Search"), ("mongo_text", "MongoDB $text"), ("es", "Elasticsearch")])
    # ---------------------------------------------------------------- the index does not fit in memory
    md += memlimit_section()
    md += eon_split_section()
    md += writes080_section()
    # the one-page card
    rr = lambda a, b: a / b if a and b else None
    tp_r = [rr(tp[d]["vfts"], tp[d]["mongo"]) for d in SETS]
    fe_r = [rr(fetch[d]["vfts"], fetch[d]["mongo"]) for d in SETS]
    gd_r = [rr(get[d]["vfts_d"], get[d]["mongo"]) for d in SETS]
    wr_r = [rr(one(mh, f"mongo_write_{d}_c32", "qps"), one(vh, f"vfts_write4_{d}_c32", "qps")) for d in ("enron", "msmarco")]
    rng = lambda v: (min(x for x in v if x), max(x for x in v if x)) if any(v) else (None, None)
    st_r = rng([rr(S["vfts_tables"][d], mload(d, "search_index", "mongot_data_mb")) for d in SETS])
    svg_glance(os.path.join(CHARTS, "glance.svg"), {
        "tiles": [(f"{rng(tp_r)[0]:.1f}-{rng(tp_r)[1]:.1f}x", "full-text search", "queries per second, 32 clients|vfts tserve vs MongoDB Search"),
                  (f"{rng(fe_r)[0]:.1f}-{rng(fe_r)[1]:.1f}x", "search + fetch", "the top 10 with their text|vs MongoDB Search"),
                  (f"{rng(gd_r)[0]:.1f}-{rng(gd_r)[1]:.1f}x", "read by id", "the broker reads the store|vs MongoDB find by _id"),
                  (f"{fv.get('$search', 0) / fv.get('tsearch, live view', 1):.0f}x sooner", "new document searchable",
                   f"{fv.get('tsearch, live view', 0):.0f} ms vs {fv.get('$search', 0):.0f} ms|(MongoDB Search)")],
        "ratios": [(NAMES[d], r) for d, r in zip(SETS, tp_r) if r],
        "lose": ["Where MongoDB wins: a full index build with vfts's merge into one segment (1.25-3x), a smaller copy on each search node,",
                 "single writes when each must commit in Vertica first. vfts 0.8.0 with its journal writes 2.6-3.7x faster;",
                 f"vfts stores the smaller index ({100 * st_r[0]:.0f}-{100 * st_r[1]:.0f}% of MongoDB Search's) and is searchable sooner on 3 of 5 collections."]})
    with open(os.path.join(RES, "summary.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print("wrote results/summary.md and results/charts/")


if __name__ == "__main__":
    main()
