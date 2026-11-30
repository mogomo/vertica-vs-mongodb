#!/bin/bash
# Search when the index does not fit in memory: vfts (tserve through vfts_broker) and MongoDB Search
# ($search, mongot) with the same file-cache budget.
#
# Both systems read their index from memory-mapped files, so what they need in RAM is their own
# process memory plus the page cache that holds the index. Each system runs in a cgroup (cgroup v2)
# without swap. While a limited run goes, a loop sets the cgroup's memory.max every 0.2 s to what
# the system uses besides file pages (its process memory and kernel memory) plus the budget, so the
# kernel can only drop file pages, and the system keeps its index in at most the budget. memory.max
# reclaims at the limit as a machine with less memory does (memory.high would also make the tasks
# sleep as a penalty, which no machine does). Levels:
# unlimited, then 100%, 50%, 25% and 10% of the vfts node cache of the collection (the larger of the
# two indexes, so MongoDB gets the same bytes: a slightly larger share of its own index).
# Each level: the search sets of the main benchmark, one warm-up run and 3 measured runs, 32 clients
# (best q/s) and one client (best time per query); with a limit, 32 clients send every distinct
# query of the set once (MS MARCO: 6,980 questions) or the first 4,000 requests (Enron: its 40
# queries 100 times), so that a slow run still ends within its timeout.
# Recorded per run: the file cache the system held (mean and minimum), its other memory (maximum),
# the page faults that read from disk, the bytes read from disk (cgroup io.stat), the time a task
# waited for memory (memory.pressure, "full"), and the disk's I/O timeouts in the kernel log during
# the run (a lost completion stalls a read for the whole timeout: a run with one is not a
# measurement of the system).
#
# Every level starts cold: the cgroup's file cache is emptied (memory.reclaim) before its warm-up run,
# as on a node that starts with less memory than its index (otherwise the pages the previous level
# kept would decide the result: the queries touch only a part of the index).
#
# A page is charged to the cgroup that first read it, so each system starts in its cgroup before it
# maps an index file: Vertica is moved into it right after start_db (vfts maps its node cache at the
# first search); mongod and mongot are started inside it. The page cache is dropped before each
# collection. One system runs at a time; the other is stopped.
#
#   bench/memlimit/run_memlimit.sh vfts|mongo   (MEM_SETS="enron msmarco", MEM_LEVELS="none 1.0 0.5 0.25 0.1",
#                                                MEM_VARIANT: a label for the build, e.g. "0.6.0",
#                                                MEM_RES: the results file, default results/memlimit.jsonl)
#
# Run on the database host from this repository, with sudo (cgroups, drop_caches) and, for vfts,
# the VSQL_* connection in the environment and Vertica just started (no search since start).
set -u
cd "$(dirname "$0")/../.."
SYS=${1:?vfts or mongo}
SETS=${MEM_SETS:-enron msmarco}
LEVELS=${MEM_LEVELS:-none 1.0 0.5 0.25 0.1}
VARIANT=${MEM_VARIANT:-}
VFTS=${VFTS:-$HOME/vfts}
MB=${MONGO_BENCH:-$HOME/mongo_bench}
RES=${MEM_RES:-results/memlimit.jsonl}   # MEM_RES: another file (reruns)
O=out/mem; mkdir -p "$O" results
CG=/sys/fs/cgroup/memlimit_$SYS
# the vfts node cache of each collection, MB (results/summary.md, "vfts node cache, per node")
cache_mb() { case $1 in enron) echo 599 ;; pubmed) echo 630 ;; msmarco) echo 2787 ;; wiki_he) echo 1233 ;; wiki_ar) echo 933 ;; esac; }
modeof() { case $1 in wiki_he|wiki_ar) echo exact ;; *) echo stem ;; esac; }
langof() { case $1 in wiki_he) echo he ;; wiki_ar) echo ar ;; *) echo en ;; esac; }
params() {   # as bench/vertica/run_vfts.sh
    echo "--param mode='$(modeof "$1")' --param max_expansions=100000"
    [ "$1" = msmarco ] && echo "--param syntax='plain'"
    case $1 in wiki_*) echo "--param lang='$(langof "$1")'" ;; esac
}
log() { echo "$(date +%H:%M:%S) $*" >&2; }
root() { sudo -n sh -c "$1"; }
drop_caches() { root 'sync; echo 3 > /proc/sys/vm/drop_caches'; }
cold() { root "echo \$(cat $CG/memory.current) > $CG/memory.reclaim" 2> /dev/null; true; }   # no swap: file pages only
stat_of() { awk -v k="$1" '$1 == k { print $2 }' "$CG/memory.stat"; }
read_bytes() { awk '{ for (i = 2; i <= NF; i++) if ($i ~ /^rbytes=/) { sub("rbytes=", "", $i); s += $i } } END { print s + 0 }' "$CG/io.stat"; }
nvme_timeouts() { sudo -n dmesg 2> /dev/null | grep -c 'nvme.*timeout'; }   # a lost completion stalls a read for the I/O timeout
stall_us() { awk '$1 == "full" { sub("total=", "", $5); print $5 }' "$CG/memory.pressure"; }
governor() { for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo "$1" | sudo -n tee "$g" > /dev/null 2>&1 || break; done; }

