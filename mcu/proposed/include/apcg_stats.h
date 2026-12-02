#ifndef APCG_STATS_H
#define APCG_STATS_H
#include <stddef.h>
#include <stdint.h>
#include "apcg_memshare.h"
#include "apcg_place.h"

enum { APCG_M=512, APCG_H=128, APCG_WINDOW=48, APCG_FFT=1024,
       APCG_HISTORY=8192 };
/* Fixed-size, caller-owned state: no allocation during processing.
 * APCG_PLACE_ONCHIP with APCG_OPT_MEMSHARE: xf and dh point to the OCRAM history (bound by apcg_abs_update). */
typedef struct {
#if APCG_PLACE_ONCHIP && APCG_OPT_MEMSHARE
    double *xf;
#else
    double xf[APCG_HISTORY];
#endif
    double r[APCG_M], p[APCG_M], e0;
    double seg_r[APCG_WINDOW][APCG_M], seg_p[APCG_WINDOW][APCG_M];
    double seg_e[APCG_WINDOW];
    uint64_t samples, hops;
#if !APCG_OPT_MEMSHARE
    double a[2*APCG_FFT], b[2*APCG_FFT], d[2*APCG_FFT];
#endif
#if APCG_PLACE_ONCHIP && APCG_OPT_MEMSHARE
    double *dh;
#else
    double dh[APCG_HISTORY];
#endif
} apcg_stats;
void apcg_stats_init(apcg_stats *s);
#if !APCG_OPT_MEMSHARE
int apcg_stats_hop(apcg_stats *s, const double *xf, const double *dhat);
#else
/* APCG_OPT_MEMSHARE: as apcg_stats_hop (real transforms), with the three work signals a, b, d in ws (3*(APCG_FFT+2)
 * doubles, owned by the caller and free after the call; a half spectrum of length APCG_FFT takes APCG_FFT+2 doubles). */
int apcg_stats_hop_ws(apcg_stats *s, const double *xf, const double *dhat, double *ws);
#endif
#endif
