#ifndef APCG_FD_FXNLMS_H
#define APCG_FD_FXNLMS_H
#include <stddef.h>

/* Plain FD-FxNLMS (src/ffanc_norm/fd_fxnlms.py FDFxNLMS, mode 'binwise'), the reference for the FD timing run.
 * Settings of the paper evaluation: N = 2M = 1024 (FFT length), H = 128 (hop), M = 512 (controller), mu = 0.3,
 * PowerTracker smoothing 0.8, regularization_ratio 0.001. Double precision, caller-owned state, no dynamic allocation.
 * The FFT is apcg_fft64 (include/apcg_fft.h); real signals are transformed as complex sequences with zero imaginary
 * part, so the spectra are taken on bins 0..N/2 and the rest by conjugate symmetry. */
enum { APCG_FD_N = 1024, APCG_FD_H = 128, APCG_FD_M = 512, APCG_FD_BINS = 513 };

typedef struct {
    double w[APCG_FD_M];              /* applied controller (frozen within a hop) */
    double hist[APCG_FD_N];           /* last N filtered-reference samples, newest at the end, zero at the start */
    double power[APCG_FD_BINS];       /* PowerTracker EMA of |X[k]|^2 */
    double e[APCG_FD_H];              /* residual e = dhat + X w of the newest hop (before the update) */
    double xs[2 * APCG_FD_N];         /* complex work: spectrum of the reference history */
    double es[2 * APCG_FD_N];         /* complex work: spectrum of the zero-padded error, then the gradient */
    int power_init;                   /* 0 until the first update (PowerTracker P_0 = I_0) */
} fd_fxnlms_state;

/* Zeroes the state. Call apcg_fft_init() once before the first update (the FFT then needs no initialisation). */
void fd_fxnlms_init(fd_fxnlms_state *s);
/* One hop: xf (H filtered-reference samples) and dhat (H samples). Computes e = dhat + X w with the current w,
 * then performs the FD-FxNLMS update. Returns 0, or negative on a null argument or FFT failure. */
int fd_fxnlms_update(fd_fxnlms_state *s, const double *xf, const double *dhat);
const double *fd_fxnlms_weights(const fd_fxnlms_state *s);
const double *fd_fxnlms_residual(const fd_fxnlms_state *s);
size_t fd_fxnlms_size(void);
#endif
