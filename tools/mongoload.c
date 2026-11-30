/* mongoload: a closed-loop MongoDB load generator (C concurrent clients, one request at a time each,
 * each client with its own connection), the counterpart of vfts's tools/httpload.cpp: the same
 * runs, the same timing and the same JSON line, so that MongoDB is measured with a native client
 * exactly as Elasticsearch, OpenSearch and vfts were.
 *
 *   mongoload <requests> [--clients C] [--warmup W] [--repeat R] [--times FILE] [--trace FILE] [--seconds S]
 *
 * The connection string comes from the environment (MONGO_URI), so that no password is on the
 * command line. requests: one request per line, "<database>\t<command as JSON>", for example
 *   bench\t{"aggregate": "enron", "pipeline": [{"$search": {...}}, {"$limit": 10}], "cursor": {}}
 *   bench\t{"find": "enron", "filter": {"_id": 42}, "limit": 1, "singleBatch": true}
 * Every command runs on the primary; a reply without ok: 1, or with writeErrors, is an error.
 * Each run sends every request once, spread over the clients; per request the best time of the
 * measured runs is kept, and the best queries per second of the measured runs is printed.
 * --trace FILE: one line per request of every run (warm-up runs too), as httpload's, for timelines:
 * "<end, ms since the Unix epoch>\t<ms>\t<run>\t<client>\t<ok 1 / error 0>", in end order.
 * --seconds S: one run of S seconds instead of warm-up and repeated runs; the clients go round the
 * requests until the time is up; q/s = answered requests / S, client ms over every request.
 */
#include <mongoc/mongoc.h>

#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef struct {
    char *db;
    bson_t *cmd;
} req_t;

static req_t *reqs;
static size_t nreq;
static double *best;
static atomic_size_t next_req, run_errors;
static int measured;
static mongoc_client_pool_t *pool;
static int tracing, cur_run;
static double deadline;   /* > 0: duration mode, monotonic ms */

typedef struct { double end_ms, ms; int run, client, ok; } ev_t;
typedef struct { mongoc_client_t *c; int id; ev_t *ev; size_t nev, cap; } cl_t;

static const char *opt(int argc, char **argv, const char *name, const char *def)
{
    for (int i = 1; i + 1 < argc; ++i)
        if (strcmp(argv[i], name) == 0) return argv[i + 1];
    return def;
}

static double now_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1e3 + ts.tv_nsec / 1e6;
}

static double epoch_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return ts.tv_sec * 1e3 + ts.tv_nsec / 1e6;
}

static int run_one(mongoc_client_t *c, size_t i)
{
    bson_t reply;
    bson_error_t err;
    int ok = mongoc_client_command_simple(c, reqs[i].db, reqs[i].cmd, NULL, &reply, &err);
    if (ok) {
        bson_iter_t it;
        if (bson_iter_init_find(&it, &reply, "writeErrors")) ok = 0;
    } else {
        static atomic_int shown;
        if (atomic_fetch_add(&shown, 1) < 3) fprintf(stderr, "mongoload: request %zu: %s\n", i, err.message);
    }
    bson_destroy(&reply);
    return ok;
}

static void *client_main(void *arg)
{
    cl_t *me = (cl_t *)arg;
    for (;;) {
        size_t i;
        if (deadline > 0) {
            if (now_ms() >= deadline) break;
            i = atomic_fetch_add(&next_req, 1) % nreq;
        } else if ((i = atomic_fetch_add(&next_req, 1)) >= nreq) break;
        double q0 = now_ms();
        int ok = run_one(me->c, i);
        double ms = now_ms() - q0;
        if (tracing) {
            if (me->nev == me->cap) me->ev = realloc(me->ev, (me->cap = me->cap ? me->cap * 2 : 4096) * sizeof *me->ev);
            me->ev[me->nev++] = (ev_t){epoch_ms(), ms, cur_run, me->id, ok};
        }
        if (!ok) { atomic_fetch_add(&run_errors, 1); continue; }
        if (deadline > 0) continue;
        if (measured && ms < best[i]) best[i] = ms;   /* one writer per i in a run */
    }
    return NULL;
}

static int cmpd(const void *a, const void *b)
{
    double x = *(const double *)a, y = *(const double *)b;
    return x < y ? -1 : x > y;
}

static int cmpev(const void *a, const void *b)
{
    double x = ((const ev_t *)a)->end_ms, y = ((const ev_t *)b)->end_ms;
    return x < y ? -1 : x > y;
}

