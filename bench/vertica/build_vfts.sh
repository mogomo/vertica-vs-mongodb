#!/bin/bash
# The index build of vfts measured again with the vfts installed now (0.5.0 and later merge on
# several threads; the published build times are of 0.4.1, whose merge ran on one thread), with
# the options of the vfts benchmark (bench/load_vertica.sh: lang, reorder for Enron and PubMed),
# under a name of its own (b_<set>) on the same table, dropped again afterwards.
#
#   bench/vertica/build_vfts.sh [sets...]       (VSQL_* connection in the environment)
#
# Appends {"set", "test": "build", "build_s", "merge_s", "index_s", "cache_mb"} to results/vfts_hometurf.jsonl.
set -u
cd "$(dirname "$0")/../.."
SETS=${*:-enron pubmed msmarco wiki_he wiki_ar}
RES=results/vfts_hometurf.jsonl
CACHE=${VFTS_CACHE:-$(ls -d "$HOME"/VDB/*_catalog/vfts 2> /dev/null | head -1)}
now() { date +%s.%N; }
for ds in $SETS; do
    case $ds in wiki_he) lang=he ;; wiki_ar) lang=ar ;; *) lang=en ;; esac
    case $ds in enron|pubmed) reorder=true ;; *) reorder=false ;; esac
    extra=""; case $ds in wiki_*) extra=" on_unsupported=plain" ;; esac   # as the benchmark's indexes (a few words in scripts without spaces)
    ix=b_$ds
    vsql -X -q -c "CALL vfts.drop_index('$ix');" > /dev/null 2>&1
    t0=$(now)
    vsql -X -q -c "CALL vfts.create_index('$ix', 'bench.$ds', 'refresh_every=0 lang=$lang reorder=$reorder$extra');" > /dev/null 2>&1 || { echo "build $ds failed" >&2; continue; }
    t1=$(now)
    vsql -X -q -c "CALL vfts.merge('$ix', 1);" > /dev/null 2>&1 || echo "merge $ds failed" >&2
    t2=$(now)
    cache=$(du -sm "$CACHE/$ix" 2> /dev/null | cut -f1)
    python3 -I -c 'import json,sys; b,m,t0,t1,t2,c=sys.argv[2:8]; print(json.dumps({"set": sys.argv[1], "test": "build", "build_s": round(float(t1)-float(t0),1), "merge_s": round(float(t2)-float(t1),1), "index_s": round(float(t2)-float(t0),1), "cache_mb": int(c or 0)}))' \
        "$ds" x x "$t0" "$t1" "$t2" "${cache:-0}" | tee -a "$RES"
    vsql -X -q -c "CALL vfts.drop_index('$ix');" > /dev/null 2>&1
done
