#ifndef APCG_DETECT_FEATURES_H
#define APCG_DETECT_FEATURES_H
#include "apcg_stats.h"
#include "apcg_range_stats.h"
#include "apcg_memshare.h"
#include <stddef.h>
#include <stdint.h>
/* Statistics builder for an aligned, ordinary fixed window. Event windows and
 * controller refinement have not been integrated. All storage is caller-owned. */
#if !APCG_OPT_MEMSHARE
typedef struct {
    double predicted[128],localization[256],segment[1279],gam[128],cpre[513],g[512];
    double residual[6144],work[2048];
    size_t loc_count,nJ,nwin;
    double rmain[512],pmain[512],emain;
    apcg_range_work range;
} apcg_detect_features;
#else
/* APCG_OPT_MEMSHARE: the outputs (kept for the sandwich and the localisation) stay here; the work storage is the
 * apcg_detect_work of the ABS arena, bound to residual, work, rmain, pmain and range before each call. */
typedef struct {
    double predicted[128],localization[256],segment[1279],gam[128],cpre[513],g[512];
    size_t loc_count,nJ,nwin;
    double emain;
    double *residual,*work;
    const double *rmain,*pmain;   /* read-only: the caller's window statistics (WINREUSE), set per call */
    apcg_range_work *range;
} apcg_detect_features;
/* work storage of the feature builder (one phase of the ABS arena). residual is live with the range buffers (the
 * correlation and the autocorrelation read it while the transforms use them), so it has its own storage. */
typedef struct {
    apcg_range_work range;
    double residual[6144],work[2048];
} apcg_detect_work;
#endif
int apcg_detect_features_build(apcg_detect_features *out,const apcg_stats *stats,
                               const double *w,uint64_t noise_t0);
int apcg_detect_features_window(apcg_detect_features *out,const apcg_stats *stats,
                                const double *w,uint64_t noise_t0,uint64_t restart);
/* APCG_OPT_WINREUSE: as apcg_detect_features_window, with the window statistics [window_t0, stop) supplied by the
 * caller (rmain, pmain, emain of apcg_abs_update). window_t0 must be max(stop - WINDOW*H, restart), else -1. */
int apcg_detect_features_window_stats(apcg_detect_features *out,const apcg_stats *stats,const double *w,
                                      uint64_t noise_t0,uint64_t restart,uint64_t window_t0,
                                      const double *rmain,const double *pmain,double emain);
#endif
