#ifndef APCG_RFFT_H
#define APCG_RFFT_H
#include <stddef.h>

/* In-place use is allowed: x_real and X_half may be the same array (the input is copied first). Half spectra of
 * length n are stored in the first n+2 doubles of a buffer.
 * Real transforms (APCG_OPT_RFFT). A real signal of length n (power of two, 32..8192) has the half spectrum
 * X[0..n/2] as interleaved complex values: n/2+1 pairs, so X_half holds n+2 doubles. The DC and Nyquist bins
 * have zero imaginary part. Forward: X[k] = sum_t x[t] exp(-2*pi*i*k*t/n), no scaling (same as apcg_fft64).
 * Inverse: divides by n, so apcg_irfft64(apcg_rfft64(x)) = x. Lengths 32..4096 use CMSIS-DSP arm_rfft_fast_f64;
 * length 8192 uses arm_cfft_f64 of length 4096 with the split step of this file. Work buffers are static;
 * not thread-safe (same as apcg_fft64). No dynamic allocation. */
int apcg_rfft_init(void);   /* 0, or -1 if a CMSIS instance failed (see apcg_rfft64) */
int apcg_rfft64(const double *x_real, double *X_half, size_t n);
int apcg_irfft64(const double *X_half, double *x_real, size_t n);
#endif
