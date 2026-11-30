"""facts.py - every number the film shows, copied from results/summary.md (bench/report.py).

Collections in the order of the repository's tables.
"""

SETS = ["enron", "pubmed", "msmarco", "wiki_he", "wiki_ar"]
NAME = {"enron": "Enron", "pubmed": "PubMed", "msmarco": "MS MARCO", "wiki_he": "Wikipedia, Hebrew",
        "wiki_ar": "Wikipedia, Arabic"}
SHORT = {"enron": "Enron", "pubmed": "PubMed", "msmarco": "MS MARCO", "wiki_he": "Wiki Hebrew", "wiki_ar": "Wiki Arabic"}
DOCS = {"enron": 517_401, "pubmed": 932_746, "msmarco": 8_841_823, "wiki_he": 300_000, "wiki_ar": 300_000}
KIND = {"enron": "emails", "pubmed": "abstracts", "msmarco": "web passages", "wiki_he": "articles", "wiki_ar": "articles"}

# Search: throughput, 32 clients (queries per second)
QPS = {"vfts": {"enron": 6832, "pubmed": 11740, "msmarco": 3218, "wiki_he": 20138, "wiki_ar": 17559},
       "mongo": {"enron": 2236, "pubmed": 3703, "msmarco": 1207, "wiki_he": 4542, "wiki_ar": 3620},
       "text": {"enron": 7, "pubmed": 14, "msmarco": 4, "wiki_he": 3, "wiki_ar": 12},
       "es": {"enron": 3902, "pubmed": 7964, "msmarco": 2729, "wiki_he": 10100, "wiki_ar": 10050},
       "os": {"enron": 3881, "pubmed": 8122, "msmarco": 2907, "wiki_he": 10166, "wiki_ar": 10469}}

# Search: latency, one client (mean ms)
MS1 = {"vfts": {"enron": 1.77, "pubmed": 1.01, "msmarco": 2.95, "wiki_he": 0.58, "wiki_ar": 0.66},
       "mongo": {"enron": 6.05, "pubmed": 4.04, "msmarco": 9.33, "wiki_he": 3.40, "wiki_ar": 3.98},
       "text": {"enron": 1329.85, "pubmed": 765.51, "msmarco": 2478.05, "wiki_he": 2784.97, "wiki_ar": 939.45}}

# $text: queries that cannot be written in $text (of 40, 40, -, 30, 30)
TEXT_CANNOT = {"enron": (26, 40), "pubmed": (25, 40), "wiki_he": (10, 30)}

# Search and fetch: the top 10 with their documents, 32 clients (q/s)
FETCH = {"vfts": {"enron": 6499, "pubmed": 11186, "msmarco": 3494, "wiki_he": 6192, "wiki_ar": 6774},
         "mongo": {"enron": 2192, "pubmed": 3340, "msmarco": 682, "wiki_he": 3934, "wiki_ar": 3176}}

# A document by its id, 32 clients (q/s) and one client (ms)
GET = {"direct": {"enron": 926677, "pubmed": 1060906, "msmarco": 1256301, "wiki_he": 756413, "wiki_ar": 824282},
       "mongo": {"enron": 262099, "pubmed": 278833, "msmarco": 260355, "wiki_he": 243648, "wiki_ar": 244533}}
GET_MS1 = {"direct": (0.011, 0.017), "mongo": (0.025, 0.026), "sql": (4.64, 18.54)}

# Filters and facets
J1 = {"vfts": 0.505, "mongo": 27.3}                 # Enron, add an attribute to every document (s)
J2 = {"vfts": 0.329, "mongo": 0.24}                 # Enron, change it for 1% (s)
J3 = {"vfts": 13694, "mongo": 3260}                 # Enron, top 10 among custodians on hold, 32 clients (q/s)
J4_MS = {"vfts": 0.81, "mongo": 210.75}             # MS MARCO, matches per custodian, one client (ms)
J4_QPS = {"vfts": 2280, "mongo": 48}                # MS MARCO, matches per custodian, 32 clients (q/s)

# Writes, 32 clients (docs/s)
WRITES = {"vfts": {"enron": 1259, "msmarco": 1296}, "mongo": {"enron": 5566, "msmarco": 10719}}

