#ifndef APCG_METRICS_H
#define APCG_METRICS_H
#include <stddef.h>
/* Full-length run only; `failed` is evaluated by caller using the same
 * simulator failure rule. stop_hop is ceil(1 second / hop duration).
 * For stationary, final_eval uses [0,32) and last floor(1 second / hop)
 * hops; for abrupt S2 it uses [stop_hop,stop_hop+32) and the remainder. */
int apcg_metrics_abrupt(const double *tp, const double *up, size_t hops,
                        int stationary, int failed, size_t stop_hop,
                        size_t one_second_hops_floor, double *a1, double *a2);
#endif
