#ifndef APCG_DETECT_FEATURES_H
#define APCG_DETECT_FEATURES_H
#include "apcg_stats.h"
#include "apcg_range_stats.h"
#include <stddef.h>
#include <stdint.h>
/* Statistics builder for an aligned, ordinary fixed window. Event windows and
 * controller refinement have not been integrated. All storage is caller-owned. */
typedef struct {
    double predicted[128],localization[256],segment[1279],gam[128],cpre[513],g[512];
    double residual[6144],work[2048];
    size_t loc_count,nJ,nwin;
    double rmain[512],pmain[512],emain;
    apcg_range_work range;
} apcg_detect_features;
int apcg_detect_features_build(apcg_detect_features *out,const apcg_stats *stats,
                               const double *w,uint64_t noise_t0);
int apcg_detect_features_window(apcg_detect_features *out,const apcg_stats *stats,
                                const double *w,uint64_t noise_t0,uint64_t restart);
#endif