# Time until a new document is searchable (Enron, median ms)
FRESH = {"vfts": 25.37, "mongo": 801.23, "text": 3.14}
# every round (ms from the start of the write until a search finds the new document), Enron, 20 rounds:
# results/freshness.jsonl (MongoDB) and results/vfts_hometurf.jsonl (vfts, tsearch on the live view)
FRESH_ROUNDS = {
    "vfts": [45.36, 24.64, 24.04, 21.75, 23.88, 28.16, 27.53, 29.1, 27.98, 28.29, 28.65, 30.76, 27.07, 23.76, 24.36,
             25.31, 23.04, 23.39, 25.42, 23.95],
    "mongo": [880.96, 801.25, 803.29, 800.86, 801.58, 800.65, 802.75, 801.21, 800.36, 799.67, 802.09, 800.15, 881.42,
              801.15, 801.2, 800.63, 801.44, 801.72, 801.76, 800.93],
    "text": [2.58, 4.74, 3.51, 2.98, 3.0, 3.35, 3.55, 3.24, 2.95, 3.21, 3.07, 2.66, 2.88, 2.86, 3.61, 2.97, 5.71, 3.48,
             3.52, 2.39]}
FRESH_WRITE = {"vfts": 17.51, "mongo": 2.78, "text": 2.55}       # median ms of the write itself
FRESH_MAX = {"vfts": 45.36, "mongo": 881.42, "text": 5.71}

# Index build (s): MongoDB Search index, vfts 0.6 build + merge
BUILD = {"mongo": {"enron": 35.9, "pubmed": 56.2, "msmarco": 114.7, "wiki_he": 54.3, "wiki_ar": 84.9},
         "vfts": {"enron": 60.6, "pubmed": 70.4, "msmarco": 341.5, "wiki_he": 142.6, "wiki_ar": 106.2}}

# Index build (s): vfts create_index alone, the index searchable (results/vfts_hometurf.jsonl "build_s");
# BUILD["vfts"] above adds the merge into one segment that the search tests used ("index_s")
BUILD_SEARCHABLE = {"enron": 31.1, "pubmed": 30.4, "msmarco": 167.3, "wiki_he": 91.0, "wiki_ar": 65.6}

# Index size (MB on disk): vfts index tables (stored in the database), MongoDB Search index, vfts node cache
SIZE = {"tables": {"enron": 289, "pubmed": 395, "msmarco": 1599, "wiki_he": 745, "wiki_ar": 525},
        "mongo": {"enron": 357, "pubmed": 569, "msmarco": 2424, "wiki_he": 1127, "wiki_ar": 593},
        "cache": {"enron": 599, "pubmed": 630, "msmarco": 2787, "wiki_he": 1233, "wiki_ar": 933}}

# Writes, one client (ms per document)
WRITE_MS1 = {"vfts": {"enron": 13.88, "msmarco": 16.14}, "mongo": {"enron": 1.79, "msmarco": 2.85}}

# J2 on MS MARCO (s): change the attribute for 1%
J2_MS = {"vfts": 2.812, "mongo": 3.53}

# Sizes (MB), Enron
ENRON_COLLECTION_MB, ENRON_DOCSTORE_MB = 373, 925

# Relevance, MS MARCO
MRR = {"vfts": 0.1815, "mongo": 0.1812}


def x(a: float, b: float) -> float:
    return a / b

# Less memory than the index (vfts 0.7.0; README "When the index does not fit in memory"): 32 clients, q/s.
# Budget = a share of the vfts node cache (the larger index), the same bytes for both systems.
# None: did not finish.
MEM = {("enron", 25): {"vfts": 7242, "mongo": 72}, ("enron", 10): {"vfts": 7257, "mongo": None},
       ("msmarco", 10): {"vfts": 883, "mongo": 42}}

# Writes, vfts 0.8.0 (results/summary.md "New documents, measured again"): 32 clients, documents per second.
# vfts: the better of "after the commit" and "--journal, into the table"; MongoDB: insert.
WRITES080 = {("enron", "s1"): (18904, 7243), ("msmarco", "s1"): (21575, 5849),
             ("enron", "b100"): (31714, 13433), ("enron", "b1000"): (39801, 11045),
             ("msmarco", "b100"): (50981, 49845), ("msmarco", "b1000"): (87960, 34925)}
WRITES_SCENE = {"docs": 100000, "mongo_s": 14.0, "vfts_ack_s": 4.5, "vfts_table_s": 5.0}   # the recorded scene run