int main(int argc, char **argv)
{
    if (argc < 2) { fprintf(stderr, "usage: mongoload <requests> [--clients C] [--warmup W] [--repeat R] [--times FILE] [--trace FILE] [--seconds S]\n"); return 2; }
    const int clients = atoi(opt(argc, argv, "--clients", "32"));
    const double seconds = atof(opt(argc, argv, "--seconds", "0"));
    const int warmup = seconds > 0 ? 0 : atoi(opt(argc, argv, "--warmup", "1"));
    const int repeat = seconds > 0 ? 1 : atoi(opt(argc, argv, "--repeat", "3"));
    const char *times = opt(argc, argv, "--times", NULL);
    const char *trace = opt(argc, argv, "--trace", NULL);
    tracing = trace != NULL || seconds > 0;
    const char *uri_s = getenv("MONGO_URI");
    if (!uri_s) { fprintf(stderr, "mongoload: set MONGO_URI\n"); return 2; }

    FILE *f = fopen(argv[1], "r");
    if (!f) { perror(argv[1]); return 2; }
    size_t cap = 1024;
    reqs = malloc(cap * sizeof *reqs);
    char *line = NULL;
    size_t len = 0;
    ssize_t got;
    while ((got = getline(&line, &len, f)) > 0) {
        char *tab = strchr(line, '\t');
        if (!tab) continue;
        *tab = 0;
        bson_error_t err;
        bson_t *cmd = bson_new_from_json((const uint8_t *)(tab + 1), -1, &err);
        if (!cmd) { fprintf(stderr, "mongoload: line %zu: %s\n", nreq + 1, err.message); return 2; }
        if (nreq == cap) reqs = realloc(reqs, (cap *= 2) * sizeof *reqs);
        reqs[nreq].db = strdup(line);
        reqs[nreq].cmd = cmd;
        ++nreq;
    }
    fclose(f);
    free(line);

    mongoc_init();
    bson_error_t err;
    mongoc_uri_t *uri = mongoc_uri_new_with_error(uri_s, &err);
    if (!uri) { fprintf(stderr, "mongoload: %s\n", err.message); return 2; }
    mongoc_uri_set_option_as_int32(uri, MONGOC_URI_MAXPOOLSIZE, clients + 1);
    pool = mongoc_client_pool_new(uri);
    mongoc_client_pool_set_error_api(pool, MONGOC_ERROR_API_VERSION_2);

    best = malloc(nreq * sizeof *best);
    for (size_t i = 0; i < nreq; ++i) best[i] = 1e18;
    double best_qps = 0;
    size_t errors = 0;
    cl_t *cl = calloc(clients, sizeof *cl);
    pthread_t *th = malloc(clients * sizeof *th);
    for (int c = 0; c < clients; ++c) {
        cl[c].c = mongoc_client_pool_pop(pool);
        cl[c].id = c;
        run_one(cl[c].c, 0);   /* connection set up (and authenticated), not measured */
    }
    size_t sent = nreq;
    for (int run = 0; run < warmup + repeat; ++run) {
        measured = run >= warmup;
        cur_run = run;
        atomic_store(&next_req, 0);
        atomic_store(&run_errors, 0);
        double t0 = now_ms();
        if (seconds > 0) deadline = t0 + seconds * 1e3;
        for (int c = 0; c < clients; ++c) pthread_create(&th[c], NULL, client_main, &cl[c]);
        for (int c = 0; c < clients; ++c) pthread_join(th[c], NULL);
        double secs = (now_ms() - t0) / 1e3;
        if (seconds > 0) {
            size_t done = 0;
            sent = 0;
            for (int c = 0; c < clients; ++c) for (size_t k = 0; k < cl[c].nev; ++k) { ++sent; done += cl[c].ev[k].ok; }
            best_qps = (double)done / secs;
            errors += atomic_load(&run_errors);
        } else if (measured) {
            double qps = (double)nreq / secs;
            if (qps > best_qps) best_qps = qps;
            errors += atomic_load(&run_errors);
        }
    }
    for (int c = 0; c < clients; ++c) mongoc_client_pool_push(pool, cl[c].c);
    size_t nall = 0;
    for (int c = 0; c < clients; ++c) nall += cl[c].nev;
    ev_t *all = malloc((nall ? nall : 1) * sizeof *all);
    nall = 0;
    for (int c = 0; c < clients; ++c) { memcpy(all + nall, cl[c].ev, cl[c].nev * sizeof *all); nall += cl[c].nev; }
    qsort(all, nall, sizeof *all, cmpev);
    if (trace) {
        FILE *t = fopen(trace, "w");
        if (t) {
            for (size_t k = 0; k < nall; ++k) fprintf(t, "%.1f\t%.3f\t%d\t%d\t%d\n", all[k].end_ms, all[k].ms, all[k].run, all[k].client, all[k].ok);
            fclose(t);
        }
    }

    if (times) {
        FILE *t = fopen(times, "w");
        for (size_t i = 0; i < nreq; ++i) if (best[i] < 1e17) fprintf(t, "%zu\t%.3f\n", i, best[i]);
        fclose(t);
    }
    double *v = malloc((nall > nreq ? nall : nreq) * sizeof *v + 1);
    size_t nv = 0;
    double sum = 0;
    if (seconds > 0) {
        for (size_t k = 0; k < nall; ++k) if (all[k].ok) { v[nv++] = all[k].ms; sum += all[k].ms; }
    } else {
        for (size_t i = 0; i < nreq; ++i) if (best[i] < 1e17) { v[nv++] = best[i]; sum += best[i]; }
    }
    qsort(v, nv, sizeof *v, cmpd);
#define PCT(p) (nv ? v[(size_t)((p) * nv) < nv ? (size_t)((p) * nv) : nv - 1] : 0.0)
    printf("{\"client\": \"mongoload\", \"requests\": %zu, \"clients\": %d, \"errors\": %zu, "
           "\"client_ms\": {\"mean\": %.3f, \"p50\": %.3f, \"p90\": %.3f, \"p99\": %.3f, \"max\": %.3f}, \"qps_best\": %.1f}\n",
           sent, clients, errors / (size_t)(repeat > 0 ? repeat : 1), nv ? sum / nv : 0.0,
           PCT(0.5), PCT(0.9), PCT(0.99), nv ? v[nv - 1] : 0.0, best_qps);
    mongoc_client_pool_destroy(pool);
    mongoc_uri_destroy(uri);
    mongoc_cleanup();
    return 0;
}
