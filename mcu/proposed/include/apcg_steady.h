#ifndef APCG_STEADY_H
#define APCG_STEADY_H
#include "apcg_stats.h"
typedef struct {
    apcg_stats stats;
    double w[APCG_M], scratch[4*APCG_M];
    double cf[2*APCG_FFT], e0[2*APCG_FFT], e1[2*APCG_FFT];
    double freq[2*APCG_FFT], acc[2*APCG_FFT], tmp[2*APCG_FFT];
    double pre[APCG_FFT], rhs[APCG_M];
    double ridge;
    size_t meff, nwin;
    int stop_enabled;
} apcg_steady;
void apcg_steady_init(apcg_steady *s);
/* Returns PCG iterations, or -1 on error. Detection intentionally disabled. */
int apcg_steady_hop(apcg_steady *s, const double *xf, const double *dhat);
int apcg_steady_add(apcg_steady *s, const double *xf, const double *dhat);
/* refine: full-order 8-step score fit without statistical stopping. */
int apcg_steady_solve(apcg_steady *s, int refine);
size_t apcg_steady_size(void);
const double *apcg_steady_weights(const apcg_steady *s);
#endif
