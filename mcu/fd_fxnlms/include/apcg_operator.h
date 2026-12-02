#ifndef APCG_OPERATOR_H
#define APCG_OPERATOR_H
#include "apcg_stats.h"
/* Generic regularized covariance operator with up to three weighted edges.
 * Caller owns all storage and keeps the history immutable until next setup. */
enum { APCG_OPERATOR_EDGES=3 };
typedef struct {
    const apcg_stats *history;
    double cf[2048], edges[APCG_OPERATOR_EDGES][2048], end[2048];
    double freq[2048],acc[2048],work[2048],pre[1024];
    double coefficients[APCG_OPERATOR_EDGES],ridge;
    size_t edge_count,meff;
} apcg_operator;
int apcg_operator_setup(apcg_operator *s,const apcg_stats *history,const double *r,
                        const uint64_t *positions,const double *coefficients,size_t count,
                        double ridge,size_t meff);
void apcg_operator_apply(void *state,const double *x,double *out,size_t n);
void apcg_operator_precondition(void *state,const double *x,double *out,size_t n);
#endif