root "mkdir -p $CG && echo 0 > $CG/memory.swap.max && echo max > $CG/memory.high && echo max > $CG/memory.max"

if [ "$SYS" = vfts ]; then
    pgrep -x vertica > /dev/null || { log "Vertica is not running"; exit 1; }
    for p in $(pgrep -x vertica) $(pgrep -f '^/opt/vertica/bin/vertica-udx-zygote'); do root "echo $p > $CG/cgroup.procs"; done
    BROKER=$VFTS/build/tools/vfts_broker
    BP=""
    start_set() {
        [ -n "$BP" ] && { kill "$BP" 2> /dev/null; wait "$BP" 2> /dev/null; }
        # shellcheck disable=SC2046
        "$BROKER" --port 9300 --schema bench --mode serve $(params "$1") > "$O/broker.log" 2>&1 &
        BP=$!; sleep 1
        kill -0 "$BP" 2> /dev/null || { log "broker did not start: $(cat "$O/broker.log")"; exit 1; }
    }
    stop_all() { [ -n "$BP" ] && { kill "$BP" 2> /dev/null; wait "$BP" 2> /dev/null; }; }
    CLIENT=("$VFTS/build/tools/httpload" 9300)
    req32() { echo "out/vt/v1_$1.req"; }
    req1() { echo "out/vt/l1_$1.req"; }
else
    pgrep -x mongod > /dev/null && { log "stop mongod and mongot first: they must start in the cgroup"; exit 1; }
    drop_caches
    (   # this subshell and everything it starts run in the cgroup
        root "echo $BASHPID > $CG/cgroup.procs" || exit 1
        "$MB/mongodb/bin/mongod" --config "$MB/mongod.conf" --fork --pidfilepath "$MB/mongod.pid" > /dev/null
        "$MB/start_mongot.sh"
    ) || { log "could not start MongoDB in the cgroup"; exit 1; }
    export MONGO_URI="mongodb://admin:$(cat "$MB/secrets/admin.pw")@127.0.0.1:27017/?directConnection=true&authSource=admin"
    log "waiting for mongot"
    for _ in $(seq 1 300); do
        build/mongoload "out/tp/search_enron_c1.req" --clients 1 --warmup 0 --repeat 1 2> /dev/null | grep -q '"errors": 0' && break
        sleep 2
    done
    start_set() { :; }
    stop_all() {
        kill "$(cat "$MB/mongot.pid")" 2> /dev/null
        "$MB/mongodb/bin/mongod" --config "$MB/mongod.conf" --shutdown > /dev/null 2>&1
    }
    CLIENT=(build/mongoload)
    req32() { echo "out/tp/search_$1_c32.req"; }
    req1() { echo "out/tp/search_$1_c1.req"; }
fi

