#ifndef APCG_RANGE_STATS_H
#define APCG_RANGE_STATS_H
#include "apcg_stats.h"
/* Work storage is caller-owned; maximum 8192-point real transform. */
enum { APCG_RANGE_MAX_FFT=8192 };
typedef struct {
    double a[2*APCG_RANGE_MAX_FFT], b[2*APCG_RANGE_MAX_FFT], d[2*APCG_RANGE_MAX_FFT];
} apcg_range_work;
/* Statistics for [begin,end), preserving the samples before begin. The
 * requested samples and preceding M-1 samples must remain in the history. */
int apcg_range_stats(const apcg_stats *history, uint64_t begin,uint64_t end,
                     apcg_range_work *work,double *r,double *p,double *e);
#endif
