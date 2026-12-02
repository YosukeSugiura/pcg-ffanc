#ifndef APCG_LOCALIZE_H
#define APCG_LOCALIZE_H
#include <stddef.h>
#include <stdint.h>
/* Given residual samples [max(0,start-H),start+H), return the same
 * grid-constrained maximum-likelihood sample location as _localize with
 * H=128, loc_step=12, and loc_wide=false. No dynamic allocation. */
int apcg_localize_residual(const double *residual, size_t count,
                           uint64_t start, uint64_t *tau);
#endif
