#ifndef APCG_EVENT_H
#define APCG_EVENT_H
#include "apcg_operator.h"
#include "apcg_range_stats.h"
#include "apcg_screen.h"
#include <stdint.h>
/* Caller-owned event state and scratch. This intermediate interface is not
 * yet connected to the detector and does not manage repeated detections. */
typedef struct {
    apcg_operator op;
    double p[512], e0, n;
    int stop_enabled;
} apcg_event_solve_context;
typedef struct {
    uint64_t tau,t0_start;
    size_t nA0;
    int active,plug,iterations,nested_on;
    size_t nested_iterations[4];
    double sA2,alpha;
    double wA[512],wB[512],rB[512],pB[512],eB;
    double rmain[512],pmain[512],emain,rwork[512],pwork[512];
    double rhs[512],tail[512],tmp[1024],scratch[2048];
    double solutions[4][512],gdelta[4][512],g0[512],gbw0[512],wbf[512],delta[512],lambdas[4];
    apcg_range_work range;
    apcg_event_solve_context solve;
} apcg_event;
void apcg_event_init(apcg_event *ev);
int apcg_event_start(apcg_event *ev,const apcg_stats *history,uint64_t t0,uint64_t tau,
                     const double *w,const apcg_screen *screen);
/* Returns 0 after update, 1 if the event has expired, negative on error. */
int apcg_event_update(apcg_event *ev,const apcg_stats *history,uint64_t t0,double *w);
/* Weighted update for tau < stop and stop-tau < 1024 only. */
int apcg_event_weighted(apcg_event *ev,const apcg_stats *history,uint64_t t0,double *w);
size_t apcg_event_size(void);
const double *apcg_event_anchor(const apcg_event *ev);
double apcg_event_alpha(const apcg_event *ev);
const double *apcg_event_postfit(const apcg_event *ev);
#endif
