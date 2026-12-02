#include "apcg_abs.h"
#include "apcg_fft.h"
#include "apcg_localize.h"
#include "apcg_pcg.h"
#include <math.h>
#include <string.h>

/* chi2.isf(det_fa = 1e-7, M) / M (same constant as apcg_full) */
#define APCG_ABS_THR 1.3595193572942847

static int stat_stop(void *p, const double *x, const double *res, double rz, size_t n) {
    apcg_event_solve_context *c = p; double xp = 0, xr = 0, xx = 0; size_t i;
    if (!c->stop_enabled) return 0;
    for (i = 0; i < n; i++) { xp += x[i]*c->p[i]; xr += x[i]*res[i]; xx += x[i]*x[i]; }
    return rz <= 0.1*512*fmax(c->e0 + xp - xr - c->op.ridge*xx, 0)/fmax(c->n - 512, 1);
}

/* Statistics of the main window [t0, stop). Without a restart inside the 48-hop window they are the incrementally
 * kept statistics (same update order as EPCG.r/p/e0); otherwise recomputed from the history. */
static int window_stats(apcg_abs *s, uint64_t t0) {
    const apcg_stats *h = &s->controller.stats; uint64_t stop = h->samples;
    uint64_t base = stop > (uint64_t)APCG_WINDOW*APCG_H ? stop - (uint64_t)APCG_WINDOW*APCG_H : 0;
    s->nwin = (size_t)(stop - t0);
    if (t0 == base) {
        memcpy(s->rmain, h->r, sizeof(s->rmain)); memcpy(s->pmain, h->p, sizeof(s->pmain)); s->emain = h->e0;
        return 0;
    }
    return apcg_range_stats(h, t0, stop, &s->range, s->rmain, s->pmain, &s->emain);
}

/* Window solve. refine: score refinement (all taps, 8 iterations, no stopping rule); otherwise the stationary
 * schedule of _finish_hop (grow_len 'half', k_first/k/k_steady, statistical stopping when n >= 2M). */
static int pooled_solve(apcg_abs *s, uint64_t t0, int refine) {
    apcg_event_solve_context *c = &s->solve; size_t i, n = s->nwin, meff, cap; uint64_t edge[1] = {t0}; double coef[1] = {1};
    meff = refine ? 512 : (n < 1024 ? n/2 : 512); if (!meff) meff = 1;
    cap = refine ? 8 : (n <= 768 ? 16 : (n > 3072 ? 4 : 8));
    if (apcg_operator_setup(&c->op, &s->controller.stats, s->rmain, edge, coef, 1, .001*s->rmain[0] + 1e-30, meff)) return -1;
    for (i = 0; i < 512; i++) {
        s->rhs[i] = i < meff ? -s->pmain[i] : 0; c->p[i] = s->pmain[i];
        if (i >= meff) s->controller.w[i] = 0;
    }
    c->e0 = s->emain; c->n = (double)n; c->stop_enabled = !refine && n >= 1024;
    return apcg_pcg64(512, s->rhs, s->controller.w, s->pcg_work, cap, apcg_operator_apply,
                      apcg_operator_precondition, stat_stop, c);
}

/* One-step residual of the current w on the newest hop: d_hat + X_hop w. */
static void predicted_residual(apcg_abs *s, uint64_t start) {
    const apcg_stats *h = &s->controller.stats; const double *w = s->controller.w; size_t i, k;
    for (i = 0; i < APCG_H; i++) {
        uint64_t t = start + i; double y = 0;
        for (k = 0; k < APCG_M && k <= t; k++) y += w[k]*h->xf[(t - k) % APCG_HISTORY];
        s->predicted[i] = h->dh[t % APCG_HISTORY] + y;
    }
}

void apcg_abs_init(apcg_abs *s) { apcg_fft_init(); if (s) memset(s, 0, sizeof(*s)); }

