/* mongoload: a closed-loop MongoDB load generator (C concurrent clients, one request at a time each,
 * each client with its own connection), the counterpart of vfts's tools/httpload.cpp: the same
 * runs, the same timing and the same JSON line, so that MongoDB is measured with a native client
 * exactly as Elasticsearch, OpenSearch and vfts were.
 *
 *   mongoload <requests> [--clients C] [--warmup W] [--repeat R] [--times FILE]
 *
 * The connection string comes from the environment (MONGO_URI), so that no password is on the
 * command line. requests: one request per line, "<database>\t<command as JSON>", for example
 *   bench\t{"aggregate": "enron", "pipeline": [{"$search": {...}}, {"$limit": 10}], "cursor": {}}
 *   bench\t{"find": "enron", "filter": {"_id": 42}, "limit": 1, "singleBatch": true}
 * Every command runs on the primary; a reply without ok: 1, or with writeErrors, is an error.
 * Each run sends every request once, spread over the clients; per request the best time of the
 * measured runs is kept, and the best queries per second of the measured runs is printed.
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
    mongoc_client_t *c = (mongoc_client_t *)arg;
    for (size_t i; (i = atomic_fetch_add(&next_req, 1)) < nreq;) {
        double q0 = now_ms();
        int ok = run_one(c, i);
        double ms = now_ms() - q0;
        if (!ok) { atomic_fetch_add(&run_errors, 1); continue; }
        if (measured && ms < best[i]) best[i] = ms;   /* one writer per i in a run */
    }
    return NULL;
}

static int cmpd(const void *a, const void *b)
{
    double x = *(const double *)a, y = *(const double *)b;
    return x < y ? -1 : x > y;
}

int main(int argc, char **argv)
{
    if (argc < 2) { fprintf(stderr, "usage: mongoload <requests> [--clients C] [--warmup W] [--repeat R] [--times FILE]\n"); return 2; }
    const int clients = atoi(opt(argc, argv, "--clients", "32"));
    const int warmup = atoi(opt(argc, argv, "--warmup", "1"));
    const int repeat = atoi(opt(argc, argv, "--repeat", "3"));
    const char *times = opt(argc, argv, "--times", NULL);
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
    mongoc_client_t **cl = malloc(clients * sizeof *cl);
    pthread_t *th = malloc(clients * sizeof *th);
    for (int c = 0; c < clients; ++c) {
        cl[c] = mongoc_client_pool_pop(pool);
        run_one(cl[c], 0);   /* connection set up (and authenticated), not measured */
    }
    for (int run = 0; run < warmup + repeat; ++run) {
        measured = run >= warmup;
        atomic_store(&next_req, 0);
        atomic_store(&run_errors, 0);
        double t0 = now_ms();
        for (int c = 0; c < clients; ++c) pthread_create(&th[c], NULL, client_main, cl[c]);
        for (int c = 0; c < clients; ++c) pthread_join(th[c], NULL);
        double secs = (now_ms() - t0) / 1e3;
        if (measured) {
            double qps = (double)nreq / secs;
            if (qps > best_qps) best_qps = qps;
            errors += atomic_load(&run_errors);
        }
    }
    for (int c = 0; c < clients; ++c) mongoc_client_pool_push(pool, cl[c]);

    if (times) {
        FILE *t = fopen(times, "w");
        for (size_t i = 0; i < nreq; ++i) if (best[i] < 1e17) fprintf(t, "%zu\t%.3f\n", i, best[i]);
        fclose(t);
    }
    double *v = malloc(nreq * sizeof *v);
    size_t nv = 0;
    double sum = 0;
    for (size_t i = 0; i < nreq; ++i) if (best[i] < 1e17) { v[nv++] = best[i]; sum += best[i]; }
    qsort(v, nv, sizeof *v, cmpd);
#define PCT(p) (nv ? v[(size_t)((p) * nv) < nv ? (size_t)((p) * nv) : nv - 1] : 0.0)
    printf("{\"client\": \"mongoload\", \"requests\": %zu, \"clients\": %d, \"errors\": %zu, "
           "\"client_ms\": {\"mean\": %.3f, \"p50\": %.3f, \"p90\": %.3f, \"p99\": %.3f, \"max\": %.3f}, \"qps_best\": %.1f}\n",
           nreq, clients, errors / (size_t)(repeat > 0 ? repeat : 1), nv ? sum / nv : 0.0,
           PCT(0.5), PCT(0.9), PCT(0.99), nv ? v[nv - 1] : 0.0, best_qps);
    mongoc_client_pool_destroy(pool);
    mongoc_uri_destroy(uri);
    mongoc_cleanup();
    return 0;
}
