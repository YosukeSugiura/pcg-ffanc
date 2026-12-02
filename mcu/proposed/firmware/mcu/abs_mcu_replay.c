/* Replay of the recorded open-loop inputs through the proposed method (apcg_abs_update), one JSON line per frame.
 * Same main on the MCU (platform_rt1170.c, APCG_MCU, DWT cycles) and on the host (platform_host.c, nanoseconds).
 * State, FFT tables and the replay buffer are in .apcg_sdram on the MCU (NOLOAD, after SEMC init).
 * Only apcg_abs_update is inside the timed interval; copying, hashing and printing are outside.
 * Output: header, per frame {"kind":"frame",...}, per case {"kind":"case_end",...}, {"kind":"complete",...}.
 * hash: FNV-1a 64 over the 4096 bytes of the 512 applied float64 coefficients (bit-exact check against the host). */
#include "apcg_abs.h"
#include "apcg_fft.h"
#include "apcg_rfft.h"
#include "apcg_opt.h"
#include "apcg_evshare_event.h"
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
static SDRAM apcg_abs state;
static SDRAM double input[MAX_HOPS * 256];
#ifndef APCG_MCU
/* Host only: APCG_DUMP_W=<path> writes the 512 applied coefficients (float64) after every frame. */
static FILE *w_dump;
#endif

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

#ifdef APCG_MEM_WATERMARK
/* Stack and heap high-water marks (APCG_MEM_WATERMARK: prepare_sdk.py --opt >= 1 or --profile; not in the default build).
 * At the start of main the unused stack below SP (down to __StackLimit, with a 256-byte margin) and the heap from the
 * program break to __HeapLimit are filled with 0xA5A5A5A5. The complete line gives the lowest changed stack word
 * (stack_used = __StackTop - lowest) and the program break after the run (the SDK _sbrk never lowers it,
 * heap_used = break - __HeapBase). Outside the timed interval. */
#define WM_PATTERN 0xA5A5A5A5u
#define WM_STACK_MARGIN 256u
extern char __StackTop[], __StackLimit[], __HeapBase[], __HeapLimit[];
extern void *_sbrk(ptrdiff_t incr);   /* SDK fsl_sbrk.c: returns the current break */
static uintptr_t wm_stack_fill_top;
static void wm_fill(uintptr_t lo, uintptr_t hi) {
    uintptr_t p;
    for (p = (lo + 3u) & ~(uintptr_t)3u; p + 4u <= hi; p += 4u) *(volatile uint32_t *)p = WM_PATTERN;
}
static void wm_start(void) __attribute__((noinline));
static void wm_start(void) {
    uintptr_t sp;
    __asm volatile("mov %0, sp" : "=r"(sp));
    wm_stack_fill_top = sp - WM_STACK_MARGIN;
    wm_fill((uintptr_t)__StackLimit, wm_stack_fill_top);
    wm_fill((uintptr_t)_sbrk(0), (uintptr_t)__HeapLimit);
}
/* prints ,"stack_used":N,"stack_size":S,"heap_used":H,"heap_size":Z} and the line end */
static void wm_print_fields(void) {
    uintptr_t p = (uintptr_t)__StackLimit, lowest = wm_stack_fill_top;
    while (p < wm_stack_fill_top) {
        if (*(volatile uint32_t *)p != WM_PATTERN) { lowest = p; break; }
        p += 4u;
    }
    printf(",\"stack_used\":%lu,\"stack_size\":%lu,\"heap_used\":%lu,\"heap_size\":%lu}\n",
           (unsigned long)((uintptr_t)__StackTop - lowest), (unsigned long)((uintptr_t)__StackTop - (uintptr_t)__StackLimit),
           (unsigned long)((uintptr_t)_sbrk(0) - (uintptr_t)__HeapBase), (unsigned long)((uintptr_t)__HeapLimit - (uintptr_t)__HeapBase));
}
#endif

/* Header fields ,"opt":2,"opt_items":"..." only at level 2 and above; levels 0 and 1 use the original format string,
 * so their code (and firmware) is unchanged. */
