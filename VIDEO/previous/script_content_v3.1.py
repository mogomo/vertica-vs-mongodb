# Narration of "Vertica vs MongoDB, measured", in the format of the vfts film:
# Rocket Software mark, a cold open with music only, numbered scenes voice_01.mp3 ..., the same
# Rocket Software mark at the end, then a short disclaimer card.
# The picture follows the extension-SDK film (CAB_video_full_v5): dark screens, neon cards, one
# headline per beat with its key phrase in colour, a chapter label in the top bar, chapter title cards.
# Voice (version 3, the user's): a professional technology review comparing two systems: neutral,
# factual, explains why each result comes out as it does, names the losses plainly.
# Order: MongoDB and what it is known for; Vertica and vfts; why this comparison (vfts against
# Elasticsearch and OpenSearch, MongoDB Search in the Community Edition) with the test setup in brief;
# the results; where MongoDB is stronger; what vfts added; summary; reproducing it.
# Every number is in the repository (README "In short" and "Results", results/summary.md).
# Built into the Word file and into ../narration.md by build_docx.py; edit the words here only.

TITLE = "Vertica vs MongoDB: Search, Documents and Writes, Measured on MongoDB's Home Ground"
VERSION = "Version 3.1, 28 November 2026"
WPM = 140              # reading pace for the lengths shown per scene
MAX_SECONDS = 660      # the whole film stays under 11 minutes

# Film clock outside the narration (seconds), as in the vfts film
OPEN_MARK, COLD_OPEN, GAP, HOLD_END, CLOSE_MARK, DISCLAIMER_CARD = 3.0, 12.0, 1.2, 4.0, 3.0, 6.0

RECORD_NOTE = ("To record for version 3.1: only scenes 6, 9 and 11 changed. Record voice_06.mp3, voice_09.mp3 and "
               "voice_11.mp3 again; the other takes of version 3.0 stay. "
               "Read it as a reviewer would: even pace, no emphasis beyond the numbers.")

VISUAL_RULES = [
    "The look of the extension-SDK film: a dark navy background with a faint glow, thin neon cards joined by lines with moving dots, nothing crowded.",
    "Top bar on every screen: the VERTICA wordmark with \"VERTICA VS MONGODB\" at the left, the chapter at the right, e.g. \"04 | FULL-TEXT SEARCH\".",
    "One headline per beat, centred at the top, plain and factual (what is measured, not a slogan); the key figure or phrase in colour: blue for Vertica with vfts, rose for MongoDB, amber for the factor between them; a small grey line under it with the unit and the collection.",
    "Chapter title cards: the chapter's name, large, with a small pill above (CHAPTER 1 ...), on an empty screen, about 2 s, music only.",
    "Numbers as in the SDK film's \"Not just possible. Fast.\": one row per system, a track with a moving dot, the value at the right; then the factor on one line. Colours as in the repository's charts: blue = Vertica with vfts, rose = MongoDB Search, grey = MongoDB $text, orange = Elasticsearch, green = OpenSearch.",
    "Where MongoDB is ahead, its row is the lit one and the factor is shown the same way: the same design for wins and losses.",
    "Code and requests in dark cards with a small label (SEARCH, FETCH, GET, CALL), monospace; results as small tables in the same cards.",
    "One number at a time: what the voice says is lit, the rest dims. Every number on screen is from results/ (README \"In short\").",
    "Product names as plain text in cards, no logos of other companies.",
]

OPENING = ("Not spoken. The Rocket Software mark (the opening bumper, about 3 s), then a cold open with music only "
           "(about 12 s): two cards side by side, MongoDB (rose) and Vertica (blue); between them five test cards "
           "light in turn: search · search with documents · lookup by key · filters and facets · writes and "
           "freshness. Title: \"Vertica vs MongoDB\", under it \"Measured on MongoDB's home ground\" in grey.")

