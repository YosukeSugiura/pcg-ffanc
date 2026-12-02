#ifndef APCG_STATS_H
#define APCG_STATS_H
#include <stddef.h>
#include <stdint.h>

enum { APCG_M=512, APCG_H=128, APCG_WINDOW=48, APCG_FFT=1024,
       APCG_HISTORY=8192 };
/* Fixed-size, caller-owned state: no allocation during processing. */
typedef struct {
    double xf[APCG_HISTORY];
    double r[APCG_M], p[APCG_M], e0;
    double seg_r[APCG_WINDOW][APCG_M], seg_p[APCG_WINDOW][APCG_M];
    double seg_e[APCG_WINDOW];
    uint64_t samples, hops;
    double a[2*APCG_FFT], b[2*APCG_FFT], d[2*APCG_FFT];
    double dh[APCG_HISTORY];
} apcg_stats;
void apcg_stats_init(apcg_stats *s);
int apcg_stats_hop(apcg_stats *s, const double *xf, const double *dhat);
#endif
