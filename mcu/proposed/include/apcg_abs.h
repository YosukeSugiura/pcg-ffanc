#ifndef APCG_ABS_H
#define APCG_ABS_H
#include "apcg_steady.h"
#include "apcg_detect_features.h"
#include "apcg_detection.h"
#include "apcg_event_abs.h"
#include "apcg_opt.h"
#include "apcg_place.h"
#if APCG_PLACE_ONCHIP && !APCG_OPT_MEMSHARE
#error "APCG_PLACE_ONCHIP needs APCG_OPT 3 (APCG_OPT_MEMSHARE)"
#endif
/* Proposed method of Rule 17 (anchored block shrinkage): EPCG.update(xf_hop, dhat_hop) with
 * results/final/rule17_configs.json 'proposed', M=512, H=128. Detector and stationary PCG as in apcg_full;
 * the weighted phases of A-PCG are not used. Caller-owned state, no dynamic allocation. */
/* The latest APCG_ABS_MAX_EVENTS detections are kept in a ring; event_count counts all detections. */
enum { APCG_ABS_MAX_EVENTS=256 };
#if APCG_OPT_MEMSHARE
/* APCG_OPT_MEMSHARE: the controller holds the statistics and the applied w only (no steady-state solver fields). */
#if APCG_PLACE_ONCHIP
/* APCG_PLACE_ONCHIP: w points to its DTCM buffer (bound by apcg_abs_update) */
typedef struct { apcg_stats stats; double *w; } apcg_abs_controller;
#else
typedef struct { apcg_stats stats; double w[APCG_M]; } apcg_abs_controller;
#endif

/* APCG_OPT_MEMSHARE: spectra (cf, edge 0, end) of the pooled operator, valid for one (stop, t0). The statistics, and so
 * rmain, change only when a hop is added, which changes stop; within one call the spectra depend on (stop, t0) only. */
typedef struct { double cf[APCG_OP_N], e0[APCG_OP_N], end[APCG_OP_N]; uint64_t stop, t0; int valid; } apcg_pool_spectra;

/* Per-call common outputs of apcg_abs_update (APCG_PLACE_ONCHIP: separate object in OCRAM). */
typedef struct { double predicted[128], old_w[512]; double rmain[512], pmain[512], emain; size_t nwin; } apcg_abs_percall;

/* APCG_OPT_MEMSHARE: the per-call scratch of apcg_abs_update, one phase per member (MEMSHARE.md). Within one call the
 * phases run in this order: stats hop (stats), window statistics (range), screen, refined solve (pooled), features
 * (features), sandwich (sandwich), event start (ev_start) or event solve (ev_solve), stationary solve (pooled). A
 * member is live only inside its own phase, so the members share one block of memory of the largest phase. */
typedef union {
    apcg_range_work range;                 /* window statistics [t0, stop) */
    double stats[3*(APCG_FFT+2)];          /* apcg_stats_hop_ws: a, b, d (half spectra, n+2 doubles each) */
    apcg_detect_work features;             /* feature builder work (its outputs stay in apcg_abs) */
    apcg_sandwich sandwich;
    struct { apcg_event_solve_context solve; double pcg[4*APCG_M]; double rhs[APCG_M]; } pooled;
    apcg_abs_event_start_work ev_start;
    apcg_abs_event_solve_work ev_solve;
} apcg_abs_arena;
#endif

typedef struct {
#if APCG_OPT_MEMSHARE
    apcg_abs_controller controller;   /* statistics (48-hop window) and the applied w */
#if APCG_PLACE_ONCHIP
    apcg_screen *scr;                 /* residual-energy screen, OCRAM (bound by apcg_abs_update) */
#else
    apcg_screen screen;               /* residual-energy screen: persistent history (apcg_detection without the sandwich) */
#endif
#else
    apcg_steady controller;           /* statistics (48-hop window) and the applied w */
#endif
    apcg_detect_features features;    /* MEMSHARE: outputs per call; work pointers bound by apcg_abs_update */
#if !APCG_OPT_MEMSHARE
    apcg_detection detector;
#endif
#if APCG_OPT_MEMSHARE && APCG_PLACE_ONCHIP
    apcg_abs_event *evt;              /* persistent event state, OCRAM (bound by apcg_abs_update) */
#else
    apcg_abs_event event;             /* MEMSHARE: persistent event state only */
#endif
#if !APCG_OPT_MEMSHARE
    apcg_event_solve_context solve;   /* pooled-window operator */
    apcg_range_work range;
#endif
    uint64_t restart, noise_t0;
#if APCG_OPT_MEMSHARE && APCG_PLACE_ONCHIP
    uint64_t *det_stop, *det_tau;     /* detection ring, OCRAM (bound by apcg_abs_update) */
#else
    uint64_t detected_stop[APCG_ABS_MAX_EVENTS], detected_tau[APCG_ABS_MAX_EVENTS];
#endif
    size_t event_count;               /* total detections; entry i is at index i % APCG_ABS_MAX_EVENTS */
#if APCG_OPT_MEMSHARE && APCG_PLACE_ONCHIP
    apcg_abs_percall *pc;             /* per-call outputs, OCRAM (bound by apcg_abs_update) */
    apcg_abs_arena *arp;              /* the phase arena, OCRAM (bound by apcg_abs_update) */
#else
    double predicted[128], old_w[512];
#if !APCG_OPT_MEMSHARE
    double rhs[512], pcg_work[2048];
#endif
    double rmain[512], pmain[512], emain;
    size_t nwin;
#if APCG_OPT_MEMSHARE
    apcg_abs_arena ar;
#endif
#endif
#if APCG_OPT_MEMSHARE
    apcg_pool_spectra pool_spec;      /* refine-solve spectra of the pooled operator, for the stationary solve of the same call */
#endif
#if APCG_OPT_EVSHARE && !APCG_OPT_MEMSHARE
    uint64_t spec_stop, spec_t0; int spec_valid;   /* spectra of the pooled operator, valid for one (stop, t0) */
#endif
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
