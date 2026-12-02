#ifndef APCG_OPERATOR_H
#define APCG_OPERATOR_H
#include "apcg_stats.h"
#include "apcg_memshare.h"
/* Generic regularized covariance operator with up to three weighted edges.
 * Caller owns all storage and keeps the history immutable until next setup. */
enum { APCG_OPERATOR_EDGES=3 };
/* Storage of the spectra and work signals. APCG_OPT_MEMSHARE (real transforms of length 1024 only): a half spectrum
 * takes 1024+2 doubles (rfft writes n+2), a real signal of 1024 samples 1024, the preconditioner 513 bins. */
#if APCG_OPT_MEMSHARE
enum { APCG_OP_N = 1026, APCG_OP_PRE = 513 };
#else
enum { APCG_OP_N = 2048, APCG_OP_PRE = 1024 };
#endif
typedef struct {
    const apcg_stats *history;
    double cf[APCG_OP_N], edges[APCG_OPERATOR_EDGES][APCG_OP_N], end[APCG_OP_N];
    double freq[APCG_OP_N],acc[APCG_OP_N],work[APCG_OP_N],pre[APCG_OP_PRE];
    double coefficients[APCG_OPERATOR_EDGES],ridge;
    size_t edge_count,meff;
} apcg_operator;
int apcg_operator_setup(apcg_operator *s,const apcg_stats *history,const double *r,
                        const uint64_t *positions,const double *coefficients,size_t count,
                        double ridge,size_t meff);
/* APCG_OPT_EVSHARE: the same setup in two parts. The spectra (cf, edges, end) depend on r, positions and the
 * history only; the preconditioner pre depends on (meff, ridge). apcg_operator_setup_pre takes base512 = pre of
 * a setup with meff 512 and ridge 0 (its window preconditioner before the ridge), or NULL to compute it. */
int apcg_operator_setup_spectra(apcg_operator *s,const apcg_stats *history,const double *r,
                                const uint64_t *positions,const double *coefficients,size_t count);
int apcg_operator_setup_pre(apcg_operator *s,double ridge,size_t meff,const double *base512);
void apcg_operator_prepare(apcg_operator *s);   /* finishes pre (reciprocal under APCG_OPT_LOOPS) */
void apcg_operator_copy_spectra(apcg_operator *s,const apcg_operator *src);
void apcg_operator_apply(void *state,const double *x,double *out,size_t n);
void apcg_operator_precondition(void *state,const double *x,double *out,size_t n);
#endif
