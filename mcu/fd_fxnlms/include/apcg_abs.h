#ifndef APCG_ABS_H
#define APCG_ABS_H
#include "apcg_steady.h"
#include "apcg_detect_features.h"
#include "apcg_detection.h"
#include "apcg_event_abs.h"
/* Proposed method of Rule 17 (anchored block shrinkage): EPCG.update(xf_hop, dhat_hop) with
 * results/final/rule17_configs.json 'proposed', M=512, H=128. Detector and stationary PCG as in apcg_full;
 * the weighted phases of A-PCG are not used. Caller-owned state, no dynamic allocation. */
/* The latest APCG_ABS_MAX_EVENTS detections are kept in a ring; event_count counts all detections. */
enum { APCG_ABS_MAX_EVENTS=256 };
typedef struct {
    apcg_steady controller;           /* statistics (48-hop window) and the applied w */
    apcg_detect_features features;
    apcg_detection detector;
    apcg_abs_event event;
    apcg_event_solve_context solve;   /* pooled-window operator */
    apcg_range_work range;
    uint64_t restart, noise_t0;
    uint64_t detected_stop[APCG_ABS_MAX_EVENTS], detected_tau[APCG_ABS_MAX_EVENTS];
    size_t event_count;               /* total detections; entry i is at index i % APCG_ABS_MAX_EVENTS */
    double predicted[128], old_w[512], rhs[512], pcg_work[2048];
    double rmain[512], pmain[512], emain;
    size_t nwin;
    double score;
    int branch, iterations, detected, screened;
} apcg_abs;
void apcg_abs_init(apcg_abs *state);
/* One hop of filtered reference and reconstructed disturbance (128 samples each).
 * Returns 0, negative on error. The applied controller is apcg_abs_weights(). */
int apcg_abs_update(apcg_abs *state, const double *xf, const double *dhat);
size_t apcg_abs_size(void);
const double *apcg_abs_weights(const apcg_abs *state);
size_t apcg_abs_events(const apcg_abs *state);
/* Detection index in [0, events); only the latest APCG_ABS_MAX_EVENTS are kept, older indices return 0. */
uint64_t apcg_abs_event_stop(const apcg_abs *state, size_t index);
uint64_t apcg_abs_event_tau(const apcg_abs *state, size_t index);
/* 0: stationary window solve, 1: nested event solve; -1 on a null state. */
int apcg_abs_branch(const apcg_abs *state);
#endif
