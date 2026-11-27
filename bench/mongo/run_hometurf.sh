#!/bin/bash
# MongoDB on its home ground, with the method of the throughput tests (build/mongoload: one warm-up
# run, 3 measured runs; 32 clients: best q/s; 1 client: best time per request):
#   fetch  the top 10 of each search with the documents ($search + the documents)
#   get    a document by _id (find)
#   j3/j4  search among the custodians on hold / matches per custodian (bench/mongo/join_mongo.py)
#   write  a new document per request (insert, default write concern); one pass, then removed
#   fresh  time until a new document is searchable (bench/freshness.py)
#
#   bench/mongo/run_hometurf.sh [rounds]      (HT_SETS, HT_WRITE_SETS, HT_STEPS="fetch get join write fresh")
set -u
cd "$(dirname "$0")/../.."
ROUNDS=${1:-3}
SETS=${HT_SETS:-enron pubmed msmarco wiki_he wiki_ar}
WSETS=${HT_WRITE_SETS:-enron msmarco}
STEPS=${HT_STEPS:-fetch get join write fresh}
VQ=${VFTS_QUERIES:-$HOME/vfts/bench/queries}
DATA=${VFTS_DATA:-$HOME/vfts_data}
O=out/ht; mkdir -p "$O" results
RES=results/mongo_hometurf.jsonl
export MONGO_URI="mongodb://admin:$(cat "$HOME/mongo_bench/secrets/admin.pw")@127.0.0.1:27017/?directConnection=true&authSource=admin"
qfile() { case $1 in msmarco) echo "$DATA/msmarco/queries.dev.small.tsv" ;; *) echo "$VQ/$1_x25.tsv" ;; esac; }
lfile() { case $1 in msmarco) echo "$DATA/msmarco/queries.dev.small.tsv" ;; *) echo "$VQ/$1.tsv" ;; esac; }
extra() { case $1 in msmarco) echo "--plain" ;; wiki_he|wiki_ar) echo "--mode exact" ;; *) echo "" ;; esac; }
log() { echo "$(date +%H:%M:%S) $*" >&2; }
W() {
    local tag=$1; shift
    local out; out=$("$@" 2> "$O/$tag.err") || log "$tag: exit $?: $(head -c 300 "$O/$tag.err")"
    [ -n "$out" ] && python3 -I -c 'import json,sys; d=json.loads(sys.argv[2]); d["tag"]=sys.argv[1]; print(json.dumps(d))' "$tag" "$out" | tee -a "$RES"
}
cycle() { local f=$1 n=$2 out=$3; : > "$out"; while [ "$(wc -l < "$out")" -lt "$n" ]; do cat "$f" >> "$out"; done; }
governor() { for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo "$1" | sudo -n tee "$g" > /dev/null 2>&1 || break; done; }
has() { case " $STEPS " in *" $1 "*) return 0 ;; esac; return 1; }

# requests
for ds in $SETS; do
    python3 -I bench/hometurf.py "$ds" >&2
    if has fetch; then
        [ -f "$O/fetch_${ds}_c32.req" ] || python3 -I bench/mongo/translate.py "$ds" "$(qfile "$ds")" --kind fetch $(extra "$ds") --dump "$O/fetch_${ds}_c32.req" --min 20000 >&2
        [ -f "$O/fetch_${ds}_c1.req" ] || python3 -I bench/mongo/translate.py "$ds" "$(lfile "$ds")" --kind fetch $(extra "$ds") --dump "$O/fetch_${ds}_c1.req" >&2
    fi
done
if has join; then
    python3 -I bench/mongo/join_mongo.py enron "$VQ/enron.tsv" >&2
    python3 -I bench/mongo/join_mongo.py msmarco "$DATA/msmarco/queries.dev.small.tsv" --plain >&2
    for ds in enron msmarco; do for j in j3 j4; do cycle "out/join_mongo_${ds}_$j.req" 20000 "$O/${j}_${ds}_c32.req"; done; done
fi

old=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2> /dev/null || echo powersave)
governor performance
sudo -n systemctl stop apt-daily.timer apt-daily-upgrade.timer 2> /dev/null
for r in $(seq 1 "$ROUNDS"); do
    for ds in $SETS; do
        if has fetch; then
            log "round $r fetch $ds"
            W "r${r}_mongo_fetch_${ds}_c32" timeout 1800 build/mongoload "$O/fetch_${ds}_c32.req" --clients 32 --repeat 3
            W "r${r}_mongo_fetch_${ds}_c1" timeout 1800 build/mongoload "$O/fetch_${ds}_c1.req" --clients 1 --repeat 3
        fi
        if has get; then
            log "round $r get $ds"
            W "r${r}_mongo_get_${ds}_c32" timeout 1800 build/mongoload "$O/get_${ds}.mongo.req" --clients 32 --repeat 3
            head -2000 "$O/get_${ds}.mongo.req" > "$O/get_${ds}_c1.mongo.req"
            W "r${r}_mongo_get_${ds}_c1" timeout 1800 build/mongoload "$O/get_${ds}_c1.mongo.req" --clients 1 --repeat 3
        fi
    done
    if has join; then
        for ds in enron msmarco; do for j in j3 j4; do
            log "round $r $j $ds"
            W "r${r}_mongo_${j}_${ds}_c32" timeout 1800 build/mongoload "$O/${j}_${ds}_c32.req" --clients 32 --repeat 3
            W "r${r}_mongo_${j}_${ds}_c1" timeout 1800 build/mongoload "out/join_mongo_${ds}_$j.req" --clients 1 --repeat 3
        done; done
    fi
done
if has write; then
    for ds in $WSETS; do
        clean() {
            python3 -I -c 'import sys; sys.path.insert(0, "bench/mongo"); import common; c = common.client()[common.DB][sys.argv[1]]; c.delete_many({"_id": {"$gte": 10**9}})' "$ds"
            sleep 30   # mongot applies the deletes
        }
        clean
        log "write $ds"
        W "mongo_write_${ds}_c32" timeout 1800 build/mongoload "$O/write_${ds}.mongo.req" --clients 32 --warmup 0 --repeat 1
        clean
        head -2000 "$O/write_${ds}.mongo.req" > "$O/write_${ds}_c1.mongo.req"
        W "mongo_write_${ds}_c1" timeout 1800 build/mongoload "$O/write_${ds}_c1.mongo.req" --clients 1 --warmup 0 --repeat 1
        clean
    done
fi
if has fresh; then
    log "freshness"
    python3 -I bench/freshness.py mongo enron --n 20
fi
governor "$old"
sudo -n systemctl start apt-daily.timer apt-daily-upgrade.timer 2> /dev/null
log "done"