# (number, title, mp3, on screen, paragraphs)
SCENES = [
    ("1", "MongoDB", "voice_01.mp3",
     "Chapter label \"01 | MONGODB\". Beat 1: headline \"MongoDB: the leading document database.\" A JSON card builds field by field (_id, from, subject, body). "
     "Beat 2: \"Primary access path: the key.\": an application card asks for _id 42, a line runs to the MongoDB card and back; grey line \"well under a millisecond\". "
     "Beat 3: three cards light in turn: key-value access · single-document writes · flexible schema. "
     "Beat 4: \"MongoDB Search in the Community Edition (8.2)\": a mongot card (Lucene) appears beside the mongod card, joined by a line marked gRPC",
     ["MongoDB is the leading document database. Each record is a JSON-like document with a flexible schema, "
      "and the primary access path is the key: an application writes a document and reads it back by its "
      "identifier, typically in well under a millisecond.",
      "Fast key-value access, fast single-document writes, and a schema that follows the application: that "
      "combination is why MongoDB is so often the operational store behind web and mobile applications. "
      "Since version eight point two, MongoDB Search, the Lucene-based engine that was previously limited to "
      "Atlas, is also available in the self-managed Community Edition. It runs as a separate process beside "
      "the database."]),

    ("2", "Vertica and vfts", "voice_02.mp3",
     "Chapter label \"02 | VERTICA\". Beat 1: headline \"Vertica: columnar, massively parallel SQL.\": the VERTICA card with node cards around it, columns streaming through them in parallel. "
     "Beat 2: \"Extensible at the engine level.\": a UDx card (C++) slides into the engine card; grey line \"in the database process · on every node · same security\". "
     "Beat 3: \"vfts: full-text search inside Vertica.\": chips appear one by one: BM25 · phrases · w/5 · indemn* · holmse~ · SQL · HTTP",
     ["Vertica is a columnar, massively parallel SQL database, designed for analytics: large scans, joins and "
      "aggregations across billions of rows, spread over many nodes. It is also extensible at the engine "
      "level. User-defined extensions, written in C++, run inside the database process, in parallel on every "
      "node, under the same security model.",
      "V-F-T-S is such an extension. It adds full-text search to Vertica: BM25 ranking, phrases, proximity, "
      "prefixes and fuzzy matching, queried from SQL or over HTTP."]),

    ("3", "Why this comparison", "voice_03.mp3",
     "Chapter label \"03 | THE COMPARISON\". Beat 1: headline \"Earlier: vfts against Elasticsearch and OpenSearch.\": speed rows Hebrew Wikipedia, 32 clients: vfts 20,138, OpenSearch 10,166, Elasticsearch 10,100 queries per second; amber \"1.1 to 2× across five collections · same results\"; grey \"published vfts benchmark\". "
     "Beat 2: \"Next: MongoDB.\": the search-engine cards fade, the MongoDB card slides in with a pill \"COMMUNITY EDITION\". "
     "Beat 3: \"The workloads MongoDB is chosen for.\": five cards fill a row: search · search with documents · lookup by key · filters and facets · writes and freshness. "
     "Beat 4: \"Test setup.\": a compact card: one machine, one system at a time · Enron 517,401 · PubMed 932,746 · MS MARCO 8,841,823 · Wikipedia Hebrew and Arabic 300,000 each · the same queries · a native client each · 3 rounds; then MRR@10 vfts 0.1815, MongoDB Search 0.1812",
     ["V-F-T-S has been benchmarked before, against Elasticsearch and OpenSearch, on the same hardware and data. "
      "It returned the same results, and handled more queries per second on all five test collections, by "
      "ten percent to a factor of two. With MongoDB Search now in the Community Edition, MongoDB was the next "
      "comparison, and a demanding one, because the tests here are the workloads MongoDB is chosen for: "
      "search in an operational store, returning documents, lookups by key, filtering, writes, and how "
      "quickly new data becomes searchable.",
      "Both systems ran on the same machine, one at a time, with the same five collections, from half a "
      "million emails to nearly nine million web passages, the same queries, and a native client for each. "
      "Result quality was checked first, and was effectively identical."]),

    ("4", "Full-text search", "voice_04.mp3",
     "Chapter card \"Results\" (pill \"CHAPTER 2\"). Chapter label \"04 | FULL-TEXT SEARCH\". Beat 1: headline \"Queries per second, 32 clients.\": the throughput chart (results/charts/throughput.svg) grows collection by collection, the factor on each: 3.06×, 3.17×, 2.67×, 4.43×, 4.85×. "
     "Beat 2: speed rows Hebrew Wikipedia: vfts 20,138, MongoDB Search 4,542. "
     "Beat 3: \"Mean latency, one client.\": vfts 0.58 to 2.95 ms, MongoDB Search 3.40 to 9.33 ms. "
     "Beat 4: \"Why: where the query runs.\": two paths: mongod → gRPC → mongot → mongod (longer, rose), and the query inside the Vertica process (short, blue). "
     "Beat 5: \"MongoDB $text\" in grey: \"14 of 40 Enron queries expressible\", \"0.8 to 2.8 s per query\"",
     ["With thirty-two concurrent clients, V-F-T-S handled between two point seven and four point nine times as "
      "many queries per second as MongoDB Search across the five collections. On Hebrew Wikipedia, that is "
      "about twenty thousand against four and a half thousand. With a single client, mean latency was under "
      "three milliseconds for V-F-T-S, and between three and nine for MongoDB Search.",
      "The main reason is architectural. MongoDB Search uses the same Lucene library as Elasticsearch, but each "
      "query passes from the database to the search process and back. V-F-T-S evaluates the query inside the "
      "database process. MongoDB's older built-in text index is not a practical alternative for this "
      "workload: it can express only a third to two thirds of the test queries, and takes up to three "
      "seconds per query."]),

    ("5", "Search results with their documents", "voice_05.mp3",
     "Chapter label \"05 | SEARCH WITH DOCUMENTS\". Beat 1: headline \"Top 10 results, with their documents.\": a search box, ten result cards each with its text. "
     "Beat 2: \"vfts 0.6: a document store.\": texts slide into one strip in id order, marked memory-mapped, copied to every node card. "
     "Beat 3: the fetch chart (results/charts/fetch.svg), then speed rows MS MARCO: vfts 3,494, MongoDB 682 per second; amber \"1.6 to 5.1×\"",
     ["A typical search page returns the matching documents, not only their identifiers. MongoDB does this in a "
      "single aggregation pipeline. For this comparison, V-F-T-S version zero point six adds a document store: "
      "the text of every document, in identifier order, memory-mapped on each node.",
      "Returning the top ten results with their documents, V-F-T-S was one point six to five times faster than "
      "MongoDB. On the nine-million-passage collection, that is about three and a half thousand requests per "
      "second, against fewer than seven hundred."]),

    ("6", "Lookup by key", "voice_06.mp3",
     "Chapter label \"06 | LOOKUP BY KEY\". Beat 1: headline \"One document by its key.\": MongoDB row 243,648 to 278,833 per second, 0.025 ms. "
     "Beat 2: \"Plain SQL in a column store.\": a SELECT ... WHERE doc_id = 42 card, 4.6 to 18.5 ms. "
     "Beat 3: \"vfts direct path.\": the HTTP front-end card reads the document store strip, grey under it \"as of the last refresh_docs\"; a thin line to the user's Vertica session card with a lock, grey \"read only while the user's session is open\". "
     "Beat 4: speed rows MS MARCO: vfts 1,256,301, MongoDB 260,355 per second; one client 0.011 to 0.017 ms against 0.025 ms; amber \"3.1 to 4.8×\"",
     ["Reading a single document by its key is MongoDB's core operation, and it performs it well: about a "
      "quarter of a million reads per second, at twenty-five microseconds each. This is not a natural workload "
      "for a column store. Through SQL, a single-row lookup in Vertica takes five to eighteen milliseconds.",
      "V-F-T-S addresses this with a direct path. Its HTTP front end reads the document store itself, as of its "
      "last refresh, and only while the user's own Vertica session is open, which keeps Vertica's authorization in place. On that "
      "path, V-F-T-S served between three quarters of a million and one and a quarter million reads per "
      "second, at eleven to seventeen microseconds each: three to almost five times MongoDB's throughput."]),

    ("7", "Filters and facets", "voice_07.mp3",
     "Chapter label \"07 | FILTERS AND FACETS\". Beat 1: headline \"A structured attribute: the custodian.\": 150 custodian chips, 10 marked \"legal hold\". "
     "Beat 2: \"Adding the attribute, Enron.\": in Vertica one column joins the index card; in MongoDB every document card is rewritten and reindexed; rows vfts 0.5 s, MongoDB 27.3 s; amber \"54×\". "
     "Beat 3: \"Top 10 among custodians on hold, Enron.\": vfts 13,694, MongoDB 3,260 per second; amber \"4.2×\". "
     "Beat 4: \"Facet: all matches per custodian, MS MARCO.\": a bar chart per custodian fills; rows vfts 0.81 ms, MongoDB 210.75 ms; amber \"48×\"",
     ["Many search applications combine text with structured attributes. Here, every document was given a "
      "custodian, as in a legal review. In Vertica the attribute is a column, and attaching it to the index "
      "took half a second on the email collection. MongoDB rewrote and reindexed every document, which took "
      "twenty-seven seconds.",
      "Restricting the top ten to custodians on legal hold was four times faster in V-F-T-S. The largest "
      "difference was in faceting, counting all matches of a query per custodian: under one millisecond in "
      "V-F-T-S on the nine-million-passage collection, against two hundred and eleven in MongoDB, a factor of "
      "forty-eight."]),

    ("8", "Freshness", "voice_08.mp3",
     "Chapter label \"08 | FRESHNESS\". Beat 1: headline \"From write to searchable.\": a new document card enters both systems; stopwatches start. "
     "Beat 2: rows (median, shorter is better): vfts 25 ms, MongoDB Search 801 ms, MongoDB $text 3 ms (grey); the MongoDB Search path shows the change stream to mongot",
     ["Freshness measures the delay between writing a document and finding it in search results. V-F-T-S "
      "searches committed rows directly, so a new document was found twenty-five milliseconds after the write "
      "began. MongoDB Search indexes asynchronously, from the change stream, and the delay was about eight "
      "hundred milliseconds. MongoDB's built-in text index is updated within the write, and was faster still, "
      "at three milliseconds, with the query limits noted earlier."]),

    ("9", "Writes, build and size", "voice_09.mp3",
     "Chapter label \"09 | WRITES, BUILD AND SIZE\". Beat 1: headline \"A new document: written, then found.\": two cards, Enron: "
     "acknowledged (one client) MongoDB 1.8 ms, vfts 13.9 ms, MongoDB lit; searchable (median) vfts 25 ms, MongoDB Search 801 ms, vfts lit; "
     "grey \"under 0.1 s: instant for a person\". "
     "Beat 2: \"Sustained single-document writes: MongoDB leads.\": rows MongoDB 5,566 to 10,719, vfts 1,259 to 1,296 per second; amber \"4.4× to 8.3×, MongoDB\"; "
     "why: single documents into MongoDB, one batch per commit into Vertica, pill \"designed for bulk loading\". "
     "Beat 3: \"Index build: split.\": per collection MongoDB Search (ready), vfts searchable (create_index), then vfts with the merge into one segment; "
     "badges: vfts 1.2×, 1.8×, 1.3× sooner on Enron, PubMed, Arabic; MongoDB 1.5×, 1.7× on MS MARCO, Hebrew. "
     "Beat 4: \"Index size: split.\": per collection vfts index tables, MongoDB Search index, vfts node cache; badges: vfts tables 66 to 89% of MongoDB's. "
     "Beat 5: two cards: change the attribute for 1%: Enron MongoDB 0.24 s / vfts 0.33 s, MS MARCO vfts 2.81 s / MongoDB 3.53 s · "
     "disk, Enron: MongoDB collection 373 MB, vfts document store 925 MB, \"optional: --docs input reads the table\"",
     ["MongoDB acknowledges a single write sooner: about two milliseconds, against fourteen for V-F-T-S. Both "
      "are instant for a person, and in a search application what matters is when a new document can be found: "
      "twenty-five milliseconds in V-F-T-S, eight hundred in MongoDB Search. Under sustained load, MongoDB "
      "accepted four to eight times as many single-document inserts per second. A Vertica commit is a heavier "
      "transaction, and the database is designed for bulk loading, so applications that write individual "
      "documents at a high rate are better served by MongoDB, or should batch their writes into Vertica.",
      "Index builds were split. V-F-T-S made its index searchable sooner on three of the five collections, "
      "MongoDB Search on the other two. Including the merge into one segment, which the search tests used, "
      "MongoDB Search finished first, by up to three times on the largest collection.",
      "Index size was split as well. The index V-F-T-S stores in the database was the smaller one on every "
      "collection, while the copy each node searches from was larger than MongoDB's.",
      "MongoDB was faster on a small partial update of the email collection, V-F-T-S on the largest one. And "
      "the V-F-T-S document store is an optional, uncompressed copy of the text: a cost in disk space that "
      "MongoDB does not have."]),

    ("10", "What vfts added", "voice_10.mp3",
     "Chapter label \"10 | VFTS 0.6\". Four cards appear one by one, each with one line in a code card: "
     "document store: CALL vfts.refresh_docs('notes'); · serving documents: --docs store | direct | input · writes: POST /notes/_doc, group commit · terms: vfts_cli terms ... indemn*. "
     "Grey line: \"each documented with syntax and a complete example\"",
     ["V-F-T-S version zero point six added four components for this comparison. A document store, created "
      "with a single procedure call, refresh docs. Three ways of serving documents: from the store through the "
      "search session, directly from the HTTP front end, or from the table itself, which applies row access "
      "policies. HTTP writes with group commit. And a command-line tool that lists the terms a pattern or stem "
      "expands to, which was used to give both systems identical query expansions. Each is documented in the "
      "repository with its syntax and a complete example."]),

    ("11", "Summary", "voice_11.mp3",
     "Chapter label \"11 | SUMMARY\". Beat 1: headline \"Read and search: Vertica with vfts.\": eight blue tiles stamp in: "
     "search 2.7 to 4.9× · with documents 1.6 to 5.1× · lookup by key 3.1 to 4.8× · filter 4.2× · facet 48× · add an attribute 54× · "
     "freshness 32× · stored index smaller (66 to 89%); grey line: same search results, MRR@10. "
     "Beat 2: \"MongoDB / vfts\": three rose tiles: single-document writes 4.4 to 8.3× · full index build 1.25 to 3.0× · "
     "search copy per node smaller. Beat 3: headline \"The right choice depends on the workload.\"",
     ["In summary: on read and search workloads, Vertica with V-F-T-S was faster than MongoDB in nearly every "
      "test, typically by a factor of three to five, and by much more on faceting and on adding attributes, "
      "while returning the same search results. It also made new documents searchable thirty-two times "
      "sooner, and stored the smaller index. MongoDB remains the stronger choice for high rates of "
      "single-document writes, and it completes a full index build sooner. As always, the right choice depends "
      "on the workload."]),

    ("12", "Reproducing the results", "voice_12.mp3",
     "Chapter label \"12 | REPRODUCE\". github.com/mogomo/vertica-vs-mongodb large, with a QR code, and github.com/mogomo/vfts under it; the repository page scrolls past (README, results/charts); bench/vertica/run_vfts.sh and bench/mongo/run_throughput.sh typed in a terminal card. "
     "Last screen: \"Same data. Same queries. Measured.\" with the VERTICA wordmark under it",
     ["All scripts, raw results and charts are published on GitHub, in the repository vertica vs mongodb, "
      "together with V-F-T-S version zero point six, so every number in this video can be reproduced on your "
      "own hardware. We recommend doing exactly that before choosing."]),
]

CLOSING = ("Not spoken. After the last word: a 4 s hold on \"Same data. Same queries. Measured.\", then the same "
           "Rocket Software mark as at the start (the closing bumper, about 3 s), then the short disclaimer card "
           "below as the very last frame (about 6 s).")

# short: on screen after the closing logo, and in the video description
DISCLAIMER = ("A personal demonstration, provided \"as is\", without warranty of any kind. Not part of Rocket "
              "Software's Vertica offering, not endorsed by Rocket Software or MongoDB, Inc. Results of one "
              "machine and one configuration. All brands belong to their respective owners and are mentioned "
              "for reference only.")
