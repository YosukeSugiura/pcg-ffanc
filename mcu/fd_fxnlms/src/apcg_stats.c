#include "apcg_stats.h"
#include "apcg_fft.h"
#include <string.h>

void apcg_stats_init(apcg_stats *s) { if (s) memset(s, 0, sizeof(*s)); }

int apcg_stats_hop(apcg_stats *s, const double *xf, const double *dh) {
    size_t i, slot;
    uint64_t start;
    double de = 0.0;
    if (!s || !xf || !dh) return -1;
    start = s->samples;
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
}
