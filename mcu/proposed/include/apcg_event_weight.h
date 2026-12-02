#ifndef APCG_EVENT_WEIGHT_H
#define APCG_EVENT_WEIGHT_H
#include "apcg_pcg.h"
#include <stddef.h>
typedef struct { double D,alpha,neff,gamma,sB2; size_t meff; int full_order,late_plugin; } apcg_event_weight_result;
/* Compute METHOD_SPEC §2.1–2.2 scalars. GB is the unregularized B operator;
 * wB must already have been solved when nB > M+H. meff=M for full order.
 * scratch must contain at least 2*M doubles and must not alias the inputs. */
int apcg_event_weight_parameters(size_t M,size_t H,size_t nA,size_t nA0,size_t nB,
    const double *wA,const double *wB,const double *pB,double eB,double sA2,
    apcg_linear_op GB,void *ctx,double *scratch,apcg_event_weight_result *result);
#endif
