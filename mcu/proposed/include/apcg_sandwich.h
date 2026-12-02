#ifndef APCG_SANDWICH_H
#define APCG_SANDWICH_H
#include <stddef.h>
#include "apcg_opt.h"
#include "apcg_memshare.h"
enum { APCG_SW_M=512, APCG_SW_H=128, APCG_SW_JMAX=768, APCG_SW_N=2048, APCG_SW_N2=1024 };
/* Caller-owned scratch; input arrays and output may not alias it. */
#if APCG_OPT_MEMSHARE
/* APCG_OPT_MEMSHARE (real transforms only): every spectrum is a half spectrum of n+2 doubles (n <= APCG_SW_N), and the
 * preconditioner is symmetric, so pre holds bins 0..M. */
typedef struct {
    double xs[APCG_SW_N+2], kernel[APCG_SW_N+2], work[APCG_SW_N+2], aux[APCG_SW_N+2];
    double pre[APCG_SW_M+1], x[APCG_SW_M], res[APCG_SW_M], z[APCG_SW_M];
    double direction[APCG_SW_M], applied[APCG_SW_M];
} apcg_sandwich;
#else
typedef struct {
    double xs[2*APCG_SW_N], kernel[2*APCG_SW_N], work[2*APCG_SW_N], aux[2*APCG_SW_N];
    double pre[APCG_SW_N2], x[APCG_SW_M], res[APCG_SW_M], z[APCG_SW_M];
    double direction[APCG_SW_M], applied[APCG_SW_M];
} apcg_sandwich;
#endif
/* segment has 511 samples before J followed by nJ samples, padded with
 * zeros at the beginning where necessary; gam contains 128 lags; cpre is the
 * 513-point real preconditioner spectrum. For nJ <= 768 the transform used
 * by the reference is 2048. No dynamic allocation. */
int apcg_sandwich_q(apcg_sandwich *state,const double *segment,size_t nJ,
                    const double *gam,const double *cpre,const double *g,
                    double threshold,size_t max_iterations,double *q,size_t *iterations);
/* cv_short != 0: the residual-covariance product C v uses the shortest power-of-two
 * transform >= nJ + 127 (EPCGConfig.sw_cv_short); 0 is identical to apcg_sandwich_q. */
int apcg_sandwich_q_cv(apcg_sandwich *state,const double *segment,size_t nJ,
                       const double *gam,const double *cpre,const double *g,
                       double threshold,size_t max_iterations,int cv_short,double *q,size_t *iterations);
#endif
