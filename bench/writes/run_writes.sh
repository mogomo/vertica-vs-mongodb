#!/bin/bash
# New documents: MongoDB and vfts (vfts_broker 0.8.0) with the same documents, one system at a time.
#
#   bench/writes/run_writes.sh          (WR_SETS="enron msmarco", WR_STEPS="mongo vfts", VFTS=~/vfts_080)
#
# Per collection, 32 clients and 1 client (tools/mongoload, tools/httpload; one run, no warm-up):
#   one document per request (20,000; 1 client: the first 2,000)
#   100 and 1,000 documents per request (200,000 documents; 1 client: the first 50,000)
# MongoDB (mongod + mongot, the search index on): the insert command, default write concern
#   (majority, journaled: acknowledged once in the journal on disk).
# vfts: through vfts_broker (--mode sql)
#   commit   acknowledged after the COPY committed (group commit; 1 and 4 write sessions)
#   journal  --journal: acknowledged once in the broker's journal on disk (fsync), copied into the
#            table behind it (2 write sessions); "drain" rows: until every document is in the table
#   bulk     _bulk, acknowledged after its COPY committed (4 write sessions), and with --journal
# Then the time until a new document is searchable (bench/freshness.py, 20 rounds, Enron): MongoDB
# Search and $text; vfts with --journal.
# Between runs the new documents are removed and the database's processes are let go idle.
# Results: results/writes.jsonl (tag per run), results/freshness_080.jsonl. Log: done marker WRITES_DONE.
set -u
cd "$(dirname "$0")/../.."
# the Vertica password (VSQL_USER, VSQL_PASSWORD), if kept in a file outside the repository
[ -f "${VT_ENV:-$HOME/mongo_bench/secrets/vt.env}" ] && source "${VT_ENV:-$HOME/mongo_bench/secrets/vt.env}"
SETS=${WR_SETS:-enron msmarco}
STEPS=${WR_STEPS:-mongo vfts}
VFTS=${VFTS:-$HOME/vfts_080}
MB=${MB:-$HOME/mongo_bench}
O=out/wr; RES=results/writes.jsonl; FRES=results/freshness_080.jsonl
J=${WR_JOURNAL:-$HOME/vfts_journal}
BROKER=$VFTS/build/tools/vfts_broker; HTTPLOAD=$VFTS/build/tools/httpload
export MONGO_URI=${MONGO_URI:-"mongodb://admin:$(cat "$MB/secrets/admin.pw")@127.0.0.1:27017/?directConnection=true&authSource=admin"}
log() { echo "$(date +%H:%M:%S) $*"; }
has() { case " $STEPS " in *" $1 "*) return 0 ;; esac; return 1; }
W() {   # W <tag> <command...>: one JSON line from the load generator, tagged, into $RES
    local tag=$1; shift
    local out; out=$("$@" 2> "$O/$tag.err") || log "$tag: exit $?: $(head -c 300 "$O/$tag.err")"
    [ -n "$out" ] && python3 -I -c 'import json,sys; d=json.loads(sys.argv[2]); d["tag"]=sys.argv[1]; print(json.dumps(d))' "$tag" "$out" | tee -a "$RES"
}
governor() { for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo "$1" | sudo -n tee "$g" > /dev/null 2>&1 || break; done; }
DISK=${WR_DISK:-$(lsblk -no pkname "$(df --output=source "$HOME" | tail -1)" 2> /dev/null | head -1)}
written() { awk -v d="$DISK" '$3 == d {print $10}' /proc/diskstats; }     # sectors written to the disk so far
idle() {   # idle <pid>...: until these processes use under 10% of a core over 5 s, the disk has written back what
           # waits (dirty pages under 64 MB) and takes under 10 MB of writes in those 5 s: both systems acknowledge
           # with an fsync, which waits for the disk (at most 10 min)
    local t0; t0=$(date +%s)
    sync
    while :; do
        local a b w0 w1; a=$(for p in "$@"; do awk '{print $14+$15}' "/proc/$p/stat" 2> /dev/null; done | paste -sd+ | bc); w0=$(written)
        sleep 5
        b=$(for p in "$@"; do awk '{print $14+$15}' "/proc/$p/stat" 2> /dev/null; done | paste -sd+ | bc); w1=$(written)
        [ $(( ${b:-0} - ${a:-0} )) -lt 50 ] && [ "$(awk '/^Dirty:/ {print $2}' /proc/meminfo)" -lt 65536 ] && \
            [ $(( ${w1:-0} - ${w0:-0} )) -lt 20480 ] && return 0   # under 0.5 s of CPU, under 10 MB written in 5 s
        [ $(( $(date +%s) - t0 )) -gt 600 ] && { log "not idle after 10 min: $*"; return 0; }
    done
}
mongo_ready() { python3 -I -c '
import sys; sys.path.insert(0, "bench/mongo"); import common
db = common.client()[common.DB]
ok = all((ix := next(iter(db[n].list_search_indexes("vf")), None)) and ix.get("status") == "READY" and ix.get("queryable") for n in sys.argv[1:])
sys.exit(0 if ok else 1)' $SETS 2> /dev/null; }
mongo_start() {
    "$MB/mongodb/bin/mongod" --config "$MB/mongod.conf" --fork --pidfilepath "$MB/mongod.pid" > /dev/null || return 1
    "$MB/start_mongot.sh"; sleep 5
    local t0; t0=$(date +%s)
    until mongo_ready; do [ $(( $(date +%s) - t0 )) -gt 600 ] && { log "search indexes not READY after 10 min"; return 1; }; sleep 5; done
}
mongo_stop() { kill "$(cat "$MB/mongot.pid")" 2> /dev/null; sleep 5; "$MB/mongodb/bin/mongod" --config "$MB/mongod.conf" --shutdown > /dev/null 2>&1; sleep 3; }
vdb() { admintools -t "$1" -d VDB -p "$VSQL_PASSWORD" < /dev/null 2>&1 | tail -1; }
vertica_up() { vsql -X -A -t -c "SELECT 1" 2> /dev/null | grep -q 1; }
vertica_start() { vertica_up && return 0; vdb start_db > /dev/null; for _ in $(seq 1 60); do vertica_up && return 0; sleep 3; done; return 1; }
BP=""
broker() {   # broker <set> <options...>: a broker on 9301 (the previous one stopped; an empty journal each time)
    local ds=$1; shift
    stop_broker
    rm -rf "$J"
    "$BROKER" --port 9301 --schema bench --mode sql --sessions 1 "$@" > "$O/broker.log" 2>&1 &
    BP=$!
    for _ in $(seq 1 50); do curl -s -m 1 -XPOST "localhost:9301/$ds/_count" -d '{}' > /dev/null && return 0; sleep 0.2; done
    log "broker did not start: $(cat "$O/broker.log")"; return 1
}
stop_broker() { [ -n "$BP" ] && { kill "$BP" 2> /dev/null; wait "$BP" 2> /dev/null; }; BP=""; }
first() { head -n "$1" "$2" > "$3"; }   # first <lines> <file> <out>: the no-op line and the first requests

mkdir -p "$O" results
old=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)
governor performance
sudo -n systemctl stop apt-daily.timer apt-daily-upgrade.timer 2> /dev/null
[ -n "$DISK" ] || { log "no disk found for the idle check (set WR_DISK)"; exit 1; }
strings "$BROKER" | grep -q -- '--journal' || { log "$BROKER has no --journal (vfts 0.8.0 needed)"; exit 1; }
log "start: sets $SETS, steps $STEPS, broker $BROKER"
for ds in $SETS; do [ -s "$O/b1000_$ds.vfts.req" ] || python3 -I bench/writes/make_writes.py "$ds"; done

