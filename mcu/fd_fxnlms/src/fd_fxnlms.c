#include "fd_fxnlms.h"
#include "apcg_fft.h"
#include <float.h>
#include <string.h>

/* Same constants as fd_mcu_replay / tools/mcu/fd_reference_replay.py. */
#define FD_MU 0.3
#define FD_SMOOTHING 0.8
#define FD_REG 1e-3

void fd_fxnlms_init(fd_fxnlms_state *s) {
    if (s) memset(s, 0, sizeof(*s));
}

const double *fd_fxnlms_weights(const fd_fxnlms_state *s) { return s ? s->w : 0; }
const double *fd_fxnlms_residual(const fd_fxnlms_state *s) { return s ? s->e : 0; }
size_t fd_fxnlms_size(void) { return sizeof(fd_fxnlms_state); }

int fd_fxnlms_update(fd_fxnlms_state *s, const double *xf, const double *dhat) {
    enum { N = APCG_FD_N, H = APCG_FD_H, M = APCG_FD_M, B = APCG_FD_BINS };
    const size_t keep = (size_t)(N - H);
    size_t i, k, bin;
    double global = 0, loading, denom[B], inst;

    if (!s || !xf || !dhat) return -1;

    /* 1. append the hop to the reference history (the newest H samples end the N-sample frame) */
    memmove(s->hist, s->hist + H, keep * sizeof(double));
    memcpy(s->hist + keep, xf, (size_t)H * sizeof(double));

    /* 2. output of the hop with the frozen coefficients: e[t] = dhat[t] + sum_k w[k] xf[t-k], xf[t < 0] = 0.
     *    Every t - k >= N - H - (M - 1) = 385 >= 0 here, so no zero test is needed. */
    for (i = 0; i < (size_t)H; i++) {
        const size_t p = keep + i;
        double y = 0;
        for (k = 0; k < (size_t)M; k++) y += s->w[k] * s->hist[p - k];
        s->e[i] = dhat[i] + y;
    }

    /* 3. spectrum of the reference frame X[k] (complex FFT with zero imaginary part) */
    for (i = 0; i < (size_t)N; i++) { s->xs[2 * i] = s->hist[i]; s->xs[2 * i + 1] = 0; }
    if (apcg_fft64(s->xs, N, 0)) return -1;

    /* 4. PowerTracker: first update P = |X|^2, then P = a P + (1 - a) |X|^2 on bins 0..N/2 */
    for (bin = 0; bin < (size_t)B; bin++) {
        inst = s->xs[2 * bin] * s->xs[2 * bin] + s->xs[2 * bin + 1] * s->xs[2 * bin + 1];
        s->power[bin] = s->power_init ? FD_SMOOTHING * s->power[bin] + (1.0 - FD_SMOOTHING) * inst : inst;
    }
    s->power_init = 1;

    /* 5. binwise denominator: P[k] + reg * mean(P) + eps * max(mean(P), 1) */
    for (bin = 0; bin < (size_t)B; bin++) global += s->power[bin];
    global /= (double)B;
    loading = FD_REG * global + DBL_EPSILON * (global > 1.0 ? global : 1.0);
    for (bin = 0; bin < (size_t)B; bin++) denom[bin] = s->power[bin] + loading;

    /* 6. spectrum of the zero-padded error frame: e occupies the last H samples of the N-point frame */
    for (i = 0; i < (size_t)N; i++) { s->es[2 * i] = 0; s->es[2 * i + 1] = 0; }
    for (i = 0; i < (size_t)H; i++) s->es[2 * (keep + i)] = s->e[i];
    if (apcg_fft64(s->es, N, 0)) return -1;

    /* 7. G[k] = conj(X[k]) E[k] / denom[k] on bins 0..N/2 (in place over E), conjugate symmetry above N/2 */
    for (bin = 0; bin < (size_t)B; bin++) {
        const double xr = s->xs[2 * bin], xi = s->xs[2 * bin + 1];
        const double er = s->es[2 * bin], ei = s->es[2 * bin + 1];
        s->es[2 * bin] = (xr * er + xi * ei) / denom[bin];
        s->es[2 * bin + 1] = (xr * ei - xi * er) / denom[bin];
    }
    for (bin = (size_t)B; bin < (size_t)N; bin++) {
        s->es[2 * bin] = s->es[2 * (N - bin)];
        s->es[2 * bin + 1] = -s->es[2 * (N - bin) + 1];
    }

    /* 8. gradient = first M samples of the inverse FFT (real part; the 1/N factor is in apcg_fft64) */
    if (apcg_fft64(s->es, N, 1)) return -1;

    /* 9. w <- w - mu * gradient */
    for (k = 0; k < (size_t)M; k++) s->w[k] -= FD_MU * s->es[2 * k];
    return 0;
}
