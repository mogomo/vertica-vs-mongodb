#!/bin/bash
# vfts on the tests of this benchmark, with the method of the vfts benchmark (vfts_broker and
# tools/httpload: one warm-up run, 3 measured runs; 32 clients: best q/s; 1 client: best time per
# request). Run from this repository on the Vertica node, with vfts (0.6.0 or later) in $VFTS
# (default ~/vfts) and the VSQL_* connection in the environment.
#
#   bench/vertica/run_vfts.sh [rounds]     (VT_SETS, VT_WRITE_SETS, VT_STEPS="calib docs fetch get input write fresh";
#                                          VT_SQL_ONLY=1: only the one-statement-per-request runs of fetch and get)
#
#   calib  the published search tests again (tserve, 32 clients and one client): is the machine the same?
#   docs   CALL vfts.refresh_docs for every set (time, size of the document store)
#   fetch  the top 10 of each search with the documents: tserve (document store) and one SQL statement each
#   get    a document by id: tserve (document store), one SQL statement each, and batches of what waits
#   input  gets and fetches with tserve docs='input' (documents read from the table at the start; no store)
#   write  a new document per request through the broker (group commit), one pass, then removed
#   fresh  time until a new document is searchable (bench/freshness.py)
set -u
cd "$(dirname "$0")/../.."
ROUNDS=${1:-3}
VFTS=${VFTS:-$HOME/vfts}
SETS=${VT_SETS:-enron pubmed msmarco wiki_he wiki_ar}
WSETS=${VT_WRITE_SETS:-enron msmarco}
STEPS=${VT_STEPS:-calib docs fetch get input write fresh}
DATA=${VFTS_DATA:-$HOME/vfts_data}
O=out/vt; mkdir -p "$O" results
RES=results/vfts_hometurf.jsonl
BROKER=$VFTS/build/tools/vfts_broker
CACHE=${VFTS_CACHE:-$(ls -d "$HOME"/VDB/*_catalog/vfts 2> /dev/null | head -1)}
HTTPLOAD=$VFTS/build/tools/httpload
qfile() { case $1 in msmarco) echo "$DATA/msmarco/queries.dev.small.tsv" ;; *) echo "$VFTS/bench/queries/$1_x25.tsv" ;; esac; }
lfile() { case $1 in msmarco) echo "$DATA/msmarco/queries.dev.small.tsv" ;; *) echo "$VFTS/bench/queries/$1.tsv" ;; esac; }
modeof() { case $1 in wiki_he|wiki_ar) echo exact ;; *) echo stem ;; esac; }
langof() { case $1 in wiki_he) echo he ;; wiki_ar) echo ar ;; *) echo en ;; esac; }
params() {   # as the vfts benchmark (bench/plan_c/stage1.sh broker_params)
    echo "--param mode='$(modeof "$1")' --param max_expansions=100000"
    [ "$1" = msmarco ] && echo "--param syntax='plain'"
    case $1 in wiki_*) echo "--param lang='$(langof "$1")'" ;; esac
}
log() { echo "$(date +%H:%M:%S) $*" >&2; }
W() {
    local tag=$1; shift
    local out; out=$("$@" 2> "$O/$tag.err") || log "$tag: exit $?: $(head -c 300 "$O/$tag.err")"
    [ -n "$out" ] && python3 -I -c 'import json,sys; d=json.loads(sys.argv[2]); d["tag"]=sys.argv[1]; print(json.dumps(d))' "$tag" "$out" | tee -a "$RES"
}
governor() { for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo "$1" | sudo -n tee "$g" > /dev/null 2>&1 || break; done; }
has() { case " $STEPS " in *" $1 "*) return 0 ;; esac; return 1; }
BP=""
broker() {   # port dataset mode-options...: (re)start a broker
    local port=$1 ds=$2; shift 2
    [ -n "$BP" ] && { kill "$BP" 2> /dev/null; wait "$BP" 2> /dev/null; }
    # shellcheck disable=SC2046
    "$BROKER" --port "$port" --schema bench "$@" $(params "$ds") > "$O/broker_$port.log" 2>&1 &
    BP=$!
    sleep 1
    kill -0 "$BP" 2> /dev/null || { log "broker did not start: $(cat "$O/broker_$port.log")"; BP=""; return 1; }
}
stop_broker() { [ -n "$BP" ] && { kill "$BP" 2> /dev/null; wait "$BP" 2> /dev/null; }; BP=""; }
tofetch() { python3 -I -c 'import json,sys
for l in open(sys.argv[1], encoding="utf-8"):
    p, b = l.rstrip("\n").split("\t", 1); d = json.loads(b); d["fetch"] = True; print(p + "\t" + json.dumps(d))' "$1"; }

# requests: the search requests of the vfts benchmark (bench/plan_c/mkreq.py), with and without fetch
for ds in $SETS; do
    [ -f "$O/v1_$ds.req" ] || python3 -I "$VFTS/bench/plan_c/mkreq.py" "$ds" "$(qfile "$ds")" "$O/v1_$ds.req" --min 20000
    [ -f "$O/l1_$ds.req" ] || python3 -I "$VFTS/bench/plan_c/mkreq.py" "$ds" "$(lfile "$ds")" "$O/l1_$ds.req"
    [ -f "$O/fetch_${ds}_c32.req" ] || tofetch "$O/v1_$ds.req" > "$O/fetch_${ds}_c32.req"
    [ -f "$O/fetch_${ds}_c1.req" ] || tofetch "$O/l1_$ds.req" > "$O/fetch_${ds}_c1.req"
    [ -f "out/ht/get_${ds}.vfts.req" ] && head -2000 "out/ht/get_${ds}.vfts.req" > "$O/get_${ds}_c1.req"
done

if has docs; then
    for ds in $SETS; do
        t0=$(date +%s.%N)
        vsql -X -c "CALL vfts.refresh_docs('$ds');" > "$O/docs_$ds.log" 2>&1 || log "refresh_docs $ds failed: $(cat "$O/docs_$ds.log")"
        t1=$(date +%s.%N)
        f=$(ls -d "$HOME"/VDB/*_catalog/vfts/"$ds"/docs_store.vfd 2> /dev/null | head -1)
        python3 -I -c 'import json,sys,os; print(json.dumps({"set": sys.argv[1], "test": "refresh_docs", "secs": round(float(sys.argv[3]) - float(sys.argv[2]), 1), "store_mb": round(os.path.getsize(sys.argv[4]) / 2**20, 1) if os.path.exists(sys.argv[4]) else None}))' \
            "$ds" "$t0" "$t1" "${f:-none}" | tee -a "$RES"
    done
fi

old=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2> /dev/null || echo powersave)
governor performance
sudo -n systemctl stop apt-daily.timer apt-daily-upgrade.timer 2> /dev/null
for r in $(seq 1 "$ROUNDS"); do
    for ds in $SETS; do
        if [ -z "${VT_SQL_ONLY:-}" ] && { has calib || has fetch || has get; }; then
            broker 9300 "$ds" --mode serve || continue
            if has calib; then
                log "round $r calib $ds"
                W "r${r}_vfts_serve_${ds}_c32" timeout 900 "$HTTPLOAD" 9300 "$O/v1_$ds.req" --clients 32 --repeat 3
                W "r${r}_vfts_serve_${ds}_c1" timeout 900 "$HTTPLOAD" 9300 "$O/l1_$ds.req" --clients 1 --repeat 3
            fi
            if has fetch; then
                log "round $r fetch (serve) $ds"
                W "r${r}_vfts_fetch_serve_${ds}_c32" timeout 900 "$HTTPLOAD" 9300 "$O/fetch_${ds}_c32.req" --clients 32 --repeat 3
                W "r${r}_vfts_fetch_serve_${ds}_c1" timeout 900 "$HTTPLOAD" 9300 "$O/fetch_${ds}_c1.req" --clients 1 --repeat 3
            fi
            if has get; then
                log "round $r get (serve) $ds"
                W "r${r}_vfts_get_serve_${ds}_c32" timeout 900 "$HTTPLOAD" 9300 "out/ht/get_${ds}.vfts.req" --clients 32 --repeat 3
                W "r${r}_vfts_get_serve_${ds}_c1" timeout 900 "$HTTPLOAD" 9300 "$O/get_${ds}_c1.req" --clients 1 --repeat 3
                # the broker reads the store itself, while the user's tserve statement runs
                broker 9300 "$ds" --mode serve --docs direct --cache-dir "$CACHE" || continue
                log "round $r get (direct) $ds"
                W "r${r}_vfts_get_direct_${ds}_c32" timeout 900 "$HTTPLOAD" 9300 "out/ht/get_${ds}.vfts.req" --clients 32 --repeat 3
                W "r${r}_vfts_get_direct_${ds}_c1" timeout 900 "$HTTPLOAD" 9300 "$O/get_${ds}_c1.req" --clients 1 --repeat 3
            fi
        fi
        if [ "$r" = 1 ] && { has fetch || has get; }; then   # SQL: one round (the statement's cost does not change)
            broker 9300 "$ds" --mode sql --sessions 32 --max-batch 1 || continue
            if has fetch; then
                log "fetch (one statement each) $ds"
                W "r${r}_vfts_fetch_sql_${ds}_c32" timeout 900 "$HTTPLOAD" 9300 "$O/fetch_${ds}_c32.req" --clients 32 --repeat 3
                W "r${r}_vfts_fetch_sql_${ds}_c1" timeout 900 "$HTTPLOAD" 9300 "$O/fetch_${ds}_c1.req" --clients 1 --repeat 3
            fi
            if has get; then
                log "get (one statement each) $ds"
                W "r${r}_vfts_get_sql_${ds}_c32" timeout 900 "$HTTPLOAD" 9300 "out/ht/get_${ds}.vfts.req" --clients 32 --repeat 3
                W "r${r}_vfts_get_sql_${ds}_c1" timeout 900 "$HTTPLOAD" 9300 "$O/get_${ds}_c1.req" --clients 1 --repeat 3
                broker 9300 "$ds" --mode sql --sessions 8 --max-batch 256 || continue
                log "get (batches) $ds"
                W "r${r}_vfts_get_batch_${ds}_c32" timeout 900 "$HTTPLOAD" 9300 "out/ht/get_${ds}.vfts.req" --clients 32 --repeat 3
            fi
        fi
    done
done
stop_broker
if has input; then   # tserve docs='input': the documents read from the table when the statement starts
    for ds in $SETS; do
        t0=$(date +%s.%N)
        broker 9300 "$ds" --mode serve --docs input || continue
        id=$(head -1 "out/ht/ids_$ds.txt")
        until curl -s -m 1800 -XPOST "localhost:9300/$ds/_mget" -d "{\"ids\": [$id]}" | grep -q '"docs"'; do sleep 0.2; kill -0 "$BP" 2> /dev/null || break; done
        t1=$(date +%s.%N)
        rss=$(ps -o rss= -p "$(pgrep -x vertica | head -1)" 2> /dev/null | tr -d ' ')
        python3 -I -c 'import json,sys; print(json.dumps({"set": sys.argv[1], "test": "docs_input_start", "secs": round(float(sys.argv[3]) - float(sys.argv[2]), 1), "vertica_rss_mb": round(int(sys.argv[4] or 0) / 1024)}))' \
            "$ds" "$t0" "$t1" "${rss:-0}" | tee -a "$RES"
        log "input $ds"
        W "r1_vfts_get_input_${ds}_c32" timeout 900 "$HTTPLOAD" 9300 "out/ht/get_${ds}.vfts.req" --clients 32 --repeat 3
        W "r1_vfts_get_input_${ds}_c1" timeout 900 "$HTTPLOAD" 9300 "$O/get_${ds}_c1.req" --clients 1 --repeat 3
        W "r1_vfts_fetch_input_${ds}_c32" timeout 900 "$HTTPLOAD" 9300 "$O/fetch_${ds}_c32.req" --clients 32 --repeat 3
        W "r1_vfts_fetch_input_${ds}_c1" timeout 900 "$HTTPLOAD" 9300 "$O/fetch_${ds}_c1.req" --clients 1 --repeat 3
        stop_broker
    done
fi
if has write; then
    for ds in $WSETS; do
        clean() { vsql -X -q -c "DELETE FROM bench.$ds WHERE doc_id >= 1000000000; COMMIT;" > /dev/null; vsql -X -q -c "CALL vfts.refresh_index('$ds');" > /dev/null; }
        clean
        broker 9301 "$ds" --mode sql --sessions 1 --writers 1 || continue
        log "write $ds"
        W "vfts_write_${ds}_c32" timeout 1800 "$HTTPLOAD" 9301 "out/ht/write_${ds}.vfts.req" --clients 32 --warmup 0 --repeat 1
        clean
        broker 9301 "$ds" --mode sql --sessions 1 --writers 4 || continue
        log "write $ds, 4 writers"
        W "vfts_write4_${ds}_c32" timeout 1800 "$HTTPLOAD" 9301 "out/ht/write_${ds}.vfts.req" --clients 32 --warmup 0 --repeat 1
        clean
        broker 9301 "$ds" --mode sql --sessions 1 --writers 1 || continue
        head -2000 "out/ht/write_${ds}.vfts.req" > "$O/write_${ds}_c1.req"
        W "vfts_write_${ds}_c1" timeout 1800 "$HTTPLOAD" 9301 "$O/write_${ds}_c1.req" --clients 1 --warmup 0 --repeat 1
        clean
        stop_broker
    done
fi
if has fresh; then
    log "freshness"
    broker 9301 enron --mode sql --sessions 1 --writers 1
    WB=$BP; BP=""
    broker 9302 enron --mode sql --view live --sessions 1 --max-batch 1
    python3 -I bench/freshness.py vfts enron --n 20 --port 9301 --search-port 9302 | tee -a "$RES"
    stop_broker; kill "$WB" 2> /dev/null
    vsql -X -q -c "DELETE FROM bench.enron WHERE doc_id >= 2000000000; COMMIT;" > /dev/null
    vsql -X -q -c "CALL vfts.refresh_index('enron');" > /dev/null
fi
governor "$old"
sudo -n systemctl start apt-daily.timer apt-daily-upgrade.timer 2> /dev/null
log "done"
