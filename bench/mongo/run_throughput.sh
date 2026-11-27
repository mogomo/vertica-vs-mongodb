#!/bin/bash
# Throughput (32 clients) and latency (1 client) of MongoDB Search ($search) and of the built-in
# $text index, with the method of the vfts benchmark (vfts bench/plan_c/stage1.sh, step f1):
# the same query sets, at least 20,000 requests for 32 clients (the set repeated), one warm-up run
# and 3 measured runs per test (32 clients: the best q/s; 1 client: the best time per query),
# 3 rounds, CPU governor "performance". Client: build/mongoload (libmongoc, the counterpart of
# vfts's tools/httpload).
#
#   bench/mongo/run_throughput.sh [rounds]        (MONGO_SETS="enron pubmed ..." MONGO_KINDS="search text")
set -u
cd "$(dirname "$0")/../.."
ROUNDS=${1:-3}
SETS=${MONGO_SETS:-enron pubmed msmarco wiki_he wiki_ar}
KINDS=${MONGO_KINDS:-search text}
VQ=${VFTS_QUERIES:-$HOME/vfts/bench/queries}
DATA=${VFTS_DATA:-$HOME/vfts_data}
O=out/tp; mkdir -p "$O" results
RES=results/mongo_throughput.jsonl
export MONGO_URI="mongodb://admin:$(cat "$HOME/mongo_bench/secrets/admin.pw")@127.0.0.1:27017/?directConnection=true&authSource=admin"
qfile() { case $1 in msmarco) echo "$DATA/msmarco/queries.dev.small.tsv" ;; *) echo "$VQ/$1_x25.tsv" ;; esac; }
lfile() { case $1 in msmarco) echo "$DATA/msmarco/queries.dev.small.tsv" ;; *) echo "$VQ/$1.tsv" ;; esac; }
extra() { case $1 in msmarco) echo "--plain" ;; wiki_he|wiki_ar) echo "--mode exact" ;; *) echo "" ;; esac; }
log() { echo "$(date +%H:%M:%S) $*" >&2; }
W() {   # tag command...: run it, append its JSON line with the tag to the results
    local tag=$1; shift
    local out; out=$("$@" 2> "$O/$tag.err") || log "$tag: exit $?: $(head -c 300 "$O/$tag.err")"
    [ -n "$out" ] && python3 -I -c 'import json,sys; d=json.loads(sys.argv[2]); d["tag"]=sys.argv[1]; print(json.dumps(d))' "$tag" "$out" | tee -a "$RES"
}
governor() { for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo "$1" | sudo -n tee "$g" > /dev/null 2>&1 || break; done; }

for ds in $SETS; do for kind in $KINDS; do
    if [ "$kind" = text ]; then
        # $text scores every match (no top-k pruning: seconds for a query of frequent words), so its
        # sets are smaller: the queries it can express once per x25 set (32 clients) and once
        # (1 client); MS MARCO: the first 1,000 questions (32 clients) and the first 200 (1 client)
        [ -f "$O/text_${ds}_c32.req" ] || python3 -I bench/mongo/translate.py "$ds" "$(qfile "$ds")" --kind text $(extra "$ds") --dump "$O/text_${ds}_c32.req" >&2
        [ -f "$O/text_${ds}_c1.req" ] || python3 -I bench/mongo/translate.py "$ds" "$(lfile "$ds")" --kind text $(extra "$ds") --dump "$O/text_${ds}_c1.req" >&2
        if [ "$ds" = msmarco ]; then
            head -1000 "$O/text_${ds}_c32.req" > "$O/t.req" && mv "$O/t.req" "$O/text_${ds}_c32.req"
            head -200 "$O/text_${ds}_c1.req" > "$O/t.req" && mv "$O/t.req" "$O/text_${ds}_c1.req"
        fi
        continue
    fi
    [ -f "$O/${kind}_${ds}_c32.req" ] || python3 -I bench/mongo/translate.py "$ds" "$(qfile "$ds")" --kind "$kind" $(extra "$ds") --dump "$O/${kind}_${ds}_c32.req" --min 20000 >&2
    [ -f "$O/${kind}_${ds}_c1.req" ] || python3 -I bench/mongo/translate.py "$ds" "$(lfile "$ds")" --kind "$kind" $(extra "$ds") --dump "$O/${kind}_${ds}_c1.req" >&2
done; done

old=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2> /dev/null || echo powersave)
governor performance
sudo -n systemctl stop apt-daily.timer apt-daily-upgrade.timer 2> /dev/null   # no updates during a measurement
for r in $(seq 1 "$ROUNDS"); do
    for ds in $SETS; do for kind in $KINDS; do
        [ "$kind" = text ] && continue
        log "round $r $kind $ds"
        W "r${r}_mongo_${kind}_${ds}_c32" timeout 1800 build/mongoload "$O/${kind}_${ds}_c32.req" --clients 32 --repeat 3
        W "r${r}_mongo_${kind}_${ds}_c1" timeout 1800 build/mongoload "$O/${kind}_${ds}_c1.req" --clients 1 --repeat 3 --times "$O/r${r}_${kind}_${ds}_c1.times"
    done; done
done
# $text: one pass of each set, no warm-up, no repeat (its queries take seconds: 7 queries per
# second at 32 clients on Enron, where MongoDB Search answers 2,500)
case " $KINDS " in *" text "*)
    for ds in $SETS; do
        log "text $ds"
        W "r1_mongo_text_${ds}_c32" timeout 3600 build/mongoload "$O/text_${ds}_c32.req" --clients 32 --warmup 0 --repeat 1
        W "r1_mongo_text_${ds}_c1" timeout 3600 build/mongoload "$O/text_${ds}_c1.req" --clients 1 --warmup 0 --repeat 1
    done ;;
esac
governor "$old"
sudo -n systemctl start apt-daily.timer apt-daily-upgrade.timer 2> /dev/null
log "done"
