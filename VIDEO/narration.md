# Vertica against MongoDB, on MongoDB's home ground: narration

One recording per scene (`AUDIO/voice_NN.mp3`), as for the vfts film. About 9 to 10 minutes in
all at a calm pace (about 140 words a minute). Every number is from `results/` of the repository.
On screen: what the picture shows while the voice speaks.

Chapters (music-only cards before the first take of each): 1 The question (01) · 2 The
contenders (02-03) · 3 Search (04-05) · 4 MongoDB's home ground (06-10) · 5 What was built (11) ·
6 The verdict (12-13) · 7 On GitHub (14).

---

## 01 - The question

**On screen:** two logos, Vertica and MongoDB; the words "MongoDB's home ground".

MongoDB is the database teams choose when the application works with documents. Store a
document, read it back by its id in a fraction of a millisecond, change one field, and since
MongoDB Search came to the Community Edition, search the text of those documents with a Lucene
index. Vertica is an analytical column store, built to scan and join billions of rows, not to
answer one document by its key. So this film asks a hard question for Vertica: on the work
MongoDB is chosen for, how close can Vertica get, and where can it win?

## 02 - The contenders

**On screen:** three columns: MongoDB Search (mongod, gRPC, mongot), MongoDB $text, Vertica with vfts (tserve, broker).

On one side, MongoDB 9.0 with two ways to search. MongoDB Search keeps a Lucene index in a
separate process, mongot, which follows the collection's change stream. The older text index,
dollar text, lives inside the database itself. On the other side, Vertica with vfts, a C++
extension that adds full-text search: ranking, phrases, proximity, prefixes and fuzzy words,
inside SQL. For many small requests, vfts keeps one long search statement per user session,
tserve, and an HTTP front end sends searches to it.

## 03 - A fair fight

**On screen:** the checklist: one machine, the same five collections, the same queries, the same kind of client, the same answers; the calibration table.

Everything ran on one machine, one system at a time. The same five collections: Enron email,
PubMed abstracts, nine million MS MARCO passages, and Hebrew and Arabic Wikipedia. The same
queries, read by vfts's parser and written for MongoDB as the same tree. A native client on each
side, the same runs, three rounds. Both systems find the same documents: the relevance on MS MARCO
is the same to the third decimal. Elasticsearch and OpenSearch are in the tables with the numbers
published earlier on this machine; vfts was measured again first, and came within two percent.

## 04 - Search

**On screen:** the throughput chart (vfts, MongoDB Search, Elasticsearch, OpenSearch), then the latency chart.

First, search. With thirty-two clients, vfts answers two point seven to four point nine times as
many searches per second as MongoDB Search, on all five collections. On the Hebrew Wikipedia:
twenty thousand against four and a half thousand. With one client, a search takes under three
milliseconds in vfts, and three to nine in MongoDB Search. MongoDB Search runs the same Lucene as
Elasticsearch, and finds the same documents, but each search travels from mongod to mongot and
back. vfts searches inside the database process.

## 05 - The built-in text index

**On screen:** $text: 7 queries per second on Enron; "14 of 40 queries can be written".

MongoDB's built-in text index is not a contender for this work. It knows words and phrases, not
proximity, prefixes or fuzzy words: it can express only a third to two thirds of the queries. And
it scores every match: seven searches per second on Enron, seconds per query.

## 06 - Search, with the documents

**On screen:** the fetch chart; a search page with ten hits and their text.

A search page wants more than ids: it wants the hits with their text. MongoDB returns them in the
same pipeline. For this, vfts got a document store: every text of the table, in id order, in one
memory-mapped file per node. With it, vfts returns a search with its documents one point six to
five times as fast as MongoDB. On MS MARCO: three and a half thousand per second against under
seven hundred.

## 07 - A document by its id

**On screen:** the read-by-id chart; MongoDB's bar at about a quarter of a million, then vfts's direct bar passing it.

Now MongoDB's core operation: find one document by its id. MongoDB does it in twenty-five
microseconds, a quarter of a million times per second. Plain SQL in a column store
needs milliseconds for the same thing. vfts now answers it three ways. Through its search
statement: level with MongoDB on short passages. From the table itself, read when the statement
starts. And directly: the front end reads the document store itself, while the user's search
statement proves that Vertica let this user in. That path serves three quarters of a million to
one and a quarter million reads per second: three to almost five times MongoDB, on its own
ground.

## 08 - Filters and facets

**On screen:** the filters-and-facets chart; "custodian: 150 values, 10 on legal hold".

Next, data next to the text: every document gets a custodian, as in a legal case. Adding it to
every document takes vfts half a second on Enron, and MongoDB twenty-seven seconds. Searching
among the custodians on hold: four times as fast in vfts. And counting every match of a question
per custodian, a facet, takes vfts under a millisecond on MS MARCO, and MongoDB two hundred and
eleven. Forty-eight times.

## 09 - New documents

**On screen:** the writes chart, MongoDB's bars far ahead.

Here MongoDB wins, and clearly. Writing one new document per request, MongoDB stores five and a
half to ten and a half thousand per second; vfts, with its new group commit, about thirteen
hundred. A Vertica commit is a catalog transaction; MongoDB appends to a journal. For an
application that writes many single documents, a document database is the right tool, or the
writes should come to Vertica in batches.

## 10 - How soon a new document is found

**On screen:** the freshness chart: 25 ms against 801 ms.

But how soon is a new document found? vfts searches every committed row at once: twenty-five
milliseconds from the start of the write. MongoDB Search waits until mongot has read the change
stream: eight hundred milliseconds. Thirty-two times longer.

## 11 - What was built

**On screen:** the four additions as cards: document store; serve documents (store, direct, input); group-commit writes; vfts_cli terms. Short code lines from the README.

To get here, vfts 0.6.0 adds four things. A document store, made with one call, refresh docs.
Three ways to serve documents, each a switch: from the store through the search statement,
directly by the front end, or from the table itself, which needs no store and applies row access
policies. Writes over HTTP with group commit. And a small tool that shows what a word expands to.
Every function is documented with its syntax, its purpose and a full example.

## 12 - Where MongoDB wins

**On screen:** a list: many small writes; index build and size; a small partial update; long documents through the search statement; one product for documents.

Where MongoDB wins: many small writes, four to eight times. Building its search index, one point
two to three times faster, and keeping it smaller. A small partial update, a field of five
thousand Enron documents. Reads of long articles through vfts's search statement, where vfts needs
its direct path. And the simplicity of one product for documents: nothing to refresh, nothing
second to run.

## 13 - The verdict

**On screen:** the at-a-glance card.

On MongoDB's own ground, Vertica with vfts searches three to five times faster, returns searches
with their documents up to five times faster, reads documents by id up to almost five times
faster through its direct path, counts facets up to forty-eight times faster, and finds new data
thirty-two times sooner. Both return the same documents. MongoDB remains the better choice for
many single-document writes, and builds its search index faster.

## 14 - On GitHub

**On screen:** the repository page; the commands of "Run it yourself".

Every script, every recorded run, and every chart is on GitHub, with the steps to run it again on
your own machine: the repository vertica vs mongodb, and vfts 0.6.0. Measure your own workload
before you choose.

---

**Disclaimer card (silent):** A personal demonstration of what a Vertica UDx can do. Not part of
Rocket Software's Vertica offering, not endorsed by Rocket Software or MongoDB, Inc. Product names
belong to their owners. Results of one machine and one configuration.
