#ifndef APCG_FFT_H
#define APCG_FFT_H
#include <stddef.h>

/* Interleaved complex values: [re0, im0, ..., reN-1, imN-1].
 * Forward uses exp(-2*pi*i*k*n/N) without scaling; inverse uses the
 * positive exponent and divides by N. In-place, no dynamic allocation. */
/* Supported powers of two: 2..8192. No processing-time sin/cos.
 * Call init once before processing/threads; full/steady init do so explicitly.
 * Standalone FFT users retain lazy initialization for compatibility. */
void apcg_fft_init(void);
size_t apcg_fft_table_bytes(void);
const double *apcg_fft_rotation_1024(void);
int apcg_fft64(double *interleaved, size_t n, int inverse);
#endif