if has mongo; then
    pgrep -x vertica > /dev/null && { log "stopping Vertica"; vdb stop_db > /dev/null; }
    clean() {
        python3 -I -c 'import sys; sys.path.insert(0, "bench/mongo"); import common; c = common.client()[common.DB][sys.argv[1]]; c.delete_many({"_id": {"$gte": 10**9}})' "$1"
        sleep 10; idle $MP        # mongot applies the deletes (and the inserts before them)
    }
    for ds in $SETS; do      # each collection from a fresh start of MongoDB
        log "starting MongoDB for $ds"; mongo_start || { log "MongoDB did not start"; exit 1; }
        MP="$(cat "$MB/mongod.pid") $(cat "$MB/mongot.pid")"
        clean "$ds"
        for f in s1 b100 b1000; do
            log "mongo $f $ds c32"
            W "mongo_${f}_${ds}_c32" timeout 1800 build/mongoload "$O/${f}_$ds.mongo.req" --clients 32 --warmup 0 --repeat 1
            clean "$ds"
            case $f in s1) n=2001 ;; b100) n=501 ;; b1000) n=51 ;; esac
            first $n "$O/${f}_$ds.mongo.req" "$O/${f}_${ds}_c1.mongo.req"
            log "mongo $f $ds c1"
            W "mongo_${f}_${ds}_c1" timeout 1800 build/mongoload "$O/${f}_${ds}_c1.mongo.req" --clients 1 --warmup 0 --repeat 1
            clean "$ds"
        done
        if [ "$ds" = enron ]; then log "freshness mongo"; python3 -I bench/freshness.py mongo enron --n 20 --res "$FRES"; fi
        mongo_stop
    done
fi

