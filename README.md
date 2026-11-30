# Vertica vs MongoDB: search, documents and writes on MongoDB's home ground

- A benchmark of **Vertica with [vfts](https://github.com/mogomo/vfts)** (full-text search inside
  Vertica, a C++ UDx library) against **MongoDB 9.0** with **MongoDB Search** (`$search`, the
  Lucene-based mongot 1.79) and MongoDB's built-in **`$text`** index, on one machine, with the
  same five collections, the same queries and the same kind of native client.
- The tests are chosen where MongoDB is supposed to be strongest: search inside an operational
  document store, returning the documents with the hits, reading a document by its id, filters
  and facets next to the text, new documents, and how soon a new document is found.
- To make Vertica as fast as possible there, vfts 0.6.0 adds a **document store**, three ways to
  serve documents (`--docs store | direct | input`) and **group-commit writes** through its HTTP
  front end ([What was built](#what-was-built-for-vertica-vfts-060)).
- Elasticsearch 9.5.6 and OpenSearch 3.10.0 are in the comparison with the numbers published by
  the vfts benchmark (same machine, data, queries and client method); vfts was measured again
  today to show that the machine is the same ([Calibration](#calibration)).
- **The film:** [Vertica vs MongoDB, measured on MongoDB's home ground](https://youtu.be/Lv3AKPIk7HI)
  on YouTube (11 minutes, Hebrew subtitles); its sources are in [VIDEO/](VIDEO/).

![At a glance](results/charts/glance.svg)

**Contents**

- [In short](#in-short) · [What was compared](#what-was-compared)
- Results: [Full-text search](#full-text-search) · [Same answers](#same-answers) ·
  [Search and fetch](#search-and-fetch-the-top-10-with-their-documents) ·
  [A document by its id](#a-document-by-its-id) · [Filters and facets](#filters-and-facets-next-to-the-text) ·
  [Writes](#new-documents-writes) · [Freshness](#freshness-until-a-new-document-is-found) ·
  [Build and size](#index-build-and-size) · [Less memory than the index](#when-the-index-does-not-fit-in-memory) ·
  [Calibration](#calibration)
- [Where MongoDB wins, and why](#where-mongodb-wins-and-why) · [Where Vertica wins, and why](#where-vertica-wins-and-why)
- [What was built for Vertica (vfts 0.6.0)](#what-was-built-for-vertica-vfts-060),
  [vfts 0.7.0: memory and the split index](#vfts-070-memory-and-the-split-index) and
  [vfts 0.8.0: writes](#vfts-080-writes): reference of every new
  procedure, function, parameter, endpoint and option, each with a full example
- [The benchmark tools](#the-benchmark-tools): reference of every script and program of this repository
- [Method](#method) · [Run it yourself](#run-it-yourself) · [Files](#files) · [License](#license) · [Disclaimer](#disclaimer)

## In short

| Test (32 clients unless noted) | vfts on Vertica | MongoDB | Who wins |
|---|---:|---:|---|
| Full-text search, queries per second | 3,218 to 20,138 | MongoDB Search 1,207 to 4,542; `$text` 3 to 14 | **vfts**, 2.7 to 4.9 times |
| Full-text search, one client, ms per query | 0.58 to 2.95 | MongoDB Search 3.40 to 9.33 | **vfts**, 3 to 6 times |
| Search and fetch the top 10 documents, per second | 3,494 to 11,186 | 682 to 3,934 | **vfts**, 1.6 to 5.1 times |
| Read a document by its id, per second | 756,413 to 1,256,301 (broker reads the store, as of the last `refresh_docs`) | 243,648 to 278,833 | **vfts**, 3.1 to 4.8 times |
| Read by id through tserve (one hop more), per second | 102,569 to 265,580 | 243,648 to 278,833 | **MongoDB** on long articles, even on short passages |
| Filter by an attribute (J3), per second | 2,828 and 13,694 | 1,562 and 3,260 | **vfts**, 1.8 and 4.2 times |
| Count matches per attribute value (J4), per second | 2,280 and 6,097 | 48 and 2,522 | **vfts**, 2.4 and 48 times |
| Add an attribute to every document (J1), seconds | 0.5 and 3.2 | 27.3 and 221.5 | **vfts**, 54 and 69 times |
| Change an attribute of 1% of the documents (J2), seconds | 0.33 and 2.81 | 0.24 and 3.53 | **MongoDB** on Enron, **vfts** on MS MARCO |
| A new document searchable after, ms (median) | 25 | MongoDB Search 801; `$text` 3 | **vfts** against MongoDB Search, 32 times; `$text` sooner |
| A new document acknowledged, one client, ms (vfts 0.8.0) | `--journal` 0.57 and 0.54; after the commit 12.3 | 1.52 and 1.12 | **vfts** with `--journal`, 2.6 and 2.1 times; both under 0.1 s |
| New documents, one per request, per second (vfts 0.8.0) | `--journal`, into the table: 18,904 and 21,575 | 7,243 and 5,849 | **vfts**, 2.6 and 3.7 times |
| New documents in batches of 100 and 1,000, per second (vfts 0.8.0) | 31,714 to 87,960 | 11,045 to 49,845 | **vfts** 2.4 to 3.6 times; MS MARCO at 100 level |
| Relevance on MS MARCO (MRR@10) | 0.1815 | MongoDB Search 0.1812 | the same |
| Index build until searchable, seconds | 30.4 to 167.3 | MongoDB Search 35.9 to 114.7 | **vfts** on 3 of 5 (1.2 to 1.8 times), **MongoDB** on 2 (1.5 and 1.7 times) |
| Index build with vfts's merge into one segment, seconds | 60.6 to 341.5 | MongoDB Search 35.9 to 114.7 | **MongoDB**, 1.25 to 3 times |
| Index stored in the database, MB | index tables 289 to 1,599 | MongoDB Search 357 to 2,424 | **vfts**, 66 to 89% of the size, 5 of 5 |
| Index copy each node searches, MB | node cache 599 to 2,787 | MongoDB Search 357 to 2,424 | **MongoDB**, 60 to 91% of the size |
| Memory a search node holds, no limit, MB (vfts 0.7.0) | 50 and 685 | MongoDB Search 396 and 846 | **vfts**, 13 and 81% of it |
| Search with a quarter of the memory, per second (vfts 0.7.0) | 7,242 and 3,518 | MongoDB Search 72 and 1,371 | **vfts**, 101 and 2.6 times |
| Search with a tenth of the memory, per second (vfts 0.7.0) | 7,257 and 883 | MongoDB Search did not finish (Enron) and 42 | **vfts**; 21 times on MS MARCO |

Ranges are over the five collections (Enron, PubMed, MS MARCO, Hebrew and Arabic Wikipedia);
pairs are Enron and MS MARCO. Every number is in `results/` and in
[results/summary.md](results/summary.md), with the charts in `results/charts/`.

**The verdict.** For search, for search with its documents, for reads by id through the new
direct path, for filters and facets, and for how soon new data is found, Vertica with vfts is
faster than MongoDB on MongoDB's own ground, mostly by several times, and the index it stores in
the database is the smaller one on every collection. With vfts 0.7.0 a node also needs the least
memory: it searches Enron at full speed with a tenth of its index in memory and MS MARCO with a
quarter, where MongoDB Search, with the same memory, is 2.6 to 101 times slower. With vfts 0.8.0
vfts also writes faster: a stream of single documents through the broker's journal goes into the
table 2.6 to 3.7 times as fast as MongoDB inserts it, each write answered in about half a
millisecond, and batches of 100 or 1,000 documents 2.4 to 3.6 times as fast (level on MS MARCO at
100). Without the journal each write waits for a Vertica commit (about 12 ms). Index build is split: vfts is searchable sooner on three of the five
collections, MongoDB Search on two, and with vfts's optional merge into one segment MongoDB Search
completes the full build sooner; MongoDB Search also keeps the smaller copy on each search node.
MongoDB's built-in `$text` index is not a search engine for this kind of work: it can express a
third to two thirds of the queries, and answers in seconds.

**Minimum numbers for Vertica.** Every Vertica number here was measured on one machine with Vertica
26.3 on one node (and a split index on a 3-node Eon test cluster of small virtual machines). More
capacity comes for sure from more nodes, including Vertica's new compute-only nodes, and from more
memory: each node serves its own share of the searches; on the small Eon cluster three nodes
served 2.2 times the searches of one, and a split index in memory 2.3 times. Vertica 26.4 (not GA
yet) adds performance improvements that these numbers do not include.

## What was compared

| | Vertica + vfts | MongoDB Search | MongoDB `$text` |
|---|---|---|---|
| Version | Vertica 26.3.0-2 Enterprise, one node; vfts 0.6.0 (unfenced) | MongoDB 9.0.8 Community, replica set of one; mongot 1.79.1 | MongoDB 9.0.8 |
| Index | vfts segments in Vertica tables, memory-mapped node cache | Lucene, in mongot (a separate process, 16 GB heap, as Elasticsearch had) | a B-tree of (term, document) in WiredTiger |
| Ranking | BM25 (Lucene's formula) | BM25 (Lucene) | MongoDB's text score (term frequency) |
| How a search arrives | HTTP to vfts_broker, then a Unix socket to one `vfts.tserve` statement per user session | the MongoDB wire protocol to mongod, then gRPC to mongot | the MongoDB wire protocol |
| Documents | in Vertica tables; for serving: the document store or the table rows (vfts 0.6.0) | the collection (WiredTiger) | the collection |
| Consistency of search | live view: every committed row at once; snap view: as of the last refresh | eventually (mongot follows the change stream) | at once (in the write) |
| Security in this test | Vertica logins, grants on the index's views, localhost only | SCRAM users, keyfile, localhost only | the same |

The tests:

| Test | What it measures | The request |
|---|---|---|
| Full-text search | top 10 ids and scores | the 40 or 30 syntax queries of each set (words, phrases, `w/N`, prefixes, fuzzy, booleans), MS MARCO's 6,980 questions as plain text |
| Search and fetch | the same, with each hit's whole document | the same queries |
| A document by its id | one document | 20,000 ids sampled once from each collection, the same for both |
| Filters and facets (J1 to J4) | an attribute per document (a custodian, 150 values), as in the vfts benchmark | J1 add it to every document, J2 change it for 1%, J3 top 10 among 10 custodians on hold, J4 matches per custodian |
| Writes | new documents, one per request, acknowledged after commit | 20,000 documents with the texts of existing ones (32 clients), 2,000 (one client) |
| Freshness | from the start of a write until a search finds the new document | 20 documents, each with a word of its own |

## Results

### Full-text search

![Throughput, 32 clients](results/charts/throughput.svg)

Queries per second, 32 clients, one query per request (median of 3 rounds):

| Collection | vfts, tserve | MongoDB Search | MongoDB `$text` | Elasticsearch | OpenSearch | vfts / MongoDB Search |
|---|---:|---:|---:|---:|---:|---:|
| Enron (517,401 emails) | **6,832** | 2,236 | 7 | 3,902 | 3,881 | 3.06x |
| PubMed (932,746 abstracts) | **11,740** | 3,703 | 14 | 7,964 | 8,122 | 3.17x |
| MS MARCO (8,841,823 passages) | **3,218** | 1,207 | 4 | 2,729 | 2,907 | 2.67x |
| Wikipedia, Hebrew (300,000 articles) | **20,138** | 4,542 | 3 | 10,100 | 10,166 | 4.43x |
| Wikipedia, Arabic (300,000 articles) | **17,559** | 3,620 | 12 | 10,050 | 10,469 | 4.85x |

![Latency, one client](results/charts/latency.svg)

Mean ms per query, one client:

| Collection | vfts, tserve | MongoDB Search | MongoDB `$text` | Elasticsearch | OpenSearch |
|---|---:|---:|---:|---:|---:|
| Enron | **1.77** | 6.05 | 1,329.85 | 2.75 | 2.40 |
| PubMed | **1.01** | 4.04 | 765.51 | 1.30 | 1.07 |
| MS MARCO | **2.95** | 9.33 | 2,478.05 | 3.95 | 3.60 |
| Wikipedia, Hebrew | **0.58** | 3.40 | 2,784.97 | 1.09 | 1.06 |
| Wikipedia, Arabic | **0.66** | 3.98 | 939.45 | 1.07 | 1.09 |

- MongoDB Search is a Lucene index like Elasticsearch's and OpenSearch's, and finds the same
  documents ([Same answers](#same-answers)), but every search goes from mongod to mongot over gRPC
  and back, and mongot does not merge its index into one segment: it is slower than both engines.
- `$text` is measured on the queries it can express only (Enron 14 of 40, PubMed 15 of 40,
  Hebrew 20 of 30, Arabic 21 of 30; MS MARCO: the first 1,000 and 200 questions), one pass each:
  it scores every match and keeps no top-k bound, so a query of frequent words takes seconds.

### Same answers

| Collection | Matches (counts) vs vfts | Top 10, same scores at every rank, vs vfts / vs OpenSearch |
|---|---|---|
| Enron | 40 of 40 equal | 35 / 36 of 40 |
| PubMed | 40 of 40 equal | 37 / 38 of 40 |
| Wikipedia, Hebrew | 24 of 30 equal, 30 of 30 within 0.1% | 29 / 30 of 30 |
| Wikipedia, Arabic | 22 of 30 equal, 30 of 30 within 0.1% | 28 / 28 of 30 |
| MS MARCO | (6,980 questions) | 6,359 / 6,465 of 6,980; MRR@10 MongoDB Search 0.1812, vfts 0.1815, Elasticsearch 0.1815, OpenSearch 0.1813 |

- Scores are compared at a relative 1e-3: mongot's index statistics differ from a single Lucene
  segment by about 1e-4 (5.2502 against 5.2509), which reorders ties, not results.
- The few counts that differ in the Wikipedias (1 to 5 of thousands) are words that mongot's
  standard tokenizer and ICU's tokenizer split differently. The other differences are spans over
  expanded words and ties.
- `$text`: of the queries it can express, the counts differ from the other three systems (its own
  tokenizer, stemmer and stopwords, phrases as AND): Enron 3 of 14 equal ([results/answers.jsonl](results/answers.jsonl)).

### Search and fetch: the top 10 with their documents

The request a search page sends: the hits with their documents. MongoDB returns the documents in
the same `$search` pipeline. vfts returns them from the index's document store (`--docs store`)
or from the table's rows that its statement read when it started (`--docs input`); the third
column is plain SQL, a statement per request (`tsearch` joined to the table).

![Search and fetch](results/charts/fetch.svg)

| Collection | vfts, tserve + document store (per s) | vfts, docs input (per s) | MongoDB Search (per s) | vfts, one SQL statement (per s) | vfts, 1 client (ms) | MongoDB, 1 client (ms) |
|---|---:|---:|---:|---:|---:|---:|
| Enron | **6,499** | 6,498 | 2,192 | 452 | **1.92** | 6.41 |
| PubMed | 11,186 | **11,322** | 3,340 | 244 | 1.06 | 4.18 |
| MS MARCO | **3,494** | 3,214 | 682 | 92 | **2.95** | 15.34 |
| Wikipedia, Hebrew | 6,192 | **7,416** | 3,934 | 253 | **0.78** | 3.50 |
| Wikipedia, Arabic | **6,774** | 6,690 | 3,176 | 433 | **0.83** | 4.27 |

### A document by its id

MongoDB's home ground: `find` by `_id`. vfts answers it three ways: the broker reads the
document store itself while the user's `tserve` statement runs (`--docs direct`), the `tserve`
statement reads it (`--docs store` or `--docs input`), or plain SQL (a `SELECT ... WHERE doc_id =`
per request, or batches of whatever waits).

![Read by id](results/charts/get.svg)

| Collection | vfts, broker reads the store | vfts, tserve + store | vfts, docs input | MongoDB `find` | vfts, SQL each | vfts, SQL batches |
|---|---:|---:|---:|---:|---:|---:|
| Enron | **926,677** | 164,512 | 168,172 | 262,099 | 1,783 | 633 |
| PubMed | **1,060,906** | 230,457 | 233,266 | 278,833 | 1,652 | 444 |
| MS MARCO | **1,256,301** | 265,580 | 258,286 | 260,355 | 509 | 378 |
| Wikipedia, Hebrew | **756,413** | 102,569 | 103,492 | 243,648 | 1,041 | 551 |
| Wikipedia, Arabic | **824,282** | 126,374 | 127,364 | 244,533 | 1,741 | 880 |

Mean ms, one client: broker reads the store 0.011 to 0.017; MongoDB 0.025 to 0.026; tserve
0.028 to 0.039; plain SQL 4.6 to 18.5.

- **Why the store**: Vertica is a column store; a lookup of one long text by its id reads and
  decompresses a storage block of the text column, 5 to 18 ms however the statement is written
  (`=`, `IN`, `OR`, `UNION ALL` were all tried). MongoDB keeps whole documents, and finds one by
  `_id` in a B-tree. The document store gives vfts the same kind of structure: the texts in doc_id
  order, memory-mapped.
- **Why the broker's direct read is the fastest**: through `tserve` a read crosses one more
  socket and thread, which costs most on whole Wikipedia articles. The broker reads the store
  only while the user's `tserve` statement runs, which is Vertica's proof that the user may read
  the index ([--docs direct](#vfts_broker-options-docs-cache-dir-writers-write-batch)).
- **As of when**: the document store is a snapshot made by [refresh_docs](#refresh_docs); a row
  written after it is read by id after the next `refresh_docs` (search finds it at once through the
  live view). MongoDB's `find` returns the latest committed version. `--docs input` reads the table
  itself when the `tserve` statement starts.

### Filters and facets next to the text

![Filters and facets](results/charts/joins.svg)

| Collection | Test | vfts | MongoDB Search | Elasticsearch | OpenSearch |
|---|---|---:|---:|---:|---:|
| Enron | J1 add the attribute to every document (s, until searchable) | **0.505** | 27.3 | 231.5 | 240.1 |
| Enron | J2 change it for 1% of the documents (s) | 0.329 | **0.24** | 2.73 | 2.72 |
| Enron | J3 top 10 among the custodians on hold, 32 clients (per s) | **13,694** | 3,260 | 7,806 | 7,804 |
| Enron | J3, one client (ms) | **0.98** | 4.22 | 1.34 | 1.45 |
| Enron | J4 matches per custodian, 32 clients (per s) | **6,097** | 2,522 | 4,500 | 4,745 |
| Enron | J4, one client (ms) | **1.06** | 5.81 | 2.29 | 2.22 |
| MS MARCO | J1 (s) | **3.205** | 221.5 | 888.3 | 955.8 |
| MS MARCO | J2 (s) | **2.812** | 3.53 | 12.12 | 11.89 |
| MS MARCO | J3, 32 clients (per s) | 2,828 | 1,562 | 2,625 | **2,858** |
| MS MARCO | J3, one client (ms) | 3.77 | 8.40 | 3.95 | **3.63** |
| MS MARCO | J4, 32 clients (per s) | **2,280** | 48 | 136 | 118 |
| MS MARCO | J4, one client (ms) | **0.81** | 210.75 | 76.30 | 93.52 |

MongoDB Search keeps no answers between requests, so all four are compared with their caches off
(vfts `filter_cache=false, request_cache=false`; the engines' query and request caches off).
MongoDB: `updateMany` with a pipeline `$set` (J1, J2), until mongot has indexed every changed
document; `$search` with `compound.filter` `in` (J3); `$searchMeta` with a number facet, one
bucket per custodian (J4). vfts and the engines: as published by the vfts benchmark (vfts 0.4.1,
attributes).

### New documents: writes

![Writes](results/charts/writes_080.svg)

Documents per second, 32 clients (vfts 0.8.0, measured on 30 November with
[bench/writes/run_writes.sh](bench/writes/run_writes.sh); each collection from a fresh start of each
system, each system alone):

| Collection | Requests | MongoDB `insert` | vfts, after the commit | vfts `--journal`, into the table | vfts / MongoDB |
|---|---|---:|---:|---:|---:|
| Enron | one document each | 7,243 | 1,263 | **18,904** (all in the table 1.1 s after the start) | **2.6x** |
| Enron | 100 documents each | 13,433 | **31,714** | 31,143 | **2.4x** |
| Enron | 1,000 documents each | 11,045 | **39,801** | 27,371 | **3.6x** |
| MS MARCO | one document each | 5,849 | 1,337 | **21,575** (0.9 s) | **3.7x** |
| MS MARCO | 100 documents each | 49,845 | 41,199 | **50,981** | **1.0x** |
| MS MARCO | 1,000 documents each | 34,925 | **87,960** | 51,533 | **2.5x** |

| One client, ms per request | MongoDB `insert` | vfts, after the commit | vfts `--journal` |
|---|---:|---:|---:|
| Enron, one document | 1.52 | 12.32 | **0.57** |
| MS MARCO, one document | 1.12 | 12.31 | **0.54** |
| Enron, 1,000 documents | 522.07 | 78.24 | **9.26** |
| MS MARCO, 1,000 documents | 209.12 | 53.76 | **2.85** |

Every write is acknowledged once it is durable. MongoDB: `insert` with its default write concern
(majority, journaled: in its journal on disk). vfts, after the commit: the broker's write sessions
gather whatever arrives while a COPY runs into the next one (group commit), and answer after the
COPY committed; batches (100 or 1,000 documents) go through
[`POST /<index>/_bulk`](https://github.com/mogomo/vfts#vfts_broker-_bulk-and---journal-080).
vfts `--journal` (vfts 0.8.0): the broker answers once the documents are in its journal on disk
(fsync, as MongoDB), and copies them into the table behind it in large batches. Its rate in the
table is the documents of the run divided by the time until every one of them was in the table
(searchable through the live view), not the faster rate at which they were acknowledged (23,424 and
27,170 per second for one document per request).

- **One document per request:** with `--journal`, vfts puts 2.6 to 3.7 times as many documents per
  second into the table as MongoDB inserts, and answers a single write in about half a millisecond.
  Without the journal every request waits for a Vertica commit (about 12 ms, 1,263 to 1,337
  documents per second): that is the path to choose when the answer must mean "searchable now".
- **Batches:** with 100 or 1,000 documents per request vfts writes 2.4 to 3.6 times as many
  documents per second on Enron; on MS MARCO's short passages the two are level at 100 per request
  and vfts is 2.5 times faster at 1,000.
- MongoDB's rate varies from run to run on MS MARCO (one document per request: 5,849 here, 8,528 in
  a run the same day, 10,719 in the first benchmark); vfts with the journal is faster than each.
- More detail and every run: [results/summary.md](results/summary.md) ("New documents, measured
  again"), raw rows in `results/writes.jsonl`.

### Freshness: until a new document is found

![Freshness](results/charts/freshness.svg)

| System | write acknowledged (median ms) | searchable, from the start of the write (median ms) | worst of 20 (ms) |
|---|---:|---:|---:|
| vfts, live view | 17.5 | **25.4** | 45.4 |
| MongoDB Search | 2.8 | 801.2 | 881.4 |
| MongoDB `$text` | 2.5 | **3.1** | 5.7 |

vfts searches every committed row through the index's live view; MongoDB Search finds a document
after mongot read it from the collection's change stream; `$text` is updated in the write itself.

Measured again on 30 November (vfts 0.8.0, `--journal`): vfts **31.0 ms** median (worst of 20:
50.7 ms; the write acknowledged after 8.5 ms), MongoDB Search 802.2 ms, `$text` 9.1 ms
(`results/freshness_080.jsonl`). The journal adds a few milliseconds before the document is in
the table, and a search finds it as before: 26 times sooner than MongoDB Search.

### Index build and size

![Build time](results/charts/build.svg)

![Index size](results/charts/size.svg)

Seconds, the data already loaded. vfts is searchable when `create_index` returns; the merge into
one segment that the search tests used is optional (measured again today with vfts 0.6.0).
MongoDB Search: until the index is READY (mongot merges its segments in the background, with no
forced merge). The engines: bulk load, refresh and force merge, as published:

| Collection | vfts 0.6.0, searchable | MongoDB Search, ready | vfts 0.6.0 + merge into one segment | MongoDB `$text` | vfts 0.4.1 + merge, published | Elasticsearch | OpenSearch |
|---|---:|---:|---:|---:|---:|---:|---:|
| Enron | **31.1** | 35.9 | 60.6 | 69.5 | 65.3 | 90.1 | 52.8 |
| PubMed | **30.4** | 56.2 | 70.4 | 78.8 | 73.4 | 100.0 | 51.3 |
| MS MARCO | 167.3 | **114.7** | 341.5 | 286.4 | 376.8 | 214.3 | 207.2 |
| Wikipedia, Hebrew | 91.0 | **54.3** | 142.6 | 131.0 | 154.1 | 159.1 | 66.1 |
| Wikipedia, Arabic | 65.6 | 84.9 | 106.2 | 88.9 | 111.1 | 119.0 | **47.3** |

MB on disk:

| Collection | vfts index tables, stored in the database | MongoDB Search index | vfts node cache, per node | MongoDB `$text` index | MongoDB collection | vfts document store | Elasticsearch |
|---|---:|---:|---:|---:|---:|---:|---:|
| Enron | **289** | 357 | 599 | 776 | 373 | 925 | 1,226 |
| PubMed | **395** | 569 | 630 | 883 | 545 | 958 | 1,190 |
| MS MARCO | **1,599** | 2,424 | 2,787 | 2,513 | 1,700 | 2,980 | 4,119 |
| Wikipedia, Hebrew | **745** | 1,127 | 1,233 | 1,904 | 1,049 | 1,925 | 2,279 |
| Wikipedia, Arabic | **525** | 593 | 933 | 1,298 | 586 | 1,471 | 1,588 |

**Build: split.** vfts makes its index searchable sooner on three of the five collections (Enron,
PubMed, Arabic Wikipedia: 1.2 to 1.8 times), MongoDB Search on two (MS MARCO and Hebrew Wikipedia:
1.5 and 1.7 times). With vfts's merge into one segment, MongoDB Search completes the full build
1.25 to 3 times sooner. **Size: split.** The index vfts stores in the database (its index tables,
what a backup holds and, in Eon mode, what every subcluster loads from communal storage) is the
smaller one on every collection: 66 to 89% of the MongoDB Search index. The copy each node
searches from, vfts's memory-mapped node cache, is the larger one: the MongoDB Search index is 60
to 91% of it. The document store is the text again, uncompressed: MongoDB keeps its
documents once, compressed (373 MB for Enron against 925 MB), so for reads by id vfts pays in disk
what it gains in speed. Loading the documents: MongoDB `insert_many` from 8 processes, 13 s
(Enron) to 236 s (MS MARCO); the vfts benchmark's single COPY of the same files 17 s and 275 s.

### When the index does not fit in memory

Both systems search memory-mapped index files: what a search needs in RAM is the system's own
memory plus the part of the index that queries touch, kept by the operating system's file cache.
What if a node has less memory than its index? Each system ran in its own Linux cgroup without
swap, with its file cache limited to a budget: 100%, 50%, 25% and 10% of the vfts node cache of
the collection (the larger of the two indexes, so both get the same bytes). Every level starts
cold (the file cache emptied). The search tests are those of [Full-text search](#full-text-search).
vfts 0.7.0 is the release that needs less memory ([vfts 0.7.0](#vfts-070-memory-and-the-split-index));
the other tests use vfts 0.6.0.

![Enron, less memory than the index](results/charts/memlimit_enron.svg)

![MS MARCO, less memory than the index](results/charts/memlimit_msmarco.svg)

Queries per second, 32 clients:

| Budget | Enron: vfts 0.7.0 | vfts 0.6.0 | MongoDB Search | MS MARCO: vfts 0.7.0 | vfts 0.6.0 | MongoDB Search |
|---|---:|---:|---:|---:|---:|---:|
| unlimited | **7,610** | 7,071 | 2,543 | **3,494** | 3,354 | 1,324 |
| 100% | **7,397** | 6,939 | 2,596 | **3,599** | 3,552 | 1,447 |
| 50% | **7,267** | 6,912 | 2,598 | **3,588** | 3,553 | 1,450 |
| 25% | **7,242** | 6,931 | 72 | **3,518** | 830 | 1,371 |
| 10% | **7,257** | 10 | did not finish | **883** | 86 | 42 |

Budgets: Enron 599, 300, 150 and 60 MB; MS MARCO 2,787, 1,394, 697 and 279 MB.

Mean ms per query, one client:

| Budget | Enron: vfts 0.7.0 | vfts 0.6.0 | MongoDB Search | MS MARCO: vfts 0.7.0 | vfts 0.6.0 | MongoDB Search |
|---|---:|---:|---:|---:|---:|---:|
| unlimited | **1.65** | 1.71 | 5.76 | **2.96** | 2.99 | 8.86 |
| 25% | **1.70** | 1.70 | 20.60 | **3.12** | 4.13 | 10.35 |
| 10% | **1.56** | 9.31 | 166.73 | **10.78** | 13.72 | 39.73 |

![File cache held](results/charts/memlimit_held.svg)

The file cache each system held while it searched without a limit (32 clients, MB): Enron vfts
0.7.0 **50**, vfts 0.6.0 241, MongoDB Search 396; MS MARCO **685**, 1,299 and 846.

- **vfts 0.7.0 needs little memory.** Enron at full speed with a tenth of its node cache (60 MB);
  MS MARCO at full speed with a quarter (697 MB), and at a tenth still 883 queries per second,
  21 times MongoDB Search at the same budget. Without a limit it holds 50 and 685 MB, the least of
  the three.
- **vfts 0.6.0** falls at 25% on MS MARCO (830) and at 10% on Enron (10). 0.7.0 reads only the
  pages its searches use.
- **MongoDB Search** keeps its speed down to 50% on Enron and 25% on MS MARCO, then falls: at 25%
  on Enron it reads 327 GB from disk in one run, and at 10% its 32-client run does not finish
  (requests time out; one client: 167 ms per search).
- Every row is clean: no failed request and no disk I/O timeout during the run (each run counts
  the kernel's disk timeouts; see [Method](#method)). All numbers in
  [results/summary.md](results/summary.md), with the MB each run read from disk.

### Calibration

The Elasticsearch, OpenSearch and earlier vfts numbers are those published by the vfts benchmark
on this machine. The vfts search tests, run again today (3 rounds, the same requests and broker
settings), give the same numbers:

| Collection | 32 clients, published | 32 clients, today | one client, published (ms) | one client, today (ms) |
|---|---:|---:|---:|---:|
| Enron | 6,832 | 6,990 | 1.77 | 1.73 |
| PubMed | 11,740 | 11,615 | 1.01 | 1.02 |
| MS MARCO | 3,218 | 3,204 | 2.95 | 2.97 |
| Wikipedia, Hebrew | 20,138 | 20,546 | 0.58 | 0.55 |
| Wikipedia, Arabic | 17,559 | 17,891 | 0.66 | 0.61 |

Within 2% (32 clients) and 8% (one client), in both directions: the published numbers hold.

## Where MongoDB wins, and why

- **Single-document writes when each must be committed in Vertica before the answer** (vfts
  without `--journal`): MongoDB answers in 1.1 to 1.5 ms and accepts 4 to 6 times as many per
  second (7,243 against 1,263 on Enron), because a Vertica commit is a catalog transaction.
  vfts 0.8.0's journal answers the way MongoDB does (once the write is on disk) and is then
  faster ([New documents](#new-documents-writes)).
- **A small partial update** (J2 on Enron, 5,174 documents): 0.24 s against 0.33 s. `$set` of one
  field of a document is what MongoDB is made for; vfts copies the attribute column again. On MS
  MARCO (88,419 documents) vfts is faster again (2.8 s against 3.5 s).
- **Reads by id through tserve on long documents.** 243,648 against 102,569 per second on the
  Hebrew Wikipedia: each read crosses one more socket, with the whole article. The broker's
  direct read (756,413) is the answer for that.
- **Freshness through `$text`**: 3 ms, but `$text` is not usable for this kind of search
  (seconds per query, a third to two thirds of the queries).
- **The full index build, and the copy on each search node**: including vfts's optional merge
  into one segment, MongoDB Search completes the build 1.25 to 3 times sooner (MS MARCO 115 s
  against 342 s), and on the two collections where it is searchable sooner (MS MARCO, Hebrew
  Wikipedia) by 1.5 and 1.7 times. The index it searches from is 60 to 91% of vfts's node cache.
  The document store vfts uses for fast reads by id (optional) is the text again, uncompressed,
  where MongoDB keeps its documents once, compressed.
- **Load**: inserting the documents (8 processes, `insert_many`) took 13 s (Enron) to 236 s
  (MS MARCO); vfts's benchmark loaded the same files with one COPY each (17 s and 275 s).

## Where Vertica wins, and why

- **Search**: 2.7 to 4.9 times the queries per second and 3 to 6 times lower latency than
  MongoDB Search. A `tserve` statement searches in the database process, with the index
  memory-mapped and one segment, and no hop to another process per search.
- **Search with its documents**: 1.6 to 5.1 times. MongoDB looks up each hit's document in the
  collection after mongot answered; vfts reads it from a memory-mapped store in doc_id order.
- **A document by its id**, through the broker's direct read: 3.1 to 4.8 times the reads per
  second, and 0.011 to 0.017 ms against 0.025 ms with one client.
- **Facets over all matches** (J4): 48 times on MS MARCO (counting every match of a question per
  custodian: 0.81 ms against 211 ms); 2.4 times on Enron.
- **Adding data next to the text** (J1): 54 times (Enron) and 69 times (MS MARCO). The
  attribute is a column, not a field of every document that the search index must index again.
- **Writes** (vfts 0.8.0): with the broker's journal, single documents go into the table 2.6 to
  3.7 times as fast as MongoDB inserts them, each answered in about half a millisecond; batches of
  100 or 1,000 documents through `_bulk` 2.4 to 3.6 times as fast (level on MS MARCO at 100).
- **Freshness**: a committed row is found at once (25 ms from the start of the write), against
  0.8 s for MongoDB Search: 32 times sooner.
- **The stored index**: the index vfts keeps in the database is 66 to 89% of the size of the
  MongoDB Search index, on all five collections, and it is searchable sooner on three of them
  (1.2 to 1.8 times). In Eon mode that one stored copy serves every subcluster.
- **Less memory than the index** (vfts 0.7.0): full speed on Enron with a tenth of the node cache
  in memory (7,257 queries per second, where MongoDB Search did not finish), on MS MARCO with a quarter
  (3,518 against 1,371), and 883 against 42 with a tenth: vfts reads only the pages its searches
  use.

## What was built for Vertica (vfts 0.6.0)

Four additions in vfts 0.6.0, for the work a document database is chosen for. Each entry follows the layout of the vfts README: what it does, syntax,
parameters, returns, privileges, and a real example. The examples run on the example table of
the vfts README (schema `ex`, index `notes`; `scripts/examples.sh` in vfts prints them all).

| What | Why | Where |
|---|---|---|
| A **document store** per index in each node's cache | reads by id and searches with their documents without a SQL statement each | `CALL vfts.refresh_docs`, `CALL vfts.drop_docs` |
| `tserve` serves documents | gets and searches with documents through the user's own Vertica session | `tserve` request kinds 3 and 4, parameter `docs` |
| `vfts_broker` endpoints | the HTTP side of it, and writes | `POST /<index>/_mget`, `_search` with `"fetch": true`, `POST /<index>/_doc` |
| `vfts_broker` options | choose where documents come from, and how writes are committed | `--docs store \| direct \| input`, `--cache-dir`, `--writers`, `--write-batch` |
| `vfts_cli terms` | the terms a pattern or a stem expands to (used to give MongoDB the same expansions) | `vfts_cli terms <cache> <index> <kind> <word>` |

Which way to serve documents:

| `--docs` | Documents come from | Current as of | Row access policies | Cost | Best for |
|---|---|---|---|---|---|
| `store` (default) | the document store, read by the `tserve` statement | the last `refresh_docs` | refused (open indexes only) | the store on disk (the text once), `refresh_docs` after changes | most uses |
| `direct` | the document store, read by the broker itself | the last `refresh_docs` | refused (open indexes only) | as `store` | the most reads by id per second |
| `input` | the source table's rows, read by the `tserve` statement when it starts | the start of the statement (live tail included) | **applied** (the user's own SELECT) | reading every document at each start (8 to 76 s here), its memory | tables with row access policies, no store to maintain |

### refresh_docs

Copies the text of every document of an index's source table into the index's document store,
on each node of the session's subcluster: a file of the texts in doc_id order
(`<catalog>/vfts/<index>/docs_store.vfd`), memory-mapped by its readers. The store is a snapshot:
rows changed after it are not in it until the next `refresh_docs` (`tserve` returns a hit of the
live tail without its text, and a read by id of a new row does not find it).

**Syntax**

    CALL vfts.refresh_docs ( 'index' )

**Arguments**

| Argument | Meaning |
|---|---|
| index | the index name |

**Returns**

0. A `NOTICE` says how long it took.

**Privileges**

As `create_index`: superuser, or the owner of the source table with write access to the `vfts`
tables. The internal function it runs, `vfts.tdocs`, is not granted to users.

**Restrictions**

One node in this version (on a cluster each node would need every document: use `--docs input`
there). An index with access policies is refused (use `--docs input`).

**Example**

```sql
CALL vfts.refresh_docs('notes');
   NOTICE 2005:  vfts: document store of index notes written in 0.0 s
    refresh_docs 
   --------------
               0
   (1 row)
```

Time and size on the benchmark's collections:

| Collection | time (s) | size (MB) |
|---|---:|---:|
| Enron | 4.1 | 925 |
| PubMed | 8.5 | 958 |
| MS MARCO | 57.3 | 2,980 |
| Wikipedia, Hebrew | 10.3 | 1,925 |
| Wikipedia, Arabic | 7.6 | 1,471 |

### drop_docs

Removes the document store of an index from the nodes of the session's subcluster. The index and
its source table are not touched; `drop_index` removes the store too.

**Syntax**

    CALL vfts.drop_docs ( 'index' )

**Privileges**

As [refresh_docs](#refresh_docs).

**Example**

```sql
CALL vfts.drop_docs('notes');
   NOTICE 2005:  vfts: document store of index notes removed on 1 nodes
    drop_docs 
   -----------
            0
   (1 row)
```

### tserve: documents (request kinds 3 and 4, parameter docs)

`vfts.tserve` is the long statement that answers a user's searches over a channel to
`vfts_broker` (vfts README, "tserve and vfts_broker"). vfts 0.6.0 adds two request kinds and a
parameter. They are not typed by hand: `vfts_broker` writes the statement and the frames.

**Syntax** (as the broker writes it)

    -- docs='store' (default): the view only
    SELECT vfts.tserve ( * USING PARAMETERS index='index', endpoint='...', token='...' [, docs='store'] ) OVER ()
    FROM schema.index_snap

    -- docs='input': the view and the source table's documents, as rows of kind 'S'
    SELECT vfts.tserve ( * USING PARAMETERS index='index', endpoint='...', token='...', docs='input' ) OVER ()
    FROM ( SELECT * FROM schema.index_snap
           UNION ALL SELECT NULL, NULL, doc_id, body, NULL, 'S', NULL FROM schema.table ) v

**Parameters** (new)

| Parameter | Default | Meaning |
|---|---|---|
| docs | `store` | `store`: documents from the document store, as mapped when the statement started (an index without access policies); `input`: documents from the `'S'` rows of the input, kept in memory while the statement runs (current as of its start; read with the user's own `SELECT`, so row access policies apply) |

**Request kinds** (new; the frame format is in `src/udx/tserve.cpp`)

| Kind | Request | Answer |
|---|---|---|
| 3, get | doc_ids separated by commas | the documents found: `(doc_id, 0, text)` each; ids not found are left out |
| 4, search and fetch | a query (with `k`, `filter` as for a search) | the hits with their texts: `(doc_id, score, text)` |

The view's access token is required as before: `'S'` rows alone do not make an input. Answers of
kinds 3 and 4 are never kept in the statement's answer cache (only counts are).

### vfts_broker: endpoints _mget, _search with fetch, _doc

**Syntax**

    POST /<index>/_mget    {"ids": [<doc_id>, ...]}
                           -> {"docs": [{"id": <doc_id>, "body": "<text>"}, ...]}       (ids not found are left out)
    POST /<index>/_search  {"query": "...", "fetch": true [, "k": n] [, "filter": "..."]}
                           -> {"hits": [{"id": <doc_id>, "score": <s>, "body": "<text>"}, ...]}
    POST /<index>/_doc     {"id": <doc_id>, "body": "<text>"}
                           -> {"result": "created", "id": <doc_id>, "took": <ms of the COPY>, "batch": <documents in it>}

- In `--mode serve`, `_mget` and `fetch` are answered from the documents of `--docs` (above);
  in `--mode sql`, by SQL: `SELECT ... WHERE doc_id IN (...)` for the waiting gets, `tsearch`
  joined to the table for searches with their documents.
- `_doc` adds a row to the index's source table: the broker's write sessions (`--writers`) take
  every document that waits, up to `--write-batch`, into one `COPY ... FROM STDIN`, which commits;
  each request is answered when its COPY committed. The row is found at once through the live
  view, and is in the index after the next `refresh_index`. Vertica checks the user's `INSERT`
  privilege; a rejected row fails its whole COPY.
- Every request runs as the user of its HTTP Basic credentials, in that user's own Vertica
  sessions, as the broker's searches do.

**Examples** (real output; the broker on the example table)

```
build/tools/vfts_broker --port 9398 --schema ex --mode serve --docs store &
curl -s -XPOST localhost:9398/notes/_mget -d '{"ids": [1, 4, 99]}'
   {"docs": [{"id": 1, "body": "The supplier shall indemnify the buyer under this contract."}, {"id": 4, "body": "Holmes' notes on the Baskerville case."}]}
curl -s -XPOST localhost:9398/notes/_search -d '{"query": "indemn*", "fetch": true, "k": 2}'
   {"hits": [{"id": 1, "score": 1, "body": "The supplier shall indemnify the buyer under this contract."}, {"id": 2, "score": 1, "body": "Contract renewal: indemnity terms unchanged, payment within 30 days."}]}
```

```
build/tools/vfts_broker --port 9397 --schema ex --mode sql --view live &
curl -s -XPOST localhost:9397/notes/_doc -d '{"id": 7, "body": "Signed contract: the indemnity clause is final."}'
   {"result": "created", "id": 7, "took": 8.862, "batch": 1}
curl -s -XPOST localhost:9397/notes/_search -d '{"query": "\"indemnity clause\""}'
   {"took": 7.138, "batch": 1, "hits": [{"id": 7, "score": 1.16413652896881}]}
```

What the output shows: `_mget` returns documents 1 and 4 and leaves out 99, which does not exist.
`"fetch": true` returns the two best hits (`k` 2) with their text in the same answer. `_doc`
acknowledges document 7 after its COPY committed (8.9 ms, alone in its batch), and the next search
already finds it, because this broker searches the live view (`--view live`): no refresh between
the write and the search.

### vfts_broker options: docs, cache-dir, writers, write-batch

**Syntax**

    build/tools/vfts_broker --port port --schema schema --mode serve
                            [--docs store | direct | input] [--cache-dir <the node cache directory>]
                            [--writers n] [--write-batch n] ...

| Option | Default | Meaning |
|---|---|---|
| `--docs store` | yes | `tserve` reads the document store (made by `refresh_docs`) |
| `--docs direct` | | the broker reads the document store itself, in the HTTP connection's thread, for a user while one of that user's `tserve` statements on the index runs (Vertica accepted the user's login and `SELECT` on the index's view for it), and only for an index whose access mode is open; checked again every 200 ms. Needs `--cache-dir` |
| `--docs input` | | each `tserve` statement reads the source table's documents when it starts (`docs='input'`): no store, row access policies applied; the statement starts after it read them (Enron 8 s, MS MARCO 76 s) and keeps them in memory |
| `--cache-dir` | | the node cache directory (`<catalog>/vfts`), for `--docs direct` |
| `--writers` | 1 | `_doc`: write sessions per user and index; each runs its own group-commit COPY |
| `--write-batch` | 4096 | `_doc`: documents per COPY at most |

**Examples** (real output)

```
build/tools/vfts_broker --port 9398 --schema ex --mode serve --docs direct --cache-dir <catalog>/vfts &
curl -s -XPOST localhost:9398/notes/_mget -d '{"ids": [1, 4, 99]}'
   {"docs": [{"id": 1, "body": "The supplier shall indemnify the buyer under this contract."}, {"id": 4, "body": "Holmes' notes on the Baskerville case."}]}

build/tools/vfts_broker --port 9398 --schema ex --mode serve --docs input &
curl -s -XPOST localhost:9398/notes/_mget -d '{"ids": [1, 4, 99]}'
   {"docs": [{"id": 1, "body": "The supplier shall indemnify the buyer under this contract."}, {"id": 4, "body": "Holmes' notes on the Baskerville case."}]}
```

The same request gives the same documents from each source: `direct` from the store, read by the
broker itself; `input` from the table's rows, read by the `tserve` statement when it started (so a
row access policy of the table applies, and no `refresh_docs` is needed).

The benchmark's settings: `--mode serve` (and `--docs direct --cache-dir ...` for the direct
reads), `--mode sql --sessions 32 --max-batch 1` for one SQL statement per request,
`--mode sql --sessions 8 --max-batch 256` for SQL batches, `--writers 1` and `--writers 4`.

### vfts_cli terms

The terms of an index's dictionary that a prefix, wildcard or fuzzy word matches, or that share
a word's stem group, one per line, fewest edits first, then most documents. The benchmark uses it
to give MongoDB Search the same words vfts searches where MongoDB has no form for them: its
`span` operator takes terms of one field only, so a `w/N` with a prefix inside, or with a stemmed
word on the exact field, is written as a `span.or` of these terms.

**Syntax**

    vfts_cli terms <cache_dir> <index> prefix | wildcard | fuzzy | stem <word> [--edits N]

**Example** (Enron)

```
build/tools/vfts_cli terms <catalog>/vfts enron stem committee
   committee
   committees
   committee's
build/tools/vfts_cli terms <catalog>/vfts enron prefix indemn | head -5
   indemnity
   indemnification
   indemnify
   indemnities
   indemnified
```

`stem committee`: the words of Enron's dictionary in the stem group of *committee*, the words a
stemmed search for it matches. `prefix indemn`: the words `indemn*` expands to, the most frequent
first (here the first five). The benchmark writes these words into MongoDB's `span` queries where
`$search` cannot express the pattern itself.

## vfts 0.7.0: memory and the split index

Two improvements in vfts 0.7.0, for nodes with less memory than their index
([When the index does not fit in memory](#when-the-index-does-not-fit-in-memory)):

| What | Why | How |
|---|---|---|
| Less memory | a node searches at full speed with only the part of the index its searches touch in memory | nothing to set: install vfts 0.7.0 (`git pull && ./install.sh`; indexes need no rebuild) |
| A split index | an index larger than one node's memory, served from the memory of all the nodes of a subcluster | `vfts_broker --split <address>:<port>`, or the parameter `split_nodes` in SQL |

### Less memory

**Why**: the node cache of an index is memory-mapped, and a node keeps in memory what its searches
read. vfts 0.7.0 reads only those pages, in large reads, so a node with less memory than its index
keeps searching at full speed as long as the part its searches touch fits.

**Usage**: nothing to call. On a slow disk, after a restart, read the node cache once in order, so
that the first searches do not read their pages one at a time:

    cat <catalog>/vfts/<index>/* > /dev/null

**Result** (32 clients, the file cache of Vertica held to a share of the node cache):

| | vfts 0.6.0 | vfts 0.7.0 |
|---|---:|---:|
| MS MARCO, a quarter in memory (697 of 2,787 MB) | 830 q/s | **3,518 q/s** |
| MS MARCO, a tenth (279 MB) | 86 q/s | **883 q/s** |
| Enron, a tenth (60 of 599 MB) | 10 q/s | **7,257 q/s** |
| Memory held while searching, no limit (Enron, MS MARCO) | 241, 1,299 MB | **50, 685 MB** |

### A split index: vfts_broker --split, split_nodes

**Why**: every node of a cluster holds and, by default, searches every segment of an index, so a
second node adds speed, not memory. Split, each node of the subcluster searches only its own
share of the segments (the largest first, each to the node with the fewest bytes so far), and the
broker merges their answers. Each node still reads the dictionary of every segment, so the scores
are those of the whole index: the merged top 10 equals the unsplit top 10, scores included.

**Syntax**

    build/tools/vfts_broker --port port --schema schema --mode serve --split <address>:<port> [options]

    SELECT doc_id, score
    FROM (SELECT vfts.tsearch ( r.* USING PARAMETERS index='index', query='query', k=n,
                                split_nodes='node,node,...' ) OVER (PARTITION NODES)
          FROM (SELECT /*+SYNTACTIC_JOIN*/ s.* FROM schema.index_snap s
                CROSS JOIN /*+DISTRIB(B,L)*/ (SELECT vfts.tnode(k) OVER (PARTITION NODES) FROM vfts.probe) p) r) x
    ORDER BY score DESC, doc_id
    LIMIT n;

| Option or parameter | Meaning |
|---|---|
| `--split <address>:<port>` | the broker also listens on this numeric address of its own node; the `tserve` statement then runs on every node of the subcluster, each part connects there, every request goes to all of them and the answers are merged |
| `split_nodes` | in SQL (`tsearch`, `tcount`, `tmatch`): the nodes that share the index, all the nodes of the subcluster; every node searches the segments it owns, `OVER (PARTITION NODES)`; the outer `ORDER BY ... LIMIT` merges |

The broker serves `_search` and `_count` of a split index (not `"fetch"`, `_mget` or `"by"` in this
version). Keep the `--split` port on the cluster's own network. The full reference: the vfts
README, "A split index".

**Example**

On a subcluster of three nodes (the example table of the vfts README, two segments), real output:

```
ADDR=$(vsql -X -A -t -c "SELECT node_address FROM v_catalog.nodes WHERE node_name = (SELECT node_name FROM v_monitor.current_session)")
build/tools/vfts_broker --port 9399 --schema ex --mode serve --split $ADDR:9401 &
curl -s -XPOST localhost:9399/notes/_search -d '{"query": "contract* OR cap", "k": 3}'
   {"hits": [{"id": 6, "score": 1.76259649}, {"id": 1, "score": 1}, {"id": 2, "score": 1}]}
curl -s -XPOST localhost:9399/notes/_count -d '{"query": "contract*"}'
   {"count": 4}
curl -s -XPOST localhost:9399/notes/_count -d '{"query": "contract*", "by": "owner"}'
   {"error": "not served for a split index in this version (counts by a value, gets, fetch)"}
```

The split broker returns the same hits and scores as one node with the whole index (6, then 1 and
2), and the same count; a count by an attribute is refused in this version.

**Result** (Eon, nodes of 2 cores and 15 GB):

| | one node | split over 3 nodes |
|---|---:|---:|
| 300,000 MS MARCO passages (in memory everywhere), 8 clients | 354 q/s | **821 q/s** |
| MS MARCO 8 times (70.7 million passages, 23.8 GB node cache, about 12.5 GB of memory per node), 6 clients | 0.22 q/s, 12.5 GB in memory | **0.25 q/s, 9.5 GB in memory per node** (replicated on 3 nodes: 0.49 q/s, 12.0 to 12.5 GB each) |

![A split index on 3 Eon nodes](results/charts/eon_split.svg)

On the large index every configuration is limited by the cluster's disks (about 130 random reads
per second per node): three replicated nodes have three times the reads of one, while each node of
a split index also reads every segment's dictionary. There a split gives the memory back (a third
less per node) more than speed; with the index in memory it gives speed (2.3 times one node).

## vfts 0.8.0: writes

Two additions to `vfts_broker` in vfts 0.8.0, for the write tests ([New documents](#new-documents-writes)):

| What | Why | How |
|---|---|---|
| `_bulk` | many new documents in one request, the way applications load data: one COPY, one commit | `POST /<index>/_bulk {"docs": [{"id": <doc_id>, "body": "<text>"}, ...]}` |
| `--journal` | a write answered once it is on disk, as a database with a write-ahead log answers it, without waiting for a Vertica commit; the documents go into the table in large batches behind it | `vfts_broker ... --journal <absolute directory>` |

The SQL functions and the indexes do not change. Full reference (every rule, the restart, refused
rows): [vfts README, _bulk and --journal](https://github.com/mogomo/vfts#vfts_broker-_bulk-and---journal-080).

### _bulk

**Syntax**

    POST /<index>/_bulk    {"docs": [{"id": <doc_id>, "body": "<text>"}, ...]}
                           -> {"result": "created", "count": <documents>, "took": <ms>, "batch": <documents in the COPY>}

The documents go into the index's source table with one `COPY` (together with whatever else
waits, up to `--write-batch` documents), which commits; the answer comes after the commit (with
`--journal`: once in the journal). Other keys of a document are ignored. The user of the request's
HTTP Basic credentials writes, with Vertica's grants.

**Example**

```
build/tools/vfts_broker --port 9397 --schema ex --mode sql --view live &
curl -s -XPOST localhost:9397/notes/_bulk -d '{"docs": [{"id": 8, "body": "Invoice 8: payment received."}, {"id": 9, "body": "Invoice 9: payment overdue."}]}'
   {"result": "created", "count": 2, "took": 7.006, "batch": 2}
curl -s -XPOST localhost:9397/notes/_count -d '{"query": "invoice AND payment"}'
   {"took": 11.554, "batch": 1, "count": 2}
```

### --journal

**Syntax**

    build/tools/vfts_broker --port port --schema schema [--mode sql | serve]
                            --journal <absolute directory> [--writers n] [--write-batch n] ...

`_doc` and `_bulk` are answered with `"journaled": true` once the documents are written to the
journal and `fdatasync`ed (every request that waits shares one fsync). The write sessions copy them
into the table behind it; a document is searchable once its COPY committed (in the benchmark about
a second after a run of 20,000 began, 31 ms for a single document). The user's `INSERT` privilege
and the text column's length are checked before anything is answered. At the start, the broker
copies what is left in the journal into the tables, leaving out the doc_ids already there.

**Example**

```
build/tools/vfts_broker --port 9396 --schema ex --mode sql --view live --journal /tmp/vfts_journal &
curl -s -XPOST localhost:9396/notes/_doc -d '{"id": 10, "body": "Journal entry: the indemnity cap was raised."}'
   {"result": "created", "id": 10, "journaled": true, "took": 0.011, "batch": 1}
curl -s -XPOST localhost:9396/notes/_search -d '{"query": "\"indemnity cap\""}'
   {"took": 7.335, "batch": 1, "hits": [{"id": 6, "score": 1.12794673442841}, {"id": 10, "score": 1.06031513214111}]}
```

## The benchmark tools

Everything runs from this repository, on the database machine, with Python 3 (standard library
and `pymongo`) and `libmongoc`.

| Tool | What it does | Usage |
|---|---|---|
| `tools/mongoload.c` | closed-loop load generator for MongoDB (libmongoc), the counterpart of vfts's `httpload`: the same runs, timing and output | `MONGO_URI=... build/mongoload <requests> [--clients 32] [--warmup 1] [--repeat 3] [--times FILE] [--trace FILE] [--seconds S]`; request lines `bench<TAB>{command}`; `--trace`: one line per request (end time in ms since the Unix epoch, ms, run, client, ok), for timelines; `--seconds`: one run of S seconds, the clients going round the requests |
| `bench/mongo/load_mongo.py` | loads a prepared collection (the vfts benchmark's `docs.dat`) into MongoDB, 8 processes, `insert_many` | `python3 -I bench/mongo/load_mongo.py enron` |
| `bench/mongo/indexes.py` | the MongoDB Search index (analyzers equivalent to the engines') and the `$text` index, timed | `python3 -I bench/mongo/indexes.py enron search \| text \| definition` |
| `bench/mongo/text_times.py` | the `$text` build times from MongoDB's log | `python3 -I bench/mongo/text_times.py` |
| `bench/mongo/translate.py` | vfts's parsed queries into `$search` and `$text` requests; runs them once for their answers | `python3 -I bench/mongo/translate.py enron queries.tsv --kind search --dump out.req --min 20000` or `--run out.run` |
| `bench/mongo/join_mongo.py` | J1 to J4 on MongoDB | `python3 -I bench/mongo/join_mongo.py enron queries.tsv` |
| `bench/mongo/run_throughput.sh` | search throughput and latency of `$search` and `$text` | `bench/mongo/run_throughput.sh 3` |
| `bench/mongo/run_hometurf.sh` | fetch, reads by id, J3/J4, writes, freshness on MongoDB | `bench/mongo/run_hometurf.sh 3` |
| `bench/vertica/run_vfts.sh` | calibration, document stores, fetch, reads by id (all paths), docs input, writes, freshness on vfts | `bench/vertica/run_vfts.sh 3` |
| `bench/vertica/build_vfts.sh` | the vfts index build with today's vfts | `bench/vertica/build_vfts.sh` |
| `bench/hometurf.py` | the requests of the home-ground tests, the same ids and texts for both | `python3 -I bench/hometurf.py enron` |
| `bench/freshness.py` | time until a new document is found | `python3 -I bench/freshness.py mongo enron` / `vfts enron --port 9301 --search-port 9302` |
| `bench/compare.py`, `bench/answers.py` | same answers, query by query | `python3 -I bench/answers.py` |
| `bench/memlimit/run_memlimit.sh` | search with less memory than the index: each system in a cgroup without swap, its file cache held to a budget (100, 50, 25, 10% of the vfts node cache), cold start per level, 32 clients and one client; one JSON line per run (q/s, ms, file cache held, MB read from disk, memory stalls, disk timeouts) | `bench/memlimit/run_memlimit.sh vfts \| mongo`; environment `MEM_SETS` (`enron msmarco`), `MEM_LEVELS` (`none 1.0 0.5 0.25 0.1`), `MEM_VARIANT` (a label for the vfts build), `VFTS` (its directory), `MEM_RES` (results file), `MEM_REQ32` (requests of a limited 32-client run, 4,000) |
| `bench/writes/make_writes.py` | the write requests of `run_writes.sh`, the same documents for both: one per request (20,000), 100 and 1,000 per request (200,000 each, the 20,000 texts ten times with new ids); every file starts with a request that writes nothing (the load generators send the first request once per client to connect) | `python3 -I bench/writes/make_writes.py enron` (needs `out/ht/write_enron.mongo.req` of `bench/hometurf.py`) |
| `bench/writes/run_writes.sh` | new documents on both systems, one system at a time, each collection from a fresh start: MongoDB `insert`; vfts after the commit (`_doc`, `_bulk`) and with `--journal` (and the time until all are in the table); 32 clients and one client; then freshness with the journal. Between runs: the new documents removed, the database's processes and the disk quiet | `bench/writes/run_writes.sh`; environment `WR_SETS` (`enron msmarco`), `WR_STEPS` (`mongo vfts`), `VFTS` (the vfts 0.8.0 directory), `WR_JOURNAL` (journal directory), `WR_DISK` (the disk of the idle check); results `results/writes.jsonl`, `results/freshness_080.jsonl` |
| `bench/report.py` | `results/summary.md` and every chart | `python3 -I bench/report.py` |

**Example**: one test by hand, MongoDB and vfts, Enron, 32 clients:

```
python3 -I bench/mongo/translate.py enron ~/vfts/bench/queries/enron_x25.tsv --kind search --dump out/s.req --min 20000
MONGO_URI="mongodb://admin:<password>@127.0.0.1:27017/?directConnection=true&authSource=admin" build/mongoload out/s.req --clients 32
   {"client": "mongoload", "requests": 20000, "clients": 32, "errors": 0, "client_ms": {"mean": 11.255, ...}, "qps_best": 2487.6}

~/vfts/build/tools/vfts_broker --port 9300 --schema bench --mode serve --param "mode='stem'" --param max_expansions=100000 &
python3 -I ~/vfts/bench/plan_c/mkreq.py enron ~/vfts/bench/queries/enron_x25.tsv out/v.req --min 20000
~/vfts/build/tools/httpload 9300 out/v.req --clients 32 --repeat 3
   {"client": "httpload", "port": 9300, "requests": 20000, "clients": 32, "errors": 0, "client_ms": {"mean": 3.602, ...}, "qps_best": 7352.3}
```

**Example**: the write tests of vfts 0.8.0 (MongoDB and Vertica installed, `VSQL_*` in the
environment or in `~/mongo_bench/secrets/vt.env`; about 25 minutes):

```
bench/writes/run_writes.sh
   12:38:07 start: sets enron msmarco, steps mongo vfts, broker ~/vfts_080/build/tools/vfts_broker
   12:38:13 starting MongoDB for enron
   12:39:08 mongo s1 enron c32
   {"client": "mongoload", "requests": 20001, "clients": 32, "errors": 0, "client_ms": {"mean": 4.413, ...}, "qps_best": 7243.2, "tag": "mongo_s1_enron_c32"}
   ...
   12:53:56 vfts_journal_s1_enron_c32
   {"client": "httpload", "port": 9301, "requests": 20001, "clients": 32, "errors": 0, "client_ms": {"mean": 1.363, ...}, "qps_best": 23425.5, "tag": "vfts_journal_s1_enron_c32"}
   {"test": "drain", "tag": "vfts_journal_s1_enron_c32", "documents": 20000, "in_table": 20000, "seconds_from_start": 1.058}
   ...
   13:00:56 WRITES_DONE
```

**Example**: the memory test of vfts 0.7.0 (Vertica just started with vfts 0.7.0 deployed, no
search since the start, `VSQL_*` in the environment; sudo for the cgroup). `MEM_VARIANT` is the
label written into each row (`cache-advice` in this run, shown as 0.7.0 in the tables). MS MARCO,
two of its levels:

```
VFTS=~/vfts_ca MEM_VARIANT=cache-advice bench/memlimit/run_memlimit.sh vfts
   ...
   14:43:22 vfts cache-advice msmarco level none (file cache budget max MB)
   {"client": "httpload", "port": 9300, "requests": 20000, "clients": 32, "errors": 0, "client_ms": {"mean": 7.994, ...}, "qps_best": 3494.0, "tag": "mem_vfts_cache-advice_msmarco_none_c32", "system": "vfts", "variant": "cache-advice", "set": "msmarco", "level": "none", "budget_mb": null, "file_mb_mean": 685, "file_mb_min": 0, "other_mb_max": 28, "major_faults": 79702, "read_mb": 710, "memory_stall_s": 0.0, "secs": 24.2, "read_ahead_kb": 1024, "nvme_timeouts": 0}
   ...
   14:48:38 vfts cache-advice msmarco level 0.25 (file cache budget 697 MB)
   {"client": "httpload", "port": 9300, "requests": 6980, "clients": 32, "errors": 0, "client_ms": {"mean": 7.643, ...}, "qps_best": 3518.0, "tag": "mem_vfts_cache-advice_msmarco_0.25_c32", "system": "vfts", "variant": "cache-advice", "set": "msmarco", "level": "0.25", "budget_mb": 697, "file_mb_mean": 627, "file_mb_min": 4, "other_mb_max": 29, "major_faults": 98920, "read_mb": 833, "memory_stall_s": 0.0, "secs": 8.8, "read_ahead_kb": 1024, "nvme_timeouts": 0}
   ...
   14:56:43 MEMLIMIT_DONE vfts
```

## Method

- **Machine**: Intel Core Ultra 7 165H (22 logical cores), 61 GB RAM, NVMe disk, Ubuntu 26.04.1
  (kernel 7.0), the same machine as the vfts benchmark. One system runs at a time (the others
  stopped); the clients run on the same machine (127.0.0.1); CPU governor `performance` during
  the measurements; automatic updates paused during each run.
- **Data**: the prepared files of the vfts benchmark (`bench/data` there): MS MARCO passages,
  Enron email (CMU), PubMed (citations with an abstract of the first 60 baseline files), Hebrew
  and Arabic Wikipedia (the first 300,000 articles of the CirrusSearch dumps). The same file is in
  Vertica (COPY) and in MongoDB (one document per record: `{_id: doc_id, lang, body}`).
- **MongoDB**: 9.0.8 Community, a replica set of one (needed by mongot), keyfile and SCRAM
  authentication, default WiredTiger settings and write concern; mongot 1.79.1 with a 16 GB heap
  (as Elasticsearch and OpenSearch had), every port on 127.0.0.1.
- **Analyzers**: MongoDB Search uses custom analyzers equivalent to those of the engines:
  standard tokenizer (Unicode word boundaries), NFKC, lower case, the accents of Latin letters
  removed, Arabic and Persian normalization and Hebrew points as regex filters, English Snowball
  on the stemmed field, an exact field next to it (`multi`), and a tiny stored source so that an
  ids-only search needs no lookup in the collection (`returnStoredSource`). `$text`: English, or
  `none` for Hebrew and Arabic.
- **Queries**: vfts's parser reads each query and the same tree is written for MongoDB
  (`text`, `phrase`, `span.near` for `w/N` and `pre/N`, `wildcard`, fuzzy `text`, `compound`), as
  the vfts benchmark did for Elasticsearch. Where MongoDB Search has no form (a pattern or a
  stemmed word inside a span; 7 of 140 syntax queries), the words are expanded with
  `vfts_cli terms`. MS MARCO: the questions as plain text (a `text` query on the stemmed field).
- **Clients**: `mongoload` (libmongoc, the wire protocol) for MongoDB, vfts's `httpload` (HTTP
  keep-alive) for vfts_broker: both closed loop, one connection per client, one thread per
  client. 32 clients: the query set repeated to at least 20,000 requests, one warm-up run and 3
  measured runs, the best queries per second; one client: the set once, the best time per query
  over 3 runs, then the mean. 3 rounds per test; the median of the rounds.
- **Exceptions**: `$text` one pass without warm-up (its queries take seconds); J4 on MS MARCO
  with 32 clients one round for MongoDB (47 queries per second: 28 minutes per round); SQL
  baselines one round; writes one pass (every request is a new document; inserted documents are
  removed after each test); MS MARCO's one-client SQL fetch one pass.
- **The per-second timelines of the Eon runs** (a sampler on each node) do not slow them: on the
  index in memory, 6 clients, passes of 2 minutes, 1,023 and 983 searches per second without the
  sampler, 1,377 with it (`results/eon_sampler_ab.jsonl`). Every configuration ran with it.
- **SQL numbers**: the plain-SQL text escaping costs about 4 ms of the 11 to 13 ms of one SQL
  read by id on MS MARCO; it is in the SQL numbers.
- **Memory test** ([When the index does not fit in memory](#when-the-index-does-not-fit-in-memory)):
  each system in a cgroup v2 without swap; while a limited run goes, a loop sets `memory.max`
  every 0.2 s to what the system uses besides file pages plus the budget, so the kernel can only
  drop index pages. A page belongs to the cgroup that first read it, so
  each system starts in its cgroup (Vertica is moved in right after it starts, before vfts maps
  its node cache; mongod and mongot start inside it). Each level starts cold. With a limit, 32
  clients send each of MS MARCO's 6,980 questions once, or Enron's first 4,000 requests (its 40
  queries 100 times), so a slow run ends within its 40-minute timeout; one warm-up run and 3
  measured runs as above. A run counts only with no failed request and no disk I/O timeout in
  the kernel log during it: a lost disk completion stalls a read for 30 s and measures the
  machine, not the database. Set the disk to "AHCI/NVMe" in the BIOS: behind Intel VMD ("RAID
  On") reads stalled for 30 s now and then under constant page reads.
- **MongoDB's search indexes in the memory test** were rebuilt first, the state the main
  benchmark measured: after the home-ground write tests (J1 rewrites every document) MS MARCO
  searched at 768 queries per second instead of 1,251 until rebuilt. Both states are in
  `results/` (`memlimit.jsonl`: before the rebuild, `memlimit_mongo_fresh.jsonl`: rebuilt); Enron
  before the rebuild needed less memory (2,603 queries per second at 25%; rebuilt 72). MongoDB
  Enron at 10% with 32 clients: 400 requests (4,000 did not end in 40 minutes).

## Run it yourself

On a Linux machine with Vertica and vfts installed (the vfts README; 0.6.0 for steps 1 to 5,
0.7.0 for step 6), the vfts benchmark's
data (`bench/run_all.sh data` in vfts), about 50 GB of free disk:

    # 1. this repository
    git clone <this repository> && cd vertica-vs-mongodb
    gcc -O2 -o build/mongoload tools/mongoload.c -I/usr/include/mongoc-2.2.2 -I/usr/include/bson-2.2.2 -lmongoc2 -lbson2 -lpthread

    # 2. MongoDB 9.0 and mongot (tarballs from mongodb.com), a replica set with keyfile and users:
    #    mongod.conf: net.bindIp 127.0.0.1, replication.replSetName rs0, security.keyFile, setParameter
    #    searchIndexManagementHostAndPort/mongotHost localhost:27028, useGrpcForSearch true;
    #    users admin (root) and mongotUser (searchCoordinator); passwords in ~/mongo_bench/secrets/*.pw (mode 400)

    # 3. data and indexes
    for s in enron pubmed msmarco wiki_he wiki_ar; do python3 -I bench/mongo/load_mongo.py $s; done
    for s in enron pubmed msmarco wiki_he wiki_ar; do python3 -I bench/mongo/indexes.py $s search; python3 -I bench/mongo/indexes.py $s text; done

    # 4. MongoDB (Vertica stopped)
    bench/mongo/run_throughput.sh 3 && bench/mongo/run_hometurf.sh 3

    # 5. vfts (MongoDB and mongot stopped, Vertica started; VSQL_* in the environment)
    bench/vertica/run_vfts.sh 3 && bench/vertica/build_vfts.sh

    # 6. less memory than the index (sudo for the cgroup and drop_caches): vfts with Vertica just
    #    started, then MongoDB with mongod and mongot stopped (the script starts them in the cgroup)
    MEM_VARIANT=0.7.0 bench/memlimit/run_memlimit.sh vfts
    MEM_RES=results/memlimit_mongo_fresh.jsonl bench/memlimit/run_memlimit.sh mongo

    # 7. answers, tables, charts
    python3 -I bench/answers.py && python3 -I bench/report.py

## Files

| Path | What |
|---|---|
| `results/*.jsonl` | every recorded run (`mongo_*`, `vfts_hometurf`, `freshness`, `answers`, `memlimit`, `memlimit_mongo_fresh`) |
| `results/published_vfts.json` | the numbers taken from the vfts benchmark, with their source |
| `results/summary.md`, `results/charts/*.svg` | the tables and charts (`bench/report.py`) |
| `bench/mongo/` | MongoDB: load, indexes, query translation, joins, the runs |
| `bench/vertica/` | vfts: the runs, the build |
| `bench/memlimit/` | the memory test |
| `bench/*.py` | requests of the home-ground tests, freshness, answers, report |
| `tools/mongoload.c` | the MongoDB load generator |

## License

MIT, see LICENSE. The benchmark datasets are not part of this repository; their licenses are
listed in the vfts benchmark (`bench/data/fetch.sh`). MongoDB Community Server is under the SSPL,
mongot (MongoDB Search in Community Edition) under the SSPL.

## Disclaimer

This repository is provided "as is", without warranty of any kind, express or implied. It is a
personal demonstration: a use case of what a Vertica UDx can do. It is not part of Rocket
Software's Vertica offering and is not endorsed or supported by Rocket Software, nor by MongoDB,
Inc. All product names, trademarks and brands mentioned here belong to their respective owners
and are used for identification and reference only. The results are of one machine, one
configuration and these data; measure your own workload before you choose.
