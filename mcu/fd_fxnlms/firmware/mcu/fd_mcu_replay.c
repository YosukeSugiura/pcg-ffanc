/* Replay of the recorded open-loop inputs through plain FD-FxNLMS (fd_fxnlms_update), one JSON line per frame.
 * Same main on the MCU (platform_rt1170.c, APCG_MCU, DWT cycles) and on the host (platform_host.c, nanoseconds).
 * Timed interval per frame: fd_fxnlms_update only (history append, residual e = dhat + X w, FFTs, PowerTracker,
 * gradient and coefficient update). Copying, hashing and printing are outside.
 * Output: header, per frame {"kind":"frame",...}, per case {"kind":"case_end",...}, {"kind":"complete",...}.
 * hash: FNV-1a 64 over the 4096 bytes of the 512 applied float64 coefficients (bit-exact check against the host).
 * Host only: APCG_DUMP_W=<dir> writes <dir>/<case>_w.bin (512 float64 per frame, applied after each update). */
#include "fd_fxnlms.h"
#include "apcg_fft.h"
#include "apcg_place.h"
#include "platform.h"
#include "abs_vectors.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef APCG_MCU
#define SDRAM __attribute__((section(".apcg_sdram"),aligned(32)))
#else
#define SDRAM
#endif
#ifndef APCG_GIT_COMMIT
#define APCG_GIT_COMMIT "unknown"
#endif
#ifndef APCG_BUILD_FLAGS
#define APCG_BUILD_FLAGS "unknown"
#endif
#ifndef APCG_BUILD_TYPE
#define APCG_BUILD_TYPE "host"
#endif
enum { MAX_HOPS = 312 };

/* APCG_PLACE_ONCHIP (prepare_sdk.py --place onchip): the FD state (about 50 KB) in DTCM; storage only */
#if APCG_PLACE_ONCHIP
#define FD_STATE_MEMORY APCG_DTCM_DATA
#else
#define FD_STATE_MEMORY SDRAM
#endif
static FD_STATE_MEMORY fd_fxnlms_state state;
static SDRAM double input[MAX_HOPS * 256];

static uint64_t fnv1a(const void *p, size_t n) {
    const unsigned char *b = p; uint64_t h = 1469598103934665603ull; size_t i;
    for (i = 0; i < n; i++) { h ^= b[i]; h *= 1099511628211ull; }
    return h;
}
/* MCU: 32-bit DWT difference (valid below 2^32 cycles, 4.3 s at 996 MHz); host: nanoseconds. */
static uint64_t elapsed(uint64_t a, uint64_t b) {
#ifdef APCG_MCU
    return (uint32_t)((uint32_t)b - (uint32_t)a);
#else
    return b - a;
#endif
}

int main(void) {
    size_t c, h, i; uint64_t a, b, overhead, init_ticks; unsigned ccr = 0;
#ifndef APCG_MCU
    const char *dump_dir = NULL; FILE *dump = NULL;
#endif
    apcg_board_init();
    a = apcg_clock(); apcg_fft_init(); b = apcg_clock(); init_ticks = elapsed(a, b);
    a = apcg_clock(); b = apcg_clock(); overhead = elapsed(a, b);
#ifdef APCG_MCU
    ccr = apcg_cache_bits();
#else
    dump_dir = getenv("APCG_DUMP_W");
#endif
    printf("{\"kind\":\"header\",\"firmware\":\"fd_mcu_replay\",\"algorithm\":\"FD-FxNLMS\",\"mu\":0.3,\"N\":%d,\"H\":%d,"
           "\"M\":%d,\"board\":\"%s\",\"clock\":\"%s\",\"core_clock_hz\":%lu,"
           "\"compiler\":\"%s\",\"flags\":\"%s\",\"build_type\":\"%s\",\"git_commit\":\"%s\",\"timer_overhead\":%llu,"
           "\"fft_init_ticks\":%llu,\"state_bytes\":%lu,\"table_bytes\":%lu,\"cache_ccr_ic_dc\":%u,\"cases\":%lu}\n",
           APCG_FD_N, APCG_FD_H, APCG_FD_M,
           apcg_board_name(), apcg_clock_unit(), (unsigned long)apcg_core_clock_hz(), __VERSION__, APCG_BUILD_FLAGS,
           APCG_BUILD_TYPE, APCG_GIT_COMMIT, (unsigned long long)overhead, (unsigned long long)init_ticks,
           (unsigned long)sizeof(state), (unsigned long)apcg_fft_table_bytes(), ccr, (unsigned long)apcg_abs_input_count);
    for (c = 0; c < apcg_abs_input_count; c++) {
        const apcg_abs_input *v = &apcg_abs_inputs[c]; uint64_t worst = 0, total = 0;
        if (v->hops > MAX_HOPS) { printf("{\"kind\":\"error\",\"case\":\"%s\",\"reason\":\"hops\"}\n", v->name); return 2; }
        memcpy(input, v->data, v->hops * 256 * sizeof(double));
        fd_fxnlms_init(&state);
#ifndef APCG_MCU
        if (dump_dir) {
            char path[512];
            snprintf(path, sizeof(path), "%s/%s_w.bin", dump_dir, v->name);
            dump = fopen(path, "wb");
            if (!dump) { printf("{\"kind\":\"error\",\"case\":\"%s\",\"reason\":\"dump\"}\n", v->name); return 2; }
        }
#endif
        for (h = 0; h < v->hops; h++) {
            const double *w; double norm = 0; uint64_t t; int rc;
            a = apcg_clock(); rc = fd_fxnlms_update(&state, input + h * 256, input + h * 256 + 128); b = apcg_clock();
            t = elapsed(a, b);
            if (rc) { printf("{\"kind\":\"error\",\"case\":\"%s\",\"frame\":%lu,\"rc\":%d}\n", v->name, (unsigned long)(h + 1), rc); return 2; }
            w = fd_fxnlms_weights(&state);
            for (i = 0; i < 512; i++) {
                if (!isfinite(w[i])) { printf("{\"kind\":\"error\",\"case\":\"%s\",\"frame\":%lu,\"reason\":\"nonfinite\"}\n", v->name, (unsigned long)(h + 1)); return 2; }
                norm += w[i] * w[i];
            }
#ifndef APCG_MCU
            if (dump) fwrite(w, sizeof(double), 512, dump);
#endif
            if (t > worst) worst = t;
            total += t;
            printf("{\"kind\":\"frame\",\"case\":\"%s\",\"frame\":%lu,\"cycles\":%llu,\"branch\":\"normal\",\"detected\":0,"
                   "\"norm\":%.17g,\"hash\":\"%016llx\"}\n",
                   v->name, (unsigned long)(h + 1), (unsigned long long)t, sqrt(norm),
                   (unsigned long long)fnv1a(w, 512 * sizeof(double)));
        }
#ifndef APCG_MCU
        if (dump) { fclose(dump); dump = NULL; }
#endif
        printf("{\"kind\":\"case_end\",\"case\":\"%s\",\"frames\":%lu,\"max_cycles\":%llu,\"total_cycles\":%llu}\n",
               v->name, (unsigned long)v->hops, (unsigned long long)worst, (unsigned long long)total);
    }
    printf("{\"kind\":\"complete\",\"cases\":%lu}\n", (unsigned long)apcg_abs_input_count);
#ifdef APCG_MCU
    for (;;) {}
#endif
    return 0;
}