#if APCG_OPT >= 2
#define APCG_OPT_FMT ",\"opt\":%d,\"opt_items\":\"%s\""
#define APCG_OPT_ARGS , APCG_OPT, opt_items_text()
/* Appends ",name" (or "name" first) when it fits completely in the buffer; otherwise the list stops (no partial names). */
static void items_append(char *buf, size_t cap, size_t *n, const char *name) {
    size_t len = strlen(name) + (*n ? 1 : 0);
    if (len + 1 > cap - *n) return;
    snprintf(buf + *n, cap - *n, "%s%s", *n ? "," : "", name);
    *n += len;
}
static const char *opt_items_text(void) {
    static char buf[160]; size_t n = 0;
    buf[0] = 0;
#define APCG_ITEM(x) if (APCG_OPT_##x) items_append(buf, sizeof(buf), &n, #x);
    APCG_ITEM(CHI2) APCG_ITEM(LOOPS) APCG_ITEM(WINREUSE) APCG_ITEM(EVSHARE) APCG_ITEM(RFFT) APCG_ITEM(FEATCONV)
    APCG_ITEM(MEMSHARE) APCG_ITEM(EVSHARE_EVENT)
#undef APCG_ITEM
#if defined(APCG_PLACE_ONCHIP) && APCG_PLACE_ONCHIP
    items_append(buf, sizeof(buf), &n, "PLACE_ONCHIP");
#endif
    return buf;
}
#else
#define APCG_OPT_FMT ""
#define APCG_OPT_ARGS
#endif

#ifdef APCG_PROFILE
#include "apcg_screen.h"
#include "apcg_prof.h"
#ifndef APCG_SDRAM_CACHE
#define APCG_SDRAM_CACHE "wt"
#endif
enum { BENCH_REPS = 20 };
static volatile uint64_t sink;
static SDRAM double bench_fft_sdram[2048];
static double bench_fft_dtcm[2048];
static SDRAM unsigned char bench_mem_sdram_a[16384], bench_mem_sdram_b[16384];
static unsigned char bench_mem_dtcm_a[16384], bench_mem_dtcm_b[16384];

static void sink_bits(double v) { uint64_t b; memcpy(&b, &v, sizeof(b)); sink ^= b; }
static void sort_u64(uint64_t *v, int n) {
    int i, j; for (i = 1; i < n; i++) { uint64_t x = v[i]; for (j = i; j > 0 && v[j-1] > x; j--) v[j] = v[j-1]; v[j] = x; }
}
static void print_bench(const char *name, uint64_t *t) {
    uint64_t s[BENCH_REPS]; memcpy(s, t, sizeof(s)); sort_u64(s, BENCH_REPS);
    printf("{\"kind\":\"bench\",\"name\":\"%s\",\"reps\":%d,\"min\":%llu,\"median\":%llu}\n", name, BENCH_REPS,
           (unsigned long long)s[0], (unsigned long long)((s[BENCH_REPS/2-1] + s[BENCH_REPS/2]) / 2));
}
static void bench_fft(const char *name, double *buf, int inverse) {
    uint64_t t[BENCH_REPS], a, b; int r; size_t k;
    for (r = 0; r < BENCH_REPS; r++) {
#if APCG_OPT_MEMSHARE
        /* level 3: the ABS path has no complex transform; the same bench names time the real transform of 1024 points */
        for (k = 0; k < 1024; k++) buf[k] = sin(0.01*(double)k);
        a = apcg_clock(); (void)(inverse ? apcg_irfft64(buf, buf, 1024) : apcg_rfft64(buf, buf, 1024)); b = apcg_clock();
#else
        for (k = 0; k < 1024; k++) { buf[2*k] = sin(0.01*(double)k); buf[2*k+1] = 0; }
        a = apcg_clock(); (void)apcg_fft64(buf, 1024, inverse); b = apcg_clock();
#endif
        t[r] = elapsed(a, b); sink_bits(buf[0]);
    }
    print_bench(name, t);
}
static void bench_memset(const char *name, unsigned char *buf) {
    uint64_t t[BENCH_REPS], a, b; int r;
    for (r = 0; r < BENCH_REPS; r++) {
        a = apcg_clock(); memset(buf, r, 16384); b = apcg_clock();
        t[r] = elapsed(a, b); sink ^= buf[r];
    }
    print_bench(name, t);
}
static void bench_memcpy(const char *name, unsigned char *dst, const unsigned char *src) {
    uint64_t t[BENCH_REPS], a, b; int r;
    for (r = 0; r < BENCH_REPS; r++) {
        a = apcg_clock(); memcpy(dst, src, 16384); b = apcg_clock();
        t[r] = elapsed(a, b); sink ^= dst[r];
    }
    print_bench(name, t);
}
static void bench_chi2(const char *name, double df) {
    uint64_t t[BENCH_REPS], a, b; int r; double v;
    for (r = 0; r < BENCH_REPS; r++) {
        a = apcg_clock(); v = apcg_screen_chi2_isf(df); b = apcg_clock();
        t[r] = elapsed(a, b); sink_bits(v);
    }
    print_bench(name, t);
}
static void run_benchmarks(void) {
    bench_fft("fft1024_fwd_sdram", bench_fft_sdram, 0);
    bench_fft("fft1024_inv_sdram", bench_fft_sdram, 1);
    bench_fft("fft1024_fwd_dtcm", bench_fft_dtcm, 0);
    bench_fft("fft1024_inv_dtcm", bench_fft_dtcm, 1);
    bench_memset("memset16k_sdram", bench_mem_sdram_a);
    bench_memset("memset16k_dtcm", bench_mem_dtcm_a);
    bench_memcpy("memcpy16k_sdram_to_sdram", bench_mem_sdram_b, bench_mem_sdram_a);
    bench_memcpy("memcpy16k_dtcm_to_dtcm", bench_mem_dtcm_b, bench_mem_dtcm_a);
    bench_chi2("chi2_isf_64", 64.0);
    bench_chi2("chi2_isf_128", 128.0);
    printf("{\"kind\":\"bench_end\",\"sink\":%llu}\n", (unsigned long long)sink);
}
static void print_prof_header(void) {
    size_t k;
    printf(",\"profile\":1,\"sdram_cache\":\"%s\",\"prof_sections\":[", APCG_SDRAM_CACHE);
    for (k = 0; k < APCG_P_COUNT; k++) printf("%s\"%s\"", k ? "," : "", apcg_prof_names[k]);
    printf("]");
}
static void print_prof_frame(void) {
    size_t k;
    printf(",\"prof\":[");
    for (k = 0; k < APCG_P_COUNT; k++) printf("%s%lu", k ? "," : "", (unsigned long)apcg_prof_cycles[k]);
    printf("],\"pcalls\":[");
    for (k = 0; k < APCG_P_COUNT; k++) printf("%s%lu", k ? "," : "", (unsigned long)apcg_prof_calls[k]);
    printf("]");
}
#endif

