/* Host open-loop replay and per-hop timing of the proposed method (apcg_abs_update).
 * usage: apcg_abs_replay INPUT.bin WEIGHTS_OUT.bin REPEATS > rows.jsonl
 * INPUT.bin: little-endian uint32 hop count, then per hop 128 xf and 128 dhat float64 values.
 * WEIGHTS_OUT.bin: per hop the 512 applied coefficients of the first repeat (float64).
 * Each repeat re-initializes the state and replays all hops; apcg_clock() brackets each apcg_abs_update call only. */
#include "apcg_abs.h"
#include "apcg_fft.h"
#include "platform.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { MAX_HOPS = 4096 };
static apcg_abs state;
static double input[MAX_HOPS][256];
static double first[MAX_HOPS][512];
typedef struct { uint64_t ns; int branch, screened, detected, its[8]; long long tau, nB; size_t nords, orders[4], nits; double score; } hop_info;
static hop_info info[MAX_HOPS];

int main(int argc, char **argv) {
    FILE *f; uint32_t hops; long repeats, r; size_t h, i;
    if (argc != 4) { fprintf(stderr, "usage: %s INPUT.bin WEIGHTS_OUT.bin REPEATS\n", argv[0]); return 2; }
    repeats = strtol(argv[3], 0, 10); if (repeats < 1) return 2;
    f = fopen(argv[1], "rb"); if (!f) return 2;
    if (fread(&hops, sizeof(hops), 1, f) != 1 || hops > MAX_HOPS) return 2;
    if (fread(input, sizeof(double)*256, hops, f) != hops) return 2;
    fclose(f);
    apcg_board_init(); apcg_fft_init();
    { uint64_t a = apcg_clock(), b = apcg_clock();
      printf("{\"kind\":\"header\",\"clock\":\"%s\",\"timer_overhead_ns\":%llu,\"state_bytes\":%zu,\"hops\":%u,\"repeats\":%ld}\n",
             apcg_clock_unit(), (unsigned long long)(b - a), sizeof(state), hops, repeats); }
    for (r = 0; r < repeats; r++) {
        apcg_abs_init(&state);
        for (h = 0; h < hops; h++) {
            uint64_t a, b; int rc; const double *w; hop_info *o = &info[h];
            a = apcg_clock(); rc = apcg_abs_update(&state, input[h], input[h] + 128); b = apcg_clock();
            if (rc) { printf("{\"kind\":\"error\",\"repeat\":%ld,\"hop\":%zu,\"rc\":%d}\n", r, h + 1, rc); return 1; }
            w = apcg_abs_weights(&state);
            if (r == 0) memcpy(first[h], w, sizeof(first[h]));
            else if (memcmp(first[h], w, sizeof(first[h]))) { printf("{\"kind\":\"error\",\"nondeterministic_hop\":%zu}\n", h + 1); return 1; }
            o->ns = b - a; o->branch = state.branch; o->screened = state.screened; o->detected = state.detected;
            o->tau = state.detected ? (long long)apcg_abs_event_tau(&state, state.event_count - 1) : -1LL;
            o->nB = state.branch == 1 ? (long long)(state.controller.stats.samples - state.event.tau) : -1LL;
            o->nords = state.branch == 1 ? state.event.nords : 0;
            for (i = 0; i < o->nords; i++) o->orders[i] = state.event.orders[i];
            o->nits = state.branch == 1 ? (size_t)state.event.nits : 1;
            for (i = 0; i < o->nits; i++) o->its[i] = state.branch == 1 ? state.event.its[i] : state.iterations;
            o->score = state.score;
        }
        for (h = 0; h < hops; h++) {
            const hop_info *o = &info[h];
            printf("{\"kind\":\"hop\",\"repeat\":%ld,\"hop\":%zu,\"ns\":%llu,\"branch\":%d,\"screened\":%d,\"detected\":%d,"
                   "\"tau\":%lld,\"nB\":%lld,\"orders\":[", r, h + 1, (unsigned long long)o->ns, o->branch, o->screened,
                   o->detected, o->tau, o->nB);
            for (i = 0; i < o->nords; i++) printf("%s%zu", i ? "," : "", o->orders[i]);
            printf("],\"its\":[");
            for (i = 0; i < o->nits; i++) printf("%s%d", i ? "," : "", o->its[i]);
            printf("],\"score\":%.17g}\n", o->score);
        }
    }
    f = fopen(argv[2], "wb"); if (!f) return 2;
    if (fwrite(first, sizeof(double)*512, hops, f) != hops) return 2;
    fclose(f);
    printf("{\"kind\":\"complete\"}\n");
    return 0;
}
