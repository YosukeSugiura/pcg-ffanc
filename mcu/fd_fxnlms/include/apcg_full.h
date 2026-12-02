#ifndef APCG_FULL_H
#define APCG_FULL_H
#include "apcg_signal.h"
#include "apcg_steady.h"
#include "apcg_detect_features.h"
#include "apcg_detection.h"
#include "apcg_event.h"
/* Experimental full-path controller. Caller owns state; no dynamic allocation. */
enum { APCG_FULL_MAX_EVENTS=256 };
typedef struct {
    apcg_signal signal;
    apcg_steady controller;
    apcg_detect_features features;
    apcg_detection detector;
    apcg_event event;
    uint64_t restart,noise_t0;
    uint64_t detected_stop[APCG_FULL_MAX_EVENTS],detected_tau[APCG_FULL_MAX_EVENTS];
    size_t event_count;
    double y[128],e[128],xf[128],dhat[128],old_w[512],rhs[512],pcg_work[2048];
    double objective,score;
    int branch,iterations,detected;
} apcg_full;
void apcg_full_init(apcg_full *state);
int apcg_full_hop(apcg_full *state,const double *x,const double *uncontrolled,
                  const double *s,size_t ns,const double *shat,size_t nhat);
size_t apcg_full_size(void);
const double *apcg_full_signal(const apcg_full *state,unsigned index);
const double *apcg_full_weights(const apcg_full *state);
size_t apcg_full_events(const apcg_full *state);
uint64_t apcg_full_event_stop(const apcg_full *state,size_t index);
uint64_t apcg_full_event_tau(const apcg_full *state,size_t index);
int apcg_full_branch(const apcg_full *state);
int apcg_full_iterations(const apcg_full *state);
double apcg_full_objective(const apcg_full *state);
#endif