int main(void) {
    size_t c, h, i; uint64_t a, b, overhead, init_ticks; unsigned ccr = 0;
#ifdef APCG_MEM_WATERMARK
    wm_start();
#endif
#ifndef APCG_MCU
    { const char *dump = getenv("APCG_DUMP_W");
#ifdef APCG_QEMU_DUMP_PATH   /* qemu build only (tools/mcu/run_qemu_replay.sh, QEMU_DUMP_W): no environment there */
      dump = APCG_QEMU_DUMP_PATH;
#endif
      if (dump) { w_dump = fopen(dump, "wb"); if (!w_dump) return 3; } }
#endif
    apcg_board_init();
    a = apcg_clock(); apcg_fft_init(); b = apcg_clock(); init_ticks = elapsed(a, b);
    a = apcg_clock(); b = apcg_clock(); overhead = elapsed(a, b);
#ifdef APCG_MCU
    ccr = apcg_cache_bits();
#endif
#ifndef APCG_PROFILE
    printf("{\"kind\":\"header\",\"firmware\":\"abs_mcu_replay\",\"board\":\"%s\",\"clock\":\"%s\",\"core_clock_hz\":%lu,"
           "\"compiler\":\"%s\",\"flags\":\"%s\",\"build_type\":\"%s\",\"git_commit\":\"%s\",\"timer_overhead\":%llu,"
           "\"fft_init_ticks\":%llu,\"state_bytes\":%lu,\"table_bytes\":%lu,\"cache_ccr_ic_dc\":%u,\"cases\":%lu" APCG_OPT_FMT "}\n",
           apcg_board_name(), apcg_clock_unit(), (unsigned long)apcg_core_clock_hz(), __VERSION__, APCG_BUILD_FLAGS,
           APCG_BUILD_TYPE, APCG_GIT_COMMIT, (unsigned long long)overhead, (unsigned long long)init_ticks,
           (unsigned long)sizeof(state), (unsigned long)apcg_fft_table_bytes(), ccr, (unsigned long)apcg_abs_input_count APCG_OPT_ARGS);
#else
    printf("{\"kind\":\"header\",\"firmware\":\"abs_mcu_replay\",\"board\":\"%s\",\"clock\":\"%s\",\"core_clock_hz\":%lu,"
           "\"compiler\":\"%s\",\"flags\":\"%s\",\"build_type\":\"%s\",\"git_commit\":\"%s\",\"timer_overhead\":%llu,"
           "\"fft_init_ticks\":%llu,\"state_bytes\":%lu,\"table_bytes\":%lu,\"cache_ccr_ic_dc\":%u,\"cases\":%lu" APCG_OPT_FMT,
           apcg_board_name(), apcg_clock_unit(), (unsigned long)apcg_core_clock_hz(), __VERSION__, APCG_BUILD_FLAGS,
           APCG_BUILD_TYPE, APCG_GIT_COMMIT, (unsigned long long)overhead, (unsigned long long)init_ticks,
           (unsigned long)sizeof(state), (unsigned long)apcg_fft_table_bytes(), ccr, (unsigned long)apcg_abs_input_count APCG_OPT_ARGS);
    print_prof_header();
    printf("}\n");
    run_benchmarks();
#endif
    for (c = 0; c < apcg_abs_input_count; c++) {
        const apcg_abs_input *v = &apcg_abs_inputs[c]; uint64_t worst = 0, total = 0;
        if (v->hops > MAX_HOPS) { printf("{\"kind\":\"error\",\"case\":\"%s\",\"reason\":\"hops\"}\n", v->name); return 2; }
        memcpy(input, v->data, v->hops * 256 * sizeof(double));
        apcg_abs_init(&state);
        for (h = 0; h < v->hops; h++) {
            const double *w; double norm = 0; uint64_t t; int rc; size_t before = apcg_abs_events(&state);
#ifdef APCG_PROFILE
            apcg_prof_reset();
#endif
            a = apcg_clock(); rc = apcg_abs_update(&state, input + h * 256, input + h * 256 + 128); b = apcg_clock();
            t = elapsed(a, b);
            if (rc) { printf("{\"kind\":\"error\",\"case\":\"%s\",\"frame\":%lu,\"rc\":%d}\n", v->name, (unsigned long)(h + 1), rc); return 2; }
            w = apcg_abs_weights(&state);
            for (i = 0; i < 512; i++) {
                if (!isfinite(w[i])) { printf("{\"kind\":\"error\",\"case\":\"%s\",\"frame\":%lu,\"reason\":\"nonfinite\"}\n", v->name, (unsigned long)(h + 1)); return 2; }
                norm += w[i] * w[i];
            }
#ifndef APCG_MCU
            if (w_dump && fwrite(w, sizeof(double), 512, w_dump) != 512) return 3;
#endif
            if (t > worst) worst = t;
            total += t;
#ifndef APCG_PROFILE
            printf("{\"kind\":\"frame\",\"case\":\"%s\",\"frame\":%lu,\"cycles\":%llu,\"branch\":\"%s\",\"detected\":%d,"
                   "\"screened\":%d,\"tau\":%lld,\"iterations\":%d,\"norm\":%.17g,\"hash\":\"%016llx\"}\n",
                   v->name, (unsigned long)(h + 1), (unsigned long long)t, apcg_abs_branch(&state) == 1 ? "recovery" : "normal",
                   apcg_abs_events(&state) > before, state.screened,
                   apcg_abs_events(&state) > before ? (long long)apcg_abs_event_tau(&state, apcg_abs_events(&state) - 1) : -1LL,
                   state.iterations, sqrt(norm), (unsigned long long)fnv1a(w, 512 * sizeof(double)));
#else
            printf("{\"kind\":\"frame\",\"case\":\"%s\",\"frame\":%lu,\"cycles\":%llu,\"branch\":\"%s\",\"detected\":%d,"
                   "\"screened\":%d,\"tau\":%lld,\"iterations\":%d,\"norm\":%.17g,\"hash\":\"%016llx\"",
                   v->name, (unsigned long)(h + 1), (unsigned long long)t, apcg_abs_branch(&state) == 1 ? "recovery" : "normal",
                   apcg_abs_events(&state) > before, state.screened,
                   apcg_abs_events(&state) > before ? (long long)apcg_abs_event_tau(&state, apcg_abs_events(&state) - 1) : -1LL,
                   state.iterations, sqrt(norm), (unsigned long long)fnv1a(w, 512 * sizeof(double)));
            print_prof_frame();
            printf("}\n");
#endif
        }
        printf("{\"kind\":\"case_end\",\"case\":\"%s\",\"frames\":%lu,\"events\":%lu,\"max_cycles\":%llu,\"total_cycles\":%llu}\n",
               v->name, (unsigned long)v->hops, (unsigned long)apcg_abs_events(&state), (unsigned long long)worst,
               (unsigned long long)total);
    }
#ifdef APCG_MEM_WATERMARK
    printf("{\"kind\":\"complete\",\"cases\":%lu", (unsigned long)apcg_abs_input_count);
    wm_print_fields();
#else
    printf("{\"kind\":\"complete\",\"cases\":%lu}\n", (unsigned long)apcg_abs_input_count);
#endif
#ifndef APCG_MCU
    if (w_dump) fclose(w_dump);
#endif
#ifdef APCG_MCU
    for (;;) {}
#endif
    return 0;
}
