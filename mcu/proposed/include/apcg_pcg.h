#ifndef APCG_PCG_H
#define APCG_PCG_H
#include <stddef.h>
/* Callbacks write n elements of output; they must not alias input. */
typedef void (*apcg_linear_op)(void *ctx, const double *input, double *output, size_t n);
/* Return nonzero to stop before the next iteration. */
typedef int (*apcg_pcg_stop)(void *ctx, const double *x, const double *residual, double rz, size_t n);
/* Caller owns x, b and a scratch array of at least 4*n doubles; no allocation.
 * This is a generic building block, not a complete A-PCG implementation. */
int apcg_pcg64(size_t n, const double *b, double *x, double *scratch, size_t max_iterations,
               apcg_linear_op apply, apcg_linear_op precondition, apcg_pcg_stop stop, void *ctx);
#endif
