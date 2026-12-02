#ifndef APCG_DETECTION_H
#define APCG_DETECTION_H
#include "apcg_screen.h"
#include "apcg_sandwich.h"
#include <stddef.h>
#include <stdint.h>
/* Partial detector: caller supplies statistics, residuals, refined controller,
 * window boundaries and resets. This is not a standalone EPCG update. */
typedef struct { apcg_screen screen; apcg_sandwich sandwich; } apcg_detection;
typedef struct {
    apcg_screen_result screen;
    double score, score_threshold;
    size_t sandwich_iterations;
    uint64_t tau;
    int evaluated, detected;
} apcg_detection_result;
void apcg_detection_init(apcg_detection *state);
int apcg_detection_hop(apcg_detection *state,const double *predicted,
    uint64_t start,uint64_t restart,uint64_t noise_t0,size_t nwin,size_t nJ,
    const double *segment,const double *gam,const double *cpre,const double *g,
    const double *loc_residual,size_t loc_count,apcg_detection_result *result);
#endif