int apcg_abs_update(apcg_abs *s, const double *xf, const double *dhat) {
    uint64_t start, stop, t0, tau; double q, m0, rho; size_t its; int eligible, rc; apcg_screen_result scr;
    if (!s || !xf || !dhat) return -1;
    start = s->controller.stats.samples;
    if (apcg_steady_add(&s->controller, xf, dhat)) return -1;
    stop = s->controller.stats.samples;
    t0 = stop > 6144 ? stop - 6144 : 0; if (s->restart > t0) t0 = s->restart;
    if (s->event.active) {
        if (apcg_abs_event_add_hop(&s->event, &s->controller.stats)) return -1;
        if (t0 >= s->event.tau) s->event.active = 0;      /* pre-change data aged out of the window */
    }
    if (window_stats(s, t0)) return -1;
    /* stage 1: residual-energy screening of the newest hop under the applied controller */
    predicted_residual(s, start);
    eligible = (stop - s->restart >= 1280 && stop - s->noise_t0 >= 1280);
    if (apcg_screen_hop(&s->detector.screen, s->predicted, start, s->restart, s->noise_t0, eligible, &scr)) return -1;
    s->detected = 0; s->score = 0; s->screened = scr.passed;
    if (scr.passed) {
        int was_event = s->event.active;
        if (was_event) memcpy(s->old_w, s->controller.w, sizeof(s->old_w));
        if (pooled_solve(s, t0, 1) < 0) return -1;          /* sw_refine = 8 on the window */
        if (apcg_detect_features_window(&s->features, &s->controller.stats, s->controller.w, s->noise_t0, s->restart)) return -1;
        rho = fmax(1.0 - (double)s->features.nJ/s->features.nwin, 1e-3);
        m0 = 512.0*rho*s->features.nwin/fmax((double)s->features.nwin - 512, 1);
        if (apcg_sandwich_q_cv(&s->detector.sandwich, s->features.segment, s->features.nJ, s->features.gam,
                               s->features.cpre, s->features.g, APCG_ABS_THR*m0, 16, 1, &q, &its)) return -1;
        s->score = q;
        if (q >= APCG_ABS_THR*m0) {
            if (apcg_localize_residual(s->features.localization, s->features.loc_count, start, &tau)) return -1;
            if (was_event && s->event.tau > t0) {           /* new event inside an event: drop data before the old tau */
                s->restart = s->event.tau; t0 = s->restart;
                if (window_stats(s, t0)) return -1;
            }
            if (apcg_abs_event_start(&s->event, &s->controller.stats, t0, tau, s->rmain, s->pmain, s->emain,
                                     s->controller.w, &s->detector.screen)) return -1;
            if (was_event) memcpy(s->controller.w, s->old_w, sizeof(s->old_w));
            s->noise_t0 = tau;
            { size_t slot = s->event_count % APCG_ABS_MAX_EVENTS; s->detected_stop[slot] = stop; s->detected_tau[slot] = tau; }
            s->event_count++;
            s->detected = 1;
        } else if (was_event) memcpy(s->controller.w, s->old_w, sizeof(s->old_w));
    }
    if (s->event.active) {
        if (apcg_abs_event_solve(&s->event, &s->controller.stats, s->controller.w)) return -1;
        s->branch = 1; s->iterations = s->event.nits ? s->event.its[s->event.nits - 1] : 0;
    } else {
        rc = pooled_solve(s, t0, 0); if (rc < 0) return -1;
        s->branch = 0; s->iterations = rc;
    }
    return 0;
}
size_t apcg_abs_size(void) { return sizeof(apcg_abs); }
const double *apcg_abs_weights(const apcg_abs *s) { return s ? s->controller.w : 0; }
size_t apcg_abs_events(const apcg_abs *s) { return s ? s->event_count : 0; }
static int kept(const apcg_abs *s, size_t i) { return s && i < s->event_count && s->event_count - i <= APCG_ABS_MAX_EVENTS; }
uint64_t apcg_abs_event_stop(const apcg_abs *s, size_t i) { return kept(s, i) ? s->detected_stop[i % APCG_ABS_MAX_EVENTS] : 0; }
uint64_t apcg_abs_event_tau(const apcg_abs *s, size_t i) { return kept(s, i) ? s->detected_tau[i % APCG_ABS_MAX_EVENTS] : 0; }
int apcg_abs_branch(const apcg_abs *s) { return s ? s->branch : -1; }
