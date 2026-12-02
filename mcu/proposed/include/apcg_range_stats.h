#ifndef APCG_RANGE_STATS_H
#define APCG_RANGE_STATS_H
#include "apcg_stats.h"
#include "apcg_memshare.h"
/* Work storage is caller-owned; maximum 8192-point real transform. */
enum { APCG_RANGE_MAX_FFT=8192 };
#if APCG_OPT_MEMSHARE
/* real transforms only (APCG_OPT_RFFT, required by MEMSHARE): a real signal of length n <= APCG_RANGE_MAX_FFT is
 * transformed in place into its half spectrum, which takes n+2 doubles. Two buffers are live: B holds the spectrum
 * of b for the whole call, A holds a (then its product and r) and is then reused for d (then its product and p). */
typedef struct {
    double A[APCG_RANGE_MAX_FFT+2], B[APCG_RANGE_MAX_FFT+2];
} apcg_range_work;
#else
typedef struct {
    double a[2*APCG_RANGE_MAX_FFT], b[2*APCG_RANGE_MAX_FFT], d[2*APCG_RANGE_MAX_FFT];
} apcg_range_work;
#endif
/* Statistics for [begin,end), preserving the samples before begin. The
 * requested samples and preceding M-1 samples must remain in the history. */
int apcg_range_stats(const apcg_stats *history, uint64_t begin,uint64_t end,
                     apcg_range_work *work,double *r,double *p,double *e);
#endif
