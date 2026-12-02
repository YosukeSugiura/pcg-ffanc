#include "apcg_stats.h"
#include "apcg_fft.h"
#include "apcg_opt.h"
#include "apcg_rfft.h"
#include <string.h>

void apcg_stats_init(apcg_stats *s) { if (s) memset(s, 0, sizeof(*s)); }

#if !APCG_OPT_MEMSHARE
int apcg_stats_hop(apcg_stats *s, const double *xf, const double *dh) {
    size_t i, slot;
    uint64_t start;
    double de = 0.0;
    if (!s || !xf || !dh) return -1;
    start = s->samples;
#if APCG_OPT_RFFT
    /* real signals of length FFT in the first FFT doubles of a, b, d; half spectra replace them in place */
    memset(s->a, 0, APCG_FFT*sizeof(double)); memset(s->b, 0, APCG_FFT*sizeof(double)); memset(s->d, 0, APCG_FFT*sizeof(double));
    for (i = 0; i < APCG_H; ++i) {
        s->xf[(start+i) % APCG_HISTORY] = xf[i];
        s->dh[(start+i) % APCG_HISTORY] = dh[i];
        s->a[i] = xf[i]; s->d[i] = dh[i]; de += dh[i]*dh[i];
    }
    for (i = 0; i < APCG_M-1+APCG_H; ++i) {
        if (start+i >= APCG_M-1) s->b[i] = s->xf[(start+i-(APCG_M-1)) % APCG_HISTORY];
    }
    if (apcg_rfft64(s->a, s->a, APCG_FFT) || apcg_rfft64(s->b, s->b, APCG_FFT) ||
        apcg_rfft64(s->d, s->d, APCG_FFT)) return -1;
    /* cross-spectra with conj(b) on bins 0..FFT/2, then real inverse transforms in place */
    for (i = 0; i <= APCG_FFT/2; ++i) {
        double ar=s->a[2*i], ai=s->a[2*i+1], dr=s->d[2*i], di=s->d[2*i+1];
        double br=s->b[2*i], bi=s->b[2*i+1];
        s->a[2*i]=ar*br+ai*bi; s->a[2*i+1]=ar*bi-ai*br;
        s->d[2*i]=dr*br+di*bi; s->d[2*i+1]=dr*bi-di*br;
    }
    if (apcg_irfft64(s->a, s->a, APCG_FFT) || apcg_irfft64(s->d, s->d, APCG_FFT)) return -1;
    slot = (size_t)(s->hops % APCG_WINDOW);
    for (i = 0; i < APCG_M; ++i) {
        double nr = s->a[APCG_M-1-i], np = s->d[APCG_M-1-i];   /* real samples of the inverse transform */
        s->r[i] += nr; s->p[i] += np;
        if (s->hops >= APCG_WINDOW) { s->r[i] -= s->seg_r[slot][i]; s->p[i] -= s->seg_p[slot][i]; }
        s->seg_r[slot][i] = nr; s->seg_p[slot][i] = np;
    }
    s->e0 += de;
    if (s->hops >= APCG_WINDOW) s->e0 -= s->seg_e[slot];
    s->seg_e[slot] = de; s->hops++; s->samples += APCG_H;
    return 0;
#else
    memset(s->a, 0, sizeof(s->a)); memset(s->b, 0, sizeof(s->b)); memset(s->d, 0, sizeof(s->d));
    for (i = 0; i < APCG_H; ++i) {
        s->xf[(start+i) % APCG_HISTORY] = xf[i];
        s->dh[(start+i) % APCG_HISTORY] = dh[i];
        s->a[2*i] = xf[i]; s->d[2*i] = dh[i]; de += dh[i]*dh[i];
    }
    for (i = 0; i < APCG_M-1+APCG_H; ++i) {
        if (start+i >= APCG_M-1) s->b[2*i] = s->xf[(start+i-(APCG_M-1)) % APCG_HISTORY];
    }
    if (apcg_fft64(s->a, APCG_FFT, 0) || apcg_fft64(s->b, APCG_FFT, 0) ||
        apcg_fft64(s->d, APCG_FFT, 0)) return -1;
    for (i = 0; i < APCG_FFT; ++i) {
        double ar=s->a[2*i], ai=s->a[2*i+1], dr=s->d[2*i], di=s->d[2*i+1];
        double br=s->b[2*i], bi=s->b[2*i+1];
        s->a[2*i]=ar*br+ai*bi; s->a[2*i+1]=ar*bi-ai*br;
        s->d[2*i]=dr*br+di*bi; s->d[2*i+1]=dr*bi-di*br;
    }
    if (apcg_fft64(s->a, APCG_FFT, 1) || apcg_fft64(s->d, APCG_FFT, 1)) return -1;
    slot = (size_t)(s->hops % APCG_WINDOW);
    for (i = 0; i < APCG_M; ++i) {
        double nr = s->a[2*(APCG_M-1-i)], np = s->d[2*(APCG_M-1-i)];
        /* Python adds the newest statistics before subtracting the oldest. */
        s->r[i] += nr; s->p[i] += np;
        if (s->hops >= APCG_WINDOW) { s->r[i] -= s->seg_r[slot][i]; s->p[i] -= s->seg_p[slot][i]; }
        s->seg_r[slot][i] = nr; s->seg_p[slot][i] = np;
    }
    s->e0 += de;
    if (s->hops >= APCG_WINDOW) s->e0 -= s->seg_e[slot];
    s->seg_e[slot] = de; s->hops++; s->samples += APCG_H;
    return 0;
#endif
}
#endif

