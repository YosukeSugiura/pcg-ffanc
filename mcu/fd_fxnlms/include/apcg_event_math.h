#ifndef APCG_EVENT_MATH_H
#define APCG_EVENT_MATH_H
#include <stddef.h>
/* Event-vector components only; callers compute B statistics and solves. */
int apcg_event_tail(size_t n,size_t meff,double alpha,size_t nA,size_t nB,
                    const double *wA,double *tail,double *gamma);
int apcg_event_stein(size_t n,size_t blocks,const size_t *orders,double sigma2,
                     const double *w0,const double *solutions,const double *g_deltas,
                     double *out,double *lambdas);
#endif
