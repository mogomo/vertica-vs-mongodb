# Narration of "Vertica on MongoDB's home ground", in the format of the vfts film:
# Rocket Software mark, a cold open with music only, numbered scenes voice_01.mp3 ..., the same
# Rocket Software mark at the end, then a short disclaimer card.
# The picture follows the extension-SDK film (CAB_video_full_v5): dark screens, neon cards, one
# headline per beat with its key phrase in colour, a chapter label in the top bar, chapter title cards.
# Order (the user's): what MongoDB is and is known for; what Vertica is; why this benchmark (vfts beat
# Elasticsearch and OpenSearch, MongoDB Search came to the Community Edition); the fair rules; the
# results; where MongoDB wins; what was built; the verdict; GitHub. Vertica speaks from strength.
# Every number is in the repository (README "In short" and "Results", results/summary.md).
# Built into the Word file and into ../narration.md by build_docx.py; edit the words here only.

TITLE = "Vertica on MongoDB's Home Ground. Search, Documents and Keys, Measured."
VERSION = "Version 2.0, 27 November 2026"
WPM = 140              # reading pace for the lengths shown per scene
MAX_SECONDS = 660      # the whole film stays under 11 minutes

# Film clock outside the narration (seconds), as in the vfts film
OPEN_MARK, COLD_OPEN, GAP, HOLD_END, CLOSE_MARK, DISCLAIMER_CARD = 3.0, 12.0, 1.2, 4.0, 3.0, 6.0

RECORD_NOTE = ("To record for version 2.0: every scene is new. Record voice_01.mp3 to voice_13.mp3, one file per "
               "scene, as named under each heading. Version 1 had 14 scenes; its files do not fit this version.")

VISUAL_RULES = [
    "The look of the extension-SDK film: a dark navy background with a faint glow, thin neon cards joined by lines with moving dots, nothing crowded.",
    "Top bar on every screen: the VERTICA wordmark with \"VFTS ON MONGODB'S HOME GROUND\" at the left, the chapter at the right, e.g. \"03 | THE CHALLENGE\".",
    "One headline per beat, centred at the top, with its key phrase in colour: cyan or blue for what Vertica wins, amber for the point to remember, rose for what MongoDB wins or for a limit; a small grey line under it; sometimes a small pill above it (MEASURED, HOME GROUND, NO TRICKS).",
    "Chapter title cards: one word or two, large, in the chapter's colour, with a small pill above (CHAPTER 1 ...), on an empty screen, about 2 s, music only.",
    "Numbers as in the SDK film's \"Not just possible. Fast.\": one row per system, a track with a moving dot, the value at the right; then the factor in amber on one line. Colours as in the repository's charts: blue = Vertica with vfts, rose = MongoDB Search, grey = MongoDB $text, orange = Elasticsearch, green = OpenSearch.",
    "Code and requests in dark cards with a small label (SEARCH, FETCH, GET, CALL), monospace, a few words lit; results as small tables in the same cards.",
    "One number at a time: what the voice says is lit, the rest dims. Every number on screen is from results/ (README \"In short\").",
    "Product names as plain text in cards, no logos of other companies.",
]

OPENING = ("Not spoken. The Rocket Software mark (the opening bumper, about 3 s), then a cold open with music only "
           "(about 12 s): on the dark screen a document card {\"_id\": 42, ...} drops into a glowing store and comes back "
           "out on a key, again and again, faster each time: MongoDB's game. A cyan line enters from the left: the VERTICA "
           "card arrives and the same key is answered by it too. Title: \"Vertica on MongoDB's home ground.\" with "
           "\"home ground\" in amber.")

