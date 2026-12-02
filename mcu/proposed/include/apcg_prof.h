#ifndef APCG_PROF_H
#define APCG_PROF_H
#include <stdint.h>
/* Section profiling of the ABS update (inclusive cycles; nested sections allowed).
 * Compiled in only with APCG_PROFILE; without it every macro is a constant and the generated code is unchanged. */
enum { APCG_P_STATS, APCG_P_EVENT_ADD, APCG_P_WINSTATS, APCG_P_PRED, APCG_P_SCREEN, APCG_P_CHI2, APCG_P_REFINE,
       APCG_P_FEATURES, APCG_P_SANDWICH, APCG_P_LOC_START, APCG_P_EVENT_SOLVE, APCG_P_POOLED, APCG_P_OP_SETUP,
       APCG_P_OP_APPLY, APCG_P_OP_PRECOND, APCG_P_FFT, APCG_P_PCG_STOP,
       APCG_P_RFFT, /* real transforms (apcg_rfft64, apcg_irfft64): time and calls */
       APCG_P_FFT_LEN, /* all transforms: calls = number of transforms, cycles = sum of their lengths */
       APCG_P_COUNT };
#ifdef APCG_PROFILE
extern uint32_t apcg_prof_cycles[APCG_P_COUNT], apcg_prof_calls[APCG_P_COUNT];
extern const char *const apcg_prof_names[APCG_P_COUNT];
uint32_t apcg_prof_now(void);
void apcg_prof_reset(void);
#define APCG_PROF_NOW() apcg_prof_now()
#define APCG_PROF_ADD(id, t0) do { apcg_prof_cycles[id] += apcg_prof_now() - (t0); apcg_prof_calls[id]++; } while (0)
#define APCG_PROF_COUNT(id, n) do { apcg_prof_cycles[id] += (uint32_t)(n); apcg_prof_calls[id]++; } while (0)
#else
#define APCG_PROF_NOW() 0u
#define APCG_PROF_ADD(id, t0) ((void)(t0))
#define APCG_PROF_COUNT(id, n) ((void)(n))
#endif
#endif
