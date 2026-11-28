# Vertica against MongoDB, on MongoDB's home ground

*Search inside an operational store, documents by id, filters and facets, new documents: the
things a document database is chosen for. Measured on one machine, with the same data, the same
queries and the same kind of client, and with Vertica given every advantage an extension can
give it.*

MongoDB is the database teams pick when the application works with documents: store a JSON
document, read it back by its id in a fraction of a millisecond, change a field, and, since
MongoDB Search (Atlas Search) came to the Community Edition, search the text of those documents
with a Lucene index next to the collection. Vertica is an analytical column store: it is chosen to
scan, join and aggregate billions of rows, not to answer a single document by its key.

So the question here is a hard one for Vertica: **on the work MongoDB is chosen for, how close can
Vertica get, and where can it win?** Vertica gets its full-text search from
[vfts](https://github.com/mogomo/vfts), a C++ extension (a UDx library) with BM25 ranking, phrases,
proximity, prefixes and fuzzy words, which an earlier benchmark compared with Elasticsearch and
OpenSearch. For this one, vfts got four new pieces aimed straight at MongoDB's strengths: a
**document store**, three ways to **serve documents**, and **group-commit writes**.

**The results, in one paragraph.** With 32 clients, vfts answers **2.7 to 4.9 times** as many
searches per second as MongoDB Search on all five collections (Hebrew Wikipedia 20,138 against
4,542; MS MARCO 3,218 against 1,207), and **1.6 to 5.1 times** as many searches that return their
documents. Reading a document by its id, MongoDB's core operation, vfts's new direct path serves
**756,413 to 1,256,301 reads per second against MongoDB's 243,648 to 278,833**, at 0.011 to 0.017 ms
against 0.025 ms. Counting every match of a question per attribute value (a facet) is 48 times
faster on MS MARCO, adding an attribute to every document 54 to 69 times, and a new document is
searchable after 25 ms instead of 0.8 s, 32 times sooner. The index vfts stores in the database
is the smaller one on every collection (66 to 89% of MongoDB Search's), and it is searchable sooner
on three of the five. **MongoDB wins where it should**: a sustained stream of single-document writes
(4 to 8 times the documents per second), the full index build when vfts adds its optional merge
into one segment, a smaller copy of the index on each search node, a small partial update on
Enron, and reads of long articles when vfts serves them through its search statement. Both find the same documents (MRR@10 0.1815 against
0.1812). MongoDB's built-in `$text` index is not a contender for this work: it can express a third
to two thirds of the queries and answers in seconds.

![At a glance](../results/charts/glance.svg)

## Contents

- [The contenders](#the-contenders)
- [A fair fight](#a-fair-fight)
- [Search](#search)
- [Search, with the documents](#search-with-the-documents)
- [A document by its id: MongoDB's core operation](#a-document-by-its-id-mongodbs-core-operation)
- [Filters and facets](#filters-and-facets)
- [New documents](#new-documents)
- [How soon is a new document found](#how-soon-is-a-new-document-found)
- [The index: build and size](#the-index-build-and-size)
- [What was built: the functions, one by one](#what-was-built-the-functions-one-by-one)
- [Where MongoDB wins](#where-mongodb-wins)
- [Choosing](#choosing)
- [Run it yourself](#run-it-yourself)

## The contenders

**MongoDB Search** is MongoDB's full-text search: a Lucene index kept by a separate process,
*mongot*, which follows the collection's change stream. A query is a `$search` stage in an
aggregation pipeline; mongod sends it to mongot over gRPC, gets the matching ids and scores back,
and looks up the documents in the collection. Since version 8.2 it runs on self-managed Community
servers too; this benchmark uses MongoDB 9.0.8 with mongot 1.79.1, given a 16 GB heap like
Elasticsearch and OpenSearch had.

**MongoDB `$text`** is the older built-in text index: a B-tree of words in WiredTiger, updated in
the write itself. It knows words, phrases and negation, not proximity, prefixes, wildcards or
fuzzy words, and it scores by term frequency, not BM25.

**Vertica with vfts.** The index is built from a table with one `CALL`, stored in Vertica tables,
and memory-mapped on each node. Searches are SQL (`vfts.tsearch`), or, for many small requests,
HTTP to `vfts_broker`, which keeps one long `vfts.tserve` statement per user session and sends
searches to it over a Unix socket: no SQL statement per search, and every search still runs as the
user who logged in, under Vertica's grants.

## A fair fight

Everything ran on one machine (22 logical cores, 61 GB), one system at a time, with the clients on
the same machine:

- **The same data**: the five collections of the vfts benchmark, loaded from the same files into
  Vertica and MongoDB: Enron (517,401 emails), PubMed (932,746 abstracts), MS MARCO (8,841,823
  passages), Hebrew and Arabic Wikipedia (300,000 articles each).
- **The same analysis**: MongoDB Search got custom analyzers equivalent to those of the earlier
  benchmark (Unicode word boundaries, NFKC, lower case, Latin accents removed, Arabic, Persian and
  Hebrew normalization, English Snowball).
- **The same queries**: vfts's own parser reads each query and the same tree is written as a
  `$search` operator (`text`, `phrase`, `span.near`, `wildcard`, fuzzy, `compound`). Where MongoDB
  Search has no form for something (a prefix inside a proximity, 7 of 140 queries), it gets the
  exact words vfts expands it to.
- **The same kind of client**: a native, closed-loop load generator for each side, one connection
  and one thread per client, one warm-up run and three measured runs, three rounds, the median.
  For MongoDB a new one, `mongoload` on libmongoc; for vfts the HTTP client of the earlier
  benchmark.
- **The same answers**: match counts are equal on all 80 Enron and PubMed queries and within 0.1%
  elsewhere; relevance on MS MARCO is the same (MRR@10 0.1812 for MongoDB Search, 0.1815 for vfts).
- **Elasticsearch and OpenSearch** are in the tables with the numbers the vfts benchmark
  published on this machine. Because the machine got security updates and a new kernel since,
  vfts's search tests were run again first: within 2% of the published numbers.

## Search

![Throughput](../results/charts/throughput.svg)

| Collection | vfts | MongoDB Search | MongoDB `$text` | Elasticsearch | OpenSearch |
|---|---:|---:|---:|---:|---:|
| Enron | **6,832** | 2,236 | 7 | 3,902 | 3,881 |
| PubMed | **11,740** | 3,703 | 14 | 7,964 | 8,122 |
| MS MARCO | **3,218** | 1,207 | 4 | 2,729 | 2,907 |
| Wikipedia, Hebrew | **20,138** | 4,542 | 3 | 10,100 | 10,166 |
| Wikipedia, Arabic | **17,559** | 3,620 | 12 | 10,050 | 10,469 |

*Queries per second, 32 clients.* With one client, a search takes 0.58 to 2.95 ms in vfts and
3.40 to 9.33 ms in MongoDB Search.

MongoDB Search runs the same Lucene that Elasticsearch and OpenSearch run, and finds the same
documents, yet it is slower than both. Every search crosses from mongod to mongot over gRPC and
back, and mongot does not merge its index into one segment. vfts searches inside the database
process, in an index merged into one segment, with no other process on the way.

## Search, with the documents

A search page does not want ids; it wants the hits with their text. MongoDB returns them in the
same pipeline: mongot answers with ids, mongod looks up each document in the collection. vfts
reads them from its new **document store**: every text of the table, in doc_id order, in one
memory-mapped file per node.

![Search and fetch](../results/charts/fetch.svg)

| Collection | vfts | MongoDB Search | vfts, one SQL statement per search |
|---|---:|---:|---:|
| Enron | **6,499** | 2,192 | 452 |
| PubMed | **11,186** | 3,340 | 244 |
| MS MARCO | **3,494** | 682 | 92 |
| Wikipedia, Hebrew | **6,192** | 3,934 | 253 |
| Wikipedia, Arabic | **6,774** | 3,176 | 433 |

*Searches with their top 10 documents per second, 32 clients.* The last column is what plain SQL
gets: `tsearch` joined to the table, one statement per search. A column store reads and
decompresses a block of the text column for every lookup; that is why the store exists.

## A document by its id: MongoDB's core operation

`db.coll.find({_id: 42})`: a B-tree lookup and a document, in 0.025 ms. MongoDB answers about a
quarter of a million of them per second on this machine, whatever the collection. Vertica,
asked the same in SQL, needs 5 to 18 ms and manages 509 to 1,783 per second.

![Read by id](../results/charts/get.svg)

vfts answers in three ways now:

- **Through `tserve`**: the user's search statement reads the store. 102,569 to 265,580 per
  second: level with MongoDB on short passages (MS MARCO 265,580 against 260,355), behind it on
  long articles, because every read crosses one more socket with the whole article.
- **The broker reads the store itself** (`--docs direct`): **756,413 to 1,256,301 per second**,
  0.011 to 0.017 ms with one client. Three to almost five times MongoDB. The broker does this only
  for a user while that user's `tserve` statement runs: that statement is Vertica's proof that the
  user logged in and may read the index's view. The store is a snapshot as of the last
  `refresh_docs`: a row written after it is read by id after the next refresh (search finds it at
  once), where MongoDB's `find` returns the latest version.
- **From the table itself** (`--docs input`): the `tserve` statement reads the table's rows when it
  starts, with the user's own `SELECT`, and keeps them in memory. As fast as the store (168,172 to
  258,286 reads per second), no store to refresh, row access policies applied; it costs the read at
  each start: 8 to 11 s for the smaller collections, 76 s for MS MARCO.

## Filters and facets

Every document gets an attribute, its custodian (150 values); 10 custodians are on legal hold, as
in an e-discovery case. In MongoDB it is a field of each document, indexed by MongoDB Search; in
vfts it is a column of another table, copied into the index (`vfts.add_attribute`).

![Filters and facets](../results/charts/joins.svg)

| Test | vfts | MongoDB Search |
|---|---:|---:|
| Add the attribute to every document (Enron / MS MARCO, s) | **0.5 / 3.2** | 27.3 / 221.5 |
| Change it for 1% of the documents (s) | 0.33 / **2.8** | **0.24** / 3.5 |
| Top 10 among the custodians on hold, 32 clients (per s) | **13,694 / 2,828** | 3,260 / 1,562 |
| Matches per custodian (a facet), 32 clients (per s) | **6,097 / 2,280** | 2,522 / 48 |

Counting every match of an MS MARCO question per custodian takes 0.81 ms in vfts and 211 ms in
MongoDB Search, where the facet collects the attribute of every matching document. Changing an
attribute shows the two models: MongoDB rewrites the documents and mongot indexes them again
(which wins for 5,174 Enron documents), vfts updates a column and copies it into the index.

## New documents

![Writes](../results/charts/writes.svg)

| Collection | vfts, 1 session | vfts, 4 sessions | MongoDB |
|---|---:|---:|---:|
| Enron | 900 | 1,259 | **5,566** |
| MS MARCO | 946 | 1,296 | **10,719** |

*New documents per second, one per request, 32 clients, each acknowledged once durable.* The vfts
broker gathers the documents that arrive while a COPY runs into the next COPY (group commit), but
a Vertica commit is a catalog transaction and they largely serialize. **This is MongoDB's
clearest result**: under a sustained stream of single-document writes it accepts 4 to 8 times as
many per second. Vertica is built to load in batches, so such a stream is best batched on its way
into Vertica. For one write, both answer well under a tenth of a second (MongoDB 1.8 ms, vfts
13.9 ms on Enron), and the next test shows which of them finds the new document first.

## How soon is a new document found

![Freshness](../results/charts/freshness.svg)

A document is written with a word of its own, then searched for until it is found:

| | searchable after (median) |
|---|---:|
| vfts | **25 ms** (the write 17.5 ms, then one search) |
| MongoDB Search | 801 ms |
| MongoDB `$text` | 3 ms |

vfts searches every committed row through the index's live view. MongoDB Search finds a document
once mongot has read it from the change stream: eventually, about 0.8 s here. `$text` is updated in
the write itself, but it is the index that cannot run the queries.

## The index: build and size

![Build time](../results/charts/build.svg)

| Collection | vfts, searchable | MongoDB Search, ready | vfts + merge into one segment |
|---|---:|---:|---:|
| Enron | **31.1 s** | 35.9 s | 60.6 s |
| PubMed | **30.4 s** | 56.2 s | 70.4 s |
| MS MARCO | 167.3 s | **114.7 s** | 341.5 s |
| Wikipedia, Hebrew | 91.0 s | **54.3 s** | 142.6 s |
| Wikipedia, Arabic | **65.6 s** | 84.9 s | 106.2 s |

vfts can be searched as soon as `create_index` returns: sooner than MongoDB Search on three of the
five collections, later on the two others. The search tests used one segment per index, and the
merge into it is optional; with it, MongoDB Search, which merges in the background and has no
such step, completes the full build 1.25 to 3 times sooner.

![Index size](../results/charts/size.svg)

| Collection | vfts index, stored in the database | MongoDB Search index | vfts node cache, per node |
|---|---:|---:|---:|
| Enron | **289 MB** | 357 MB | 599 MB |
| PubMed | **395 MB** | 569 MB | 630 MB |
| MS MARCO | **1,599 MB** | 2,424 MB | 2,787 MB |
| Wikipedia, Hebrew | **745 MB** | 1,127 MB | 1,233 MB |
| Wikipedia, Arabic | **525 MB** | 593 MB | 933 MB |

The index vfts stores in the database, the one a backup holds and, in Eon mode, the one every
subcluster loads from communal storage, is the smaller one on every collection: 66 to 89% of the
MongoDB Search index. Each node searches a memory-mapped copy of it, the node cache, and that copy
is the larger one: the MongoDB Search index is 60 to 91% of it.

## What was built: the functions, one by one

Each addition, what it is for, its syntax and a real example. The full reference is in the
repository's README.

### `vfts.refresh_docs`: the document store

*Why*: reads by id and searches with their documents without a SQL statement each.
*What*: copies the text of every document of the index's table into a memory-mapped file on each
node, in doc_id order. A snapshot: run it again after changes (like `refresh_attributes`).

    CALL vfts.refresh_docs ( 'index' )

```sql
CALL vfts.refresh_docs('notes');
   NOTICE 2005:  vfts: document store of index notes written in 0.0 s
```

On the benchmark: 4.1 s and 925 MB for Enron, 57.3 s and 2,980 MB for MS MARCO.

### `vfts.drop_docs`

*Why*: to remove the store (`drop_index` removes it too).

    CALL vfts.drop_docs ( 'index' )

```sql
CALL vfts.drop_docs('notes');
   NOTICE 2005:  vfts: document store of index notes removed on 1 nodes
```

### `POST /<index>/_mget`: documents by id

*Why*: MongoDB's `find` by `_id`, over HTTP, as the user who logged in.

    POST /<index>/_mget  {"ids": [<doc_id>, ...]}   -> {"docs": [{"id": ..., "body": "..."}, ...]}

```
curl -s -XPOST localhost:9398/notes/_mget -d '{"ids": [1, 4, 99]}'
   {"docs": [{"id": 1, "body": "The supplier shall indemnify the buyer under this contract."}, {"id": 4, "body": "Holmes' notes on the Baskerville case."}]}
```

### `"fetch": true`: a search with its documents

*Why*: the hits a search page shows, with their text, in one request.

    POST /<index>/_search  {"query": "...", "fetch": true [, "k": n] [, "filter": "..."]}

```
curl -s -XPOST localhost:9398/notes/_search -d '{"query": "indemn*", "fetch": true, "k": 2}'
   {"hits": [{"id": 1, "score": 1, "body": "The supplier shall indemnify the buyer under this contract."}, {"id": 2, "score": 1, "body": "Contract renewal: indemnity terms unchanged, payment within 30 days."}]}
```

### `POST /<index>/_doc`: a new document, with group commit

*Why*: an application that writes single documents; many writers share one COPY and commit.

    POST /<index>/_doc  {"id": <doc_id>, "body": "<text>"}   -> {"result": "created", ...}

```
curl -s -XPOST localhost:9397/notes/_doc -d '{"id": 7, "body": "Signed contract: the indemnity clause is final."}'
   {"result": "created", "id": 7, "took": 8.862, "batch": 1}
curl -s -XPOST localhost:9397/notes/_search -d '{"query": "\"indemnity clause\""}'
   {"took": 7.138, "batch": 1, "hits": [{"id": 7, "score": 1.16413652896881}]}
```

### `--docs store | direct | input`: where the documents come from

*Why*: each fits another situation, and each can be switched on per broker, with the others as
the way back.

    build/tools/vfts_broker --port 9398 --schema app --mode serve [--docs store | direct | input] [--cache-dir <catalog>/vfts]

| `--docs` | From | Current as of | Row access policies | Best for |
|---|---|---|---|---|
| `store` (default) | the document store, read by the search statement | the last `refresh_docs` | open indexes only | most uses |
| `direct` | the document store, read by the broker while the user's search statement runs | the last `refresh_docs` | open indexes only | the most reads by id |
| `input` | the table, read by the search statement when it starts | the statement's start | applied | tables with row policies, nothing to maintain |

### `--writers`, `--write-batch`: how writes are committed

*Why*: more sessions committing in parallel, and a cap on a COPY.

    build/tools/vfts_broker ... [--writers 1] [--write-batch 4096]

### `tserve` parameter `docs`, request kinds 3 and 4

What the broker sends to the search statement: kind 3 reads documents by id, kind 4 searches and
returns the hits with their text; `docs='input'` makes the statement keep the documents of its
input. The broker writes these; nobody types them.

### `vfts_cli terms`: what a word expands to

*Why*: to give another engine the exact words vfts searches where it has no form for a pattern.

    vfts_cli terms <cache_dir> <index> prefix | wildcard | fuzzy | stem <word> [--edits N]

```
vfts_cli terms <catalog>/vfts enron stem committee
   committee
   committees
   committee's
```

## Where MongoDB wins

- **A sustained stream of single-document writes**: 4 to 8 times the documents per second, and one
  write acknowledged sooner (1.8 to 2.9 ms against 14 to 16 ms, both well under a tenth of a
  second). The new document is still found 32 times sooner in vfts.
- **A small partial update**: changing a field of 5,174 Enron documents, 0.24 s against 0.33 s.
- **Reads of long documents through the search statement**: 243,648 against 102,569 per second on
  the Hebrew Wikipedia; vfts needs its direct path to win there.
- **The full index build and the copy on each node**: with vfts's optional merge into one segment,
  MongoDB Search completes the build 1.25 to 3 times sooner (MS MARCO 115 s against 342 s), and it
  is searchable sooner on MS MARCO and Hebrew Wikipedia; the index each node searches is smaller
  than vfts's node cache. vfts's optional document store is the text again, uncompressed.
- **Simplicity of one product for documents**: a document is stored, read, changed and searched in
  one API, with no index to refresh, no store to keep current, and no second front end.

## Choosing

If the application writes a sustained stream of single documents and reads each one back by id
at once, MongoDB is built for it, and its search is good enough for many uses. If the work is search (ranked, with phrases and
proximity, filters and facets over all matches), or the text has to meet the rest of the data in
SQL, Vertica with vfts answers several times faster, finds new rows sooner, and, with the document
store, reads documents by id faster than MongoDB. Both return the same documents for the same
query.

## Run it yourself

The repository has every script, every recorded run and the steps: load the data into MongoDB,
build the indexes, run MongoDB's tests, then Vertica's, then the report. One machine with
Vertica, vfts 0.6.0, MongoDB 9.0 and mongot, about 50 GB of free disk, and the vfts benchmark's
data.

*This is a personal demonstration of what a Vertica UDx can do; it is not part of Rocket Software's
Vertica offering, and not endorsed by Rocket Software or MongoDB, Inc. Product names belong to
their owners. These are the results of one machine and one configuration: measure your own
workload.*