if has vfts; then
    clean() {
        vsql -X -q -c "DELETE FROM bench.$1 WHERE doc_id >= 1000000000; COMMIT;" > /dev/null
        vsql -X -q -c "SELECT PURGE_TABLE('bench.$1');" > /dev/null
        vsql -X -q -c "CALL vfts.refresh_index('$1');" > /dev/null 2>&1
        idle "$VP"
    }
    drain() {   # drain <tag> <set> <documents> <start, epoch s>: until every document is in the table
        local n=0
        for _ in $(seq 1 1200); do
            n=$(vsql -X -A -t -c "SELECT COUNT(DISTINCT doc_id) FROM bench.$2 WHERE doc_id >= 1000000000")
            [ "$n" -ge "$3" ] && break; sleep 0.1
        done
        python3 -I -c 'import json,sys,time; print(json.dumps({"test": "drain", "tag": sys.argv[1], "documents": int(sys.argv[2]), "in_table": int(sys.argv[3]), "seconds_from_start": round(time.time() - float(sys.argv[4]), 3)}))' "$1" "$3" "$n" "$4" | tee -a "$RES"
    }
    run() {     # run <tag> <set> <file> <clients> <documents> [drain]
        local t0; t0=$(date +%s.%N)
        log "$1"
        W "$1" timeout 1800 "$HTTPLOAD" 9301 "$3" --clients "$4" --warmup 0 --repeat 1
        [ "${6:-}" = drain ] && drain "$1" "$2" "$5" "$t0"
        clean "$2"
    }
    for ds in $SETS; do      # each collection from a fresh start of Vertica
        pgrep -x vertica > /dev/null && vdb stop_db > /dev/null
        log "starting Vertica for $ds"; vertica_start || { log "Vertica did not start"; exit 1; }
        VP=$(pgrep -x vertica | head -1)
        clean "$ds"
        first 2001 "$O/s1_$ds.vfts.req" "$O/s1_${ds}_c1.vfts.req"
        first 501 "$O/b100_$ds.vfts.req" "$O/b100_${ds}_c1.vfts.req"
        first 51 "$O/b1000_$ds.vfts.req" "$O/b1000_${ds}_c1.vfts.req"
        broker "$ds" --writers 1 && run "vfts_commit1_s1_${ds}_c32" "$ds" "$O/s1_$ds.vfts.req" 32 20000
        broker "$ds" --writers 4 && run "vfts_commit4_s1_${ds}_c32" "$ds" "$O/s1_$ds.vfts.req" 32 20000
        broker "$ds" --writers 1 && run "vfts_commit1_s1_${ds}_c1" "$ds" "$O/s1_${ds}_c1.vfts.req" 1 2000
        rm -rf "$J"
        broker "$ds" --writers 2 --journal "$J" && run "vfts_journal_s1_${ds}_c32" "$ds" "$O/s1_$ds.vfts.req" 32 20000 drain
        broker "$ds" --writers 2 --journal "$J" && run "vfts_journal_s1_${ds}_c1" "$ds" "$O/s1_${ds}_c1.vfts.req" 1 2000 drain
        for f in b100 b1000; do
            broker "$ds" --writers 4 && run "vfts_bulk_${f}_${ds}_c32" "$ds" "$O/${f}_$ds.vfts.req" 32 200000
            broker "$ds" --writers 4 && run "vfts_bulk_${f}_${ds}_c1" "$ds" "$O/${f}_${ds}_c1.vfts.req" 1 50000
            broker "$ds" --writers 2 --journal "$J" && run "vfts_journal_${f}_${ds}_c32" "$ds" "$O/${f}_$ds.vfts.req" 32 200000 drain
            broker "$ds" --writers 2 --journal "$J" && run "vfts_journal_${f}_${ds}_c1" "$ds" "$O/${f}_${ds}_c1.vfts.req" 1 50000 drain
        done
        stop_broker
    done
    log "freshness vfts (journal)"
    rm -rf "$J"
    broker enron --writers 2 --journal "$J"
    WB=$BP; BP=""
    "$BROKER" --port 9302 --schema bench --mode sql --view live --sessions 1 --max-batch 1 --param "mode='stem'" --param max_expansions=100000 > "$O/broker_s.log" 2>&1 &
    SB=$!; sleep 1
    python3 -I bench/freshness.py vfts enron --n 20 --port 9301 --search-port 9302 --res "$FRES" --label "tsearch, live view; written with --journal"
    kill "$SB" "$WB" 2> /dev/null; wait "$SB" "$WB" 2> /dev/null
    vsql -X -q -c "DELETE FROM bench.enron WHERE doc_id >= 2000000000; COMMIT;" > /dev/null
    vsql -X -q -c "CALL vfts.refresh_index('enron');" > /dev/null 2>&1
fi
governor "$old"
sudo -n systemctl start apt-daily.timer apt-daily-upgrade.timer 2> /dev/null
log "WRITES_DONE"
