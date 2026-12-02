#ifndef APCG_EVENT_ABS_H
#define APCG_EVENT_ABS_H
#include "apcg_event.h"
#include "apcg_operator.h"
#include "apcg_range_stats.h"
#include "apcg_screen.h"
#include <stddef.h>
#include <stdint.h>
/* Anchored block shrinkage (Rule 17 'proposed': adapt='nested', ns_bstart='tau', ns_target='A', ns_var='B',
 * ns_tail='w0', default grid M/8..M). Mirrors EPCG._start_event / _nested_solve for M=512, H=128.
 * Segment B = [tau, stop); its statistics are accumulated hop by hop as in Python. Caller-owned, no allocation. */
enum { APCG_ABS_MAX_ORDERS=4, APCG_ABS_DMIN=5 };
typedef struct {
    uint64_t tau;
    size_t nA0, mtop_prev;
    int active, has_top, has_grid[3], has_wbf;
    double sA2, s2;
    double w0[512], rB[512], pB[512], eB;
    double top[512], grid[3][512], wbf[512];
    double sol[APCG_ABS_MAX_ORDERS][512], gd[APCG_ABS_MAX_ORDERS][512];
    double g0[512], gbw0[512], rhs[512], tmp[512], delta[512], rA[512], pA[512], scratch[2048];
    size_t orders[APCG_ABS_MAX_ORDERS], nords;
    double lambdas[APCG_ABS_MAX_ORDERS];
    int its[APCG_ABS_MAX_ORDERS+1], nits, s2_from_B, start_iterations;
    apcg_event_solve_context solve;   /* operator for the order-m solves */
    apcg_operator gb;                 /* G_B without ridge, all taps */
    apcg_range_work range;
} apcg_abs_event;
/* Orders used at the top order mtop (EPCG._ns_orders(mtop)). Returns the count, 0 on error. */
size_t apcg_abs_orders(size_t mtop, size_t *orders);
/* Iteration cap of the nested solves for n_B post-change samples. */
size_t apcg_abs_cap(size_t nB);
void apcg_abs_event_init(apcg_abs_event *ev);
/* Event start at the detection hop. t0: window start after any repeated-detection cut; rmain/pmain/emain: statistics
 * of [t0, stop); w: current (score-refined) controller, the warm start of w_A. */
int apcg_abs_event_start(apcg_abs_event *ev, const apcg_stats *h, uint64_t t0, uint64_t tau,
                         const double *rmain, const double *pmain, double emain,
                         const double *w, const apcg_screen *screen);
/* Adds the newest hop (already in h) to the B statistics. */
int apcg_abs_event_add_hop(apcg_abs_event *ev, const apcg_stats *h);
/* Nested solve on [tau, stop); writes the applied controller to w. */
int apcg_abs_event_solve(apcg_abs_event *ev, const apcg_stats *h, double *w);
size_t apcg_abs_event_size(void);
#endif