# (number, title, mp3, on screen, paragraphs)
SCENES = [
    # ---- 01 the home team
    ("1", "MongoDB: the home team", "voice_01.mp3",
     "Chapter label \"01 | THE HOME TEAM\". Beat 1: headline \"MongoDB stores documents.\" A JSON card builds field by field (_id, from, subject, body); no schema grid behind it. "
     "Beat 2: \"Known for one thing above all: the key.\" (\"the key\" in amber): an application card asks for _id 42, a line runs into the MongoDB card and back, the timer stamps 0.025 ms. "
     "Beat 3: three small cards light in turn under the headline \"What MongoDB is known for.\": key-value lookups · fast single-document writes · a flexible data model. "
     "Beat 4: \"And now it searches too.\" (\"searches\" in rose): a MongoDB Search card (Lucene) snaps in next to the store; a pill \"COMMUNITY EDITION\" lights",
     ["MongoDB is the best-known document database. An application stores each record as one document, with "
      "no fixed schema, and gets it back by its key in a fraction of a millisecond.",
      "That is what MongoDB is known for: fast key-value lookups, quick writes of single documents, and a data "
      "model developers like. And since MongoDB Search came to the Community Edition, the same database also "
      "searches the text of those documents, with a Lucene index running next to it."]),

    # ---- 02 the champion
    ("2", "Vertica: built for the hard part", "voice_02.mp3",
     "Chapter label \"02 | VERTICA\". Beat 1: headline \"Vertica is built for scale.\" (\"scale\" in cyan): the VERTICA card in the centre, five node cards around it light up in parallel, columns stream through them, a counter runs into the billions of rows. "
     "Beat 2: \"Open from the inside.\" (in cyan): a UDx card (C++) slides into the engine card and glows with it; pill \"SAME ENGINE · SAME SECURITY\". "
     "Beat 3: \"That is how vfts was built.\": the UDx card becomes \"vfts · full-text search\"; chips appear one by one: BM25 ranking · phrases · w/5 · indemn* · holmse~ · SQL",
     ["Vertica is built for the hard part of data: SQL over billions of rows, column by column, in parallel on "
      "every node. And it is open from the inside. An extension written in C++, a UDx, runs inside the engine, "
      "next to the data, with the engine's own speed and security.",
      "That is how V-F-T-S was built: full-text search inside Vertica. Ranking, phrases, words near each "
      "other, prefixes and fuzzy words, all in SQL."]),

    # ---- 03 the challenge
    ("3", "The next question", "voice_03.mp3",
     "Chapter label \"03 | THE CHALLENGE\". Beat 1: headline \"vfts already beat the search engines.\" (\"beat\" in cyan): three rows as in the SDK film's speed bars, Hebrew Wikipedia: vfts 20,138, OpenSearch 10,166, Elasticsearch 10,100 queries per second; amber line \"up to 2× · same answers\"; small grey line \"published vfts benchmark\". "
     "Beat 2: \"The obvious next question: what about MongoDB?\" (\"MongoDB\" in rose): the two search-engine cards fade; a MongoDB card slides in. "
     "Beat 3: \"MongoDB Search had just come to the Community Edition.\": pill \"COMMUNITY EDITION\" stamps on the card. "
     "Beat 4: \"So we went to its home ground. On purpose.\" (\"On purpose.\" in amber): five cards fill a row: search · search with documents · by key · filters and facets · new documents",
     ["V-F-T-S had already been measured against the search engines themselves, Elasticsearch and OpenSearch, "
      "on the same machine, with the same data and the same queries. It returned the same answers, and served "
      "more searches per second on all five collections, up to twice as many.",
      "So the obvious next question was: what about MongoDB? MongoDB Search had just come to the Community "
      "Edition. We took Vertica to MongoDB's home ground, on purpose: search inside an operational store, "
      "documents by their key, filters and facets, new documents, and how soon they are found."]),

    # ---- 04 the rules
    ("4", "No tricks", "voice_04.mp3",
     "Same chapter. Pill \"NO TRICKS\". Beat 1: headline \"Vertica at its best. Every number earned.\" (\"earned\" in amber). "
     "Beat 2: rule cards flip in one at a time: one machine, one system at a time · MongoDB Search with a 16 GB heap, like the search engines · five collections: Enron 517,401 emails, PubMed 932,746, MS MARCO 8,841,823 passages, Hebrew and Arabic Wikipedia · the same queries · a native client each · 3 rounds. "
     "Beat 3: \"The same answers.\" (in cyan): MRR@10 tiles vfts 0.1815 and MongoDB Search 0.1812, a green check. "
     "Beat 4: \"Calibrated.\": vfts today against published, within 2%, a green check",
     ["The aim was to show Vertica at its best, and to earn every number. Vertica got every advantage an "
      "extension can give it. MongoDB got its best: MongoDB Search, with the same memory the search engines "
      "had.",
      "One machine, one system at a time. Five collections, from half a million emails to nearly nine million "
      "web passages, Hebrew and Arabic included. The same queries, a native client on each side, three rounds. "
      "First check: the same answers. On nearly seven thousand real questions, the relevance was point one "
      "eight one five against point one eight one two. And V-F-T-S was measured again first, within two percent "
      "of its published numbers."]),

    # ---- 05 search
    ("5", "Search", "voice_05.mp3",
     "Chapter card \"Search\" (cyan), pill \"CHAPTER 1\". Chapter label \"04 | SEARCH\". Beat 1: headline \"Thirty-two clients. Five collections.\": the throughput chart (results/charts/throughput.svg) grows collection by collection, vfts blue, MongoDB Search rose, Elasticsearch and OpenSearch faint; the factor stamps on each: 3.06×, 3.17×, 2.67×, 4.43×, 4.85×. "
     "Beat 2: speed rows for Hebrew Wikipedia: vfts 20,138, MongoDB Search 4,542 per second. "
     "Beat 3: \"One client: under 3 ms.\": latency rows vfts 0.58 to 2.95 ms, MongoDB Search 3.40 to 9.33 ms. "
     "Beat 4: \"Why: one hop less.\" (in cyan): two paths drawn: mongod → gRPC → mongot → back (a longer rose line), and the search inside the Vertica card (a short cyan line). "
     "Beat 5: \"$text: no contender.\" (in rose): \"14 of 40 queries can be written\", \"7 per second\", in grey",
     ["First, search. Thirty-two clients at once. V-F-T-S answered two point seven to four point nine times "
      "as many searches per second as MongoDB Search, on all five collections. On the Hebrew Wikipedia: twenty "
      "thousand, against four and a half thousand. With one client, a search took under three "
      "milliseconds on average, against three to nine.",
      "MongoDB Search runs the same Lucene as Elasticsearch, but every search leaves the database for another "
      "process and comes back. V-F-T-S searches inside the database. And MongoDB's older built-in text index "
      "is no contender: it can express only a third to two thirds of the queries, and takes up to three seconds a query."]),

    # ---- 06 home ground: search with documents
    ("6", "Search, with the documents", "voice_06.mp3",
     "Chapter card \"Home ground\" (amber), pill \"CHAPTER 2\". Chapter label \"05 | HOME GROUND\". Beat 1: headline \"A search page wants the documents.\": a search box, ten result cards each with its text. "
     "Beat 2: \"So vfts got a document store.\" (in cyan): texts slide into one strip in id order, the strip glows as memory-mapped, copied to every node card. "
     "Beat 3: the fetch chart (results/charts/fetch.svg), then speed rows MS MARCO: vfts 3,494, MongoDB 682 per second; amber line \"1.6 to 5.1×\"",
     ["A search page wants more than ids. It wants the hits with their text, and MongoDB returns them in one "
      "pipeline. So V-F-T-S got a document store: every text, in id order, memory-mapped on every node.",
      "A search with its top ten documents: one point six to five times as fast as MongoDB. On the nine "
      "million passages, three and a half thousand per second, against under seven hundred."]),

    # ---- 07 home ground: the key
    ("7", "One document, by its key", "voice_07.mp3",
     "Same chapter. Pill \"HOME GROUND\". Beat 1: headline \"MongoDB's core move: one document by its key.\" (\"by its key\" in amber): MongoDB speed row 262,099 per second, timer 0.025 ms. "
     "Beat 2: \"A column store is not built for that.\" (in rose): a plain SQL SELECT ... WHERE doc_id = 42 card, a red timer 4.6 to 18.5 ms. "
     "Beat 3: \"So vfts serves it directly.\" (in cyan): the broker card reads the document store strip itself; a thin line to the user's own Vertica session card with a lock: \"proof the user may read\". "
     "Beat 4: speed rows MS MARCO: vfts 1,256,301, MongoDB 260,355 per second; one client 0.011 to 0.017 ms against 0.025 ms; amber line \"3.1 to 4.8× at its own game\"",
     ["Now the heart of MongoDB's home ground: one document, by its key. MongoDB does it in twenty-five "
      "microseconds, a quarter of a million times a second. A column store is not built for that. In plain "
      "SQL, a single lookup takes milliseconds.",
      "So V-F-T-S serves it directly. The front end reads the document store itself, while the user's own "
      "Vertica session proves that the user may read it. Three quarters of a million to one and a quarter "
      "million reads per second, at eleven to seventeen microseconds each. Three to almost five times "
      "MongoDB, at its own game."]),

    # ---- 08 filters and facets
    ("8", "Filters and facets", "voice_08.mp3",
     "Same chapter. Beat 1: headline \"Every email gets a custodian.\": 150 custodian chips, 10 marked \"legal hold\". "
     "Beat 2: \"In Vertica, it is a column.\" (in cyan): one column joins the index card in one move; on the MongoDB side every document card is rewritten and indexed again; speed rows Enron: vfts 0.5 s, MongoDB 27.3 s; amber \"54×\". "
     "Beat 3: \"Top ten among those on hold: 4.2×\" (13,694 against 3,260 per second). "
     "Beat 4: \"A facet: count every match, per custodian.\": a bar chart per custodian fills; rows MS MARCO: vfts 0.81 ms, MongoDB 210.75 ms; amber \"48×\"",
     ["Next, data next to the text. As in a legal case, every email gets a custodian. In Vertica, that is a "
      "column, added to every document in half a second. MongoDB rewrites every document and indexes it "
      "again: twenty-seven seconds.",
      "The top ten among the custodians on legal hold: four times as fast in V-F-T-S. And counting every "
      "match of a question per custodian, a facet, on the nine million passages: under one millisecond, "
      "against two hundred and eleven. Forty-eight times."]),

    # ---- 09 freshness
    ("9", "How soon is a new document found", "voice_09.mp3",
     "Same chapter. Beat 1: headline \"A new document. How soon is it found?\": a new card with its own word drops into both systems; two stopwatches start. "
     "Beat 2: speed rows (shorter is better): vfts 25 ms, MongoDB Search 801 ms; the rose path shows mongot reading the change stream. "
     "Beat 3: amber line \"32× sooner\"",
     ["How soon is a new document found? In V-F-T-S, every committed row is searchable at once: twenty-five "
      "milliseconds from the start of the write. MongoDB Search waits until its index process has read the "
      "change: eight hundred milliseconds. Thirty-two times sooner in Vertica."]),

    # ---- 10 where MongoDB wins
    ("10", "Where MongoDB wins", "voice_10.mp3",
     "Chapter label \"06 | THE SCORE\". Pill \"MEASURED\". Beat 1: headline \"A strong result names its losses.\" (\"its losses\" in rose). "
     "Beat 2: the writes chart (results/charts/writes.svg): MongoDB 5,566 and 10,719, vfts 1,259 and 1,296 documents per second; rose line \"MongoDB 4 to 8×\". "
     "Beat 3: \"Vertica loads many rows at a time.\": one COPY card swallows a batch of document cards. "
     "Beat 4: three cards in rose: index build 1.2 to 3× faster · a smaller search index · a small partial update (0.24 s against 0.33 s)",
     ["A strong result names its losses. MongoDB wins many small writes, one document per request: five and a "
      "half to ten and a half thousand per second, against about thirteen hundred. Each Vertica commit is a "
      "catalog transaction; MongoDB appends to a journal. Vertica is built to load many rows at a time, and "
      "that is how writes should reach it.",
      "MongoDB also builds its search index one point two to three times faster, keeps it smaller, and wins a "
      "small partial update. Every one of these is measured and published."]),

    # ---- 11 what was built
    ("11", "What was built", "voice_11.mp3",
     "Chapter card \"What was built\" (cyan), pill \"VFTS 0.6.0\". Chapter label \"07 | BUILT\". Four cards appear one by one, each with one line of code in a dark card: "
     "document store: CALL vfts.refresh_docs('notes'); · serve documents: --docs store | direct | input · writes: POST /notes/_doc, group commit · terms: vfts_cli terms ... indemn*. "
     "Last line: \"Every function: syntax, purpose, a full example.\" with \"full example\" in amber",
     ["To get here, V-F-T-S version zero point six added four things, each one call or one switch. A document "
      "store, made with one call: refresh docs. Three ways to serve documents: from the store, directly by the "
      "front end, or from the table itself, under its row access policies. Writes over HTTP, with group "
      "commit. And a small tool that shows what a word expands to. Every one is documented with its syntax "
      "and a full, real example."]),

    # ---- 12 the verdict
    ("12", "The verdict", "voice_12.mp3",
     "Chapter label \"08 | VERDICT\". Beat 1: headline \"On MongoDB's own ground.\" Tiles stamp in one by one, blue: search 2.7 to 4.9× · with documents up to 5× · by key up to 4.8× · facets 48× · new data found 32× sooner; then one tile with a green check: the same answers. "
     "Beat 2: one rose tile: \"MongoDB: single-document writes, index build\". "
     "Beat 3: headline \"Search. Documents. Keys. Facets. Freshness. Vertica leads.\" with \"Vertica leads.\" in cyan; the glance card (results/charts/glance.svg)",
     ["So, the verdict. On MongoDB's own ground, Vertica with V-F-T-S searches nearly three to five times faster. It "
      "returns searches with their documents up to five times faster, reads a document by its key up to "
      "almost five times faster, counts facets forty-eight times faster, and finds new data thirty-two times "
      "sooner. With the same answers, on the same machine.",
      "MongoDB keeps its lead for a stream of single-document writes, and for building its index. Search, "
      "documents, keys, facets and freshness: Vertica leads."]),

    # ---- 13 GitHub
    ("13", "On GitHub: run it yourself", "voice_13.mp3",
     "Chapter label \"09 | RUN IT\". github.com/mogomo/vertica-vs-mongodb large, with a QR code, and github.com/mogomo/vfts under it; the repository page scrolls past (README, results/charts); bench/vertica/run_vfts.sh and bench/mongo/run_throughput.sh typed in a terminal card. "
     "Last screen as in the SDK film: \"Vertica. On any ground.\" with \"On any ground.\" in amber, the VERTICA wordmark under it",
     ["Every script, every recorded run and every chart is on GitHub: the repository vertica vs mongodb, and "
      "V-F-T-S version zero point six. Don't take our word for it. Run it on your own machine.",
      "Vertica was built for analytics at scale. With one extension, it met a document database on its own "
      "ground, and led."]),
]

CLOSING = ("Not spoken. After the last word: a 4 s hold on \"Vertica. On any ground.\", then the same Rocket "
           "Software mark as at the start (the closing bumper, about 3 s), then the short disclaimer card below "
           "as the very last frame (about 6 s).")

# short: on screen after the closing logo, and in the video description
DISCLAIMER = ("A personal demonstration, provided \"as is\", without warranty of any kind. Not part of Rocket "
              "Software's Vertica offering, not endorsed by Rocket Software or MongoDB, Inc. Results of one "
              "machine and one configuration. All brands belong to their respective owners and are mentioned "
              "for reference only.")