#if APCG_OPT_MEMSHARE
/* Real-transform hop of the level-3 path; a, b, d are work signals of APCG_FFT+2 doubles each (a half spectrum of length
 * APCG_FFT takes APCG_FFT+2 doubles; only the first APCG_FFT+2 entries of each are touched). Same arithmetic as the
 * APCG_OPT_RFFT branch of apcg_stats_hop, which keeps its own copy so that the level-2 object code stays byte-identical. */
static int stats_hop_rfft(apcg_stats *s, const double *xf, const double *dh, double *a, double *b, double *d) {
    size_t i, slot;
    uint64_t start = s->samples;
    double de = 0.0;
    memset(a, 0, APCG_FFT*sizeof(double)); memset(b, 0, APCG_FFT*sizeof(double)); memset(d, 0, APCG_FFT*sizeof(double));
    for (i = 0; i < APCG_H; ++i) {
        s->xf[(start+i) % APCG_HISTORY] = xf[i];
        s->dh[(start+i) % APCG_HISTORY] = dh[i];
        a[i] = xf[i]; d[i] = dh[i]; de += dh[i]*dh[i];
    }
    for (i = 0; i < APCG_M-1+APCG_H; ++i) {
        if (start+i >= APCG_M-1) b[i] = s->xf[(start+i-(APCG_M-1)) % APCG_HISTORY];
    }
    if (apcg_rfft64(a, a, APCG_FFT) || apcg_rfft64(b, b, APCG_FFT) ||
        apcg_rfft64(d, d, APCG_FFT)) return -1;
    for (i = 0; i <= APCG_FFT/2; ++i) {
        double ar=a[2*i], ai=a[2*i+1], dr=d[2*i], di=d[2*i+1];
        double br=b[2*i], bi=b[2*i+1];
        a[2*i]=ar*br+ai*bi; a[2*i+1]=ar*bi-ai*br;
        d[2*i]=dr*br+di*bi; d[2*i+1]=dr*bi-di*br;
    }
    if (apcg_irfft64(a, a, APCG_FFT) || apcg_irfft64(d, d, APCG_FFT)) return -1;
    slot = (size_t)(s->hops % APCG_WINDOW);
    for (i = 0; i < APCG_M; ++i) {
        double nr = a[APCG_M-1-i], np = d[APCG_M-1-i];
        s->r[i] += nr; s->p[i] += np;
        if (s->hops >= APCG_WINDOW) { s->r[i] -= s->seg_r[slot][i]; s->p[i] -= s->seg_p[slot][i]; }
        s->seg_r[slot][i] = nr; s->seg_p[slot][i] = np;
    }
    s->e0 += de;
    if (s->hops >= APCG_WINDOW) s->e0 -= s->seg_e[slot];
    s->seg_e[slot] = de; s->hops++; s->samples += APCG_H;
    return 0;
}

/* a, b, d are the first APCG_FFT+2 doubles of each third of ws. */
int apcg_stats_hop_ws(apcg_stats *s, const double *xf, const double *dh, double *ws) {
    if (!s || !xf || !dh || !ws) return -1;
    return stats_hop_rfft(s, xf, dh, ws, ws + APCG_FFT + 2, ws + 2*(APCG_FFT + 2));
}
#endif