run() {   # set level budget_mb clients requests: one test, its JSON line appended to the results
    local ds=$1 level=$2 budget=$3 c=$4 req=$5
    local tag="mem_${SYS}${VARIANT:+_$VARIANT}_${ds}_${level}_c${c}" samples="$O/samples.txt" ctl=""
    : > "$samples"
    if [ "$budget" != max ]; then   # memory.max = what is not file cache + the budget, every 0.2 s
        sudo -n sh -c "while :; do c=\$(cat $CG/memory.current); f=\$(awk '\$1 == \"file\" { print \$2 }' $CG/memory.stat); echo \$((c - f + $budget * 1048576)) > $CG/memory.max; sleep 0.2; done" &
        ctl=$!
        sleep 2   # the kernel reclaims down to the budget
    fi
    ( while :; do echo "$(cat "$CG/memory.current") $(stat_of file)" >> "$samples"; sleep 0.25; done ) &
    local sp=$! f0 r0 s0 t0 out
    f0=$(stat_of pgmajfault); r0=$(read_bytes); s0=$(stall_us); n0=$(nvme_timeouts); t0=$(date +%s.%N)
    out=$(timeout 2400 "${CLIENT[@]}" "$req" --clients "$c" --repeat 3 2> "$O/$tag.err") || log "$tag: exit $?: $(head -c 300 "$O/$tag.err")"
    kill "$sp"; wait "$sp" 2> /dev/null
    [ -n "$ctl" ] && { sudo -n kill "$ctl" 2> /dev/null; kill "$ctl" 2> /dev/null; wait "$ctl" 2> /dev/null; }
    [ -n "$out" ] || return
    python3 -I -c '
import json, sys
d = json.loads(sys.argv[1])
a = [tuple(int(x) for x in l.split()) for l in open(sys.argv[2]) if len(l.split()) == 2]
v = sys.argv
d.update(tag=v[3], system=v[4], variant=v[5] or None, set=v[6], level=v[7], clients=int(v[8]),
         budget_mb=None if v[9] == "max" else int(v[9]),
         file_mb_mean=round(sum(f for _, f in a) / len(a) / 2**20) if a else None,
         file_mb_min=round(min(f for _, f in a) / 2**20) if a else None,
         other_mb_max=round(max(c - f for c, f in a) / 2**20) if a else None,
         major_faults=int(v[10]) - int(v[11]), read_mb=round((int(v[12]) - int(v[13])) / 2**20),
         memory_stall_s=round((int(v[14]) - int(v[15])) / 1e6, 1), secs=round(float(v[16]), 1),
         read_ahead_kb=int(open("/sys/block/" + v[17] + "/queue/read_ahead_kb").read()) if v[17] else None,
         nvme_timeouts=int(v[18]) - int(v[19]))
print(json.dumps(d))' "$out" "$samples" "$tag" "$SYS" "$VARIANT" "$ds" "$level" "$c" "$budget" \
        "$(stat_of pgmajfault)" "$f0" "$(read_bytes)" "$r0" "$(stall_us)" "$s0" \
        "$(awk -v a="$(date +%s.%N)" -v b="$t0" 'BEGIN { print a - b }')" \
        "$(lsblk -no PKNAME "$(df --output=source "$HOME" | tail -1)" 2> /dev/null | head -1)" \
        "$(nvme_timeouts)" "$n0" | tee -a "$RES"
}

old=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2> /dev/null || echo powersave)
governor performance
sudo -n systemctl stop apt-daily.timer apt-daily-upgrade.timer 2> /dev/null
for ds in $SETS; do
    root "echo max > $CG/memory.max"
    drop_caches
    start_set "$ds"
    for level in $LEVELS; do
        if [ "$level" = none ]; then budget=max
        else budget=$(python3 -I -c 'import sys; print(round(float(sys.argv[1]) * int(sys.argv[2])))' "$level" "$(cache_mb "$ds")"); fi
        log "$SYS ${VARIANT} $ds level $level (file cache budget $budget MB)"
        r32=$(req32 "$ds")
        if [ "$level" != none ]; then
            # limited: every distinct query once when the one-client set has enough of them (MS MARCO:
            # its 6,980 questions), else the first MEM_REQ32 requests of the 32-client set (Enron: its
            # 40 queries 100 times); so a slow run still ends within its timeout and uses every query
            if [ "$(wc -l < "$(req1 "$ds")")" -ge "${MEM_REQ32:-4000}" ]; then r32=$(req1 "$ds")
            else head -"${MEM_REQ32:-4000}" "$r32" > "$O/${SYS}_${ds}_c32_head.req"; r32=$O/${SYS}_${ds}_c32_head.req; fi
        fi
        cold
        run "$ds" "$level" "$budget" 32 "$r32"
        run "$ds" "$level" "$budget" 1 "$(req1 "$ds")"
    done
done
root "echo max > $CG/memory.max"
stop_all
governor "$old"
sudo -n systemctl start apt-daily.timer apt-daily-upgrade.timer 2> /dev/null
log "MEMLIMIT_DONE $SYS"
