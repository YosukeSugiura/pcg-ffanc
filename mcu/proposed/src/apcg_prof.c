#ifdef APCG_PROFILE
#define _POSIX_C_SOURCE 200809L
#include "apcg_prof.h"
#include <string.h>
#ifndef APCG_MCU
#include <time.h>
#endif
uint32_t apcg_prof_cycles[APCG_P_COUNT], apcg_prof_calls[APCG_P_COUNT];
const char *const apcg_prof_names[APCG_P_COUNT] = {"stats", "event_add", "winstats", "pred", "screen", "chi2", "refine",
    "features", "sandwich", "loc_start", "event_solve", "pooled", "op_setup", "op_apply", "op_precond", "fft", "pcg_stop",
    "rfft", "fft_len"};
void apcg_prof_reset(void) {
    memset(apcg_prof_cycles, 0, sizeof(apcg_prof_cycles));
    memset(apcg_prof_calls, 0, sizeof(apcg_prof_calls));
}
uint32_t apcg_prof_now(void) {
#if defined(APCG_PROF_CLOCK_ZERO)   /* qemu (tools/mcu/run_qemu_replay.sh): no cycle counter, as apcg_clock() there */
    return 0u;
#elif defined(APCG_MCU)
    return *(volatile uint32_t *)0xE0001004u;
#else
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint32_t)((uint64_t)t.tv_sec * 1000000000u + (uint64_t)t.tv_nsec);
#endif
}
#else
typedef int apcg_prof_unused;
#endif
