#include "apcg_abs.h"
#include "apcg_fft.h"
#include "apcg_localize.h"
#include "apcg_pcg.h"
#include "apcg_prof.h"
#include "apcg_opt.h"
#include "apcg_place.h"
#if APCG_OPT_RFFT
#include "apcg_rfft.h"
#endif
#include <math.h>
#include <stddef.h>
#include <string.h>

/* chi2.isf(det_fa = 1e-7, M) / M (same constant as apcg_full) */
#define APCG_ABS_THR 1.3595193572942847

/* Storage of the ABS state (members in apcg_abs.h), chosen by the level. Levels 0..2 (no APCG_OPT_MEMSHARE) use the
 * state's own members. APCG_OPT_MEMSHARE (level 3) uses the phase arena AR(s); with APCG_PLACE_ONCHIP the OCRAM buffers
 * that the state points to (bound by apcg_abs_update) replace the members. The macros name the member of the chosen
 * storage. They stay macros, not inline functions: an inline accessor changed the register allocation of the level-0
 * code (default HEX, see OPT3_CHECK.md Refactoring), so the object code would not stay identical.
 * PC(s): per-call outputs (the state itself without APCG_PLACE_ONCHIP); AR(s): the phase arena. */
#if APCG_PLACE_ONCHIP
#define PC(s) ((s)->pc)
#else
#define PC(s) (s)
#endif
#if APCG_OPT_MEMSHARE
#if APCG_PLACE_ONCHIP
#define AR(s) ((s)->arp)
#else
#define AR(s) (&(s)->ar)
#endif
#if APCG_PLACE_ONCHIP
#define SCREEN(s) ((s)->scr)
#define EVT(s) ((s)->evt)
#define DSTOP(s) ((s)->det_stop)
#define DTAU(s) ((s)->det_tau)
#else
#define SCREEN(s) (&(s)->screen)
#define EVT(s) (&(s)->event)
#define DSTOP(s) ((s)->detected_stop)
#define DTAU(s) ((s)->detected_tau)
#endif
#define SANDWICH(s) (&AR(s)->sandwich)
#define WIN_RANGE(s) (&AR(s)->range)
#define POOL_SOLVE(s) (&AR(s)->pooled.solve)
#define POOL_RHS(s) (AR(s)->pooled.rhs)
#define POOL_PCG(s) (AR(s)->pooled.pcg)
#define EV_START_SC(s) &AR(s)->ev_start,
#define EV_SOLVE_SC(s) &AR(s)->ev_solve,
#define STATS_ADD(s, xf, dhat) apcg_stats_hop_ws(&(s)->controller.stats, xf, dhat, AR(s)->stats)
#else
#define SCREEN(s) (&(s)->detector.screen)
#define EVT(s) (&(s)->event)
#define DSTOP(s) ((s)->detected_stop)
#define DTAU(s) ((s)->detected_tau)
#define SANDWICH(s) (&(s)->detector.sandwich)
#define WIN_RANGE(s) (&(s)->range)
#define POOL_SOLVE(s) (&(s)->solve)
#define POOL_RHS(s) ((s)->rhs)
#define POOL_PCG(s) ((s)->pcg_work)
#define EV_START_SC(s)
#define EV_SOLVE_SC(s)
#define STATS_ADD(s, xf, dhat) apcg_steady_add(&(s)->controller, xf, dhat)
#endif

static int stat_stop(void *p, const double *x, const double *res, double rz, size_t n) {
    apcg_event_solve_context *c = p; double xp = 0, xr = 0, xx = 0; size_t i; int stop = 0;
    uint32_t t_stop = APCG_PROF_NOW();
    if (!c->stop_enabled) { APCG_PROF_ADD(APCG_P_PCG_STOP, t_stop); return 0; }
    for (i = 0; i < n; i++) { xp += x[i]*c->p[i]; xr += x[i]*res[i]; xx += x[i]*x[i]; }
    stop = rz <= 0.1*512*fmax(c->e0 + xp - xr - c->op.ridge*xx, 0)/fmax(c->n - 512, 1);
    APCG_PROF_ADD(APCG_P_PCG_STOP, t_stop);
    return stop;
}

/* Statistics of the main window [t0, stop). Without a restart inside the 48-hop window they are the incrementally
 * kept statistics (same update order as EPCG.r/p/e0); otherwise recomputed from the history. */
static int window_stats(apcg_abs *s, uint64_t t0) {
    const apcg_stats *h = &s->controller.stats; uint64_t stop = h->samples;
    uint64_t base = stop > (uint64_t)APCG_WINDOW*APCG_H ? stop - (uint64_t)APCG_WINDOW*APCG_H : 0;
    PC(s)->nwin = (size_t)(stop - t0);
    if (t0 == base) {
        memcpy(PC(s)->rmain, h->r, sizeof(PC(s)->rmain)); memcpy(PC(s)->pmain, h->p, sizeof(PC(s)->pmain)); PC(s)->emain = h->e0;
        return 0;
    }
    return apcg_range_stats(h, t0, stop, WIN_RANGE(s), PC(s)->rmain, PC(s)->pmain, &PC(s)->emain);
}

/* Window solve. refine: score refinement (all taps, 8 iterations, no stopping rule); otherwise the stationary
 * schedule of _finish_hop (grow_len 'half', k_first/k/k_steady, statistical stopping when n >= 2M). */
static int pooled_solve(apcg_abs *s, uint64_t t0, int refine) {
    apcg_event_solve_context *c = POOL_SOLVE(s); size_t i, n = PC(s)->nwin, meff, cap; uint64_t edge[1] = {t0}; double coef[1] = {1};
    meff = refine ? 512 : (n < 1024 ? n/2 : 512); if (!meff) meff = 1;
    cap = refine ? 8 : (n <= 768 ? 16 : (n > 3072 ? 4 : 8));
#if APCG_OPT_MEMSHARE
    /* The refine solve of a screened frame and the stationary solve of the same call share r, edge and history. The
     * arena (which holds the operator) is overwritten by the phases in between, so the refine solve keeps its spectra in
     * s->pool_spec, and the stationary solve restores them when (stop, t0) match. Only screened frames fill it. */
    if (!refine && s->pool_spec.valid && s->pool_spec.stop == s->controller.stats.samples && s->pool_spec.t0 == t0) {
        c->op.history = &s->controller.stats; c->op.edge_count = 1; c->op.coefficients[0] = coef[0];
        memcpy(c->op.cf, s->pool_spec.cf, sizeof(c->op.cf)); memcpy(c->op.edges[0], s->pool_spec.e0, sizeof(c->op.edges[0]));
        memcpy(c->op.end, s->pool_spec.end, sizeof(c->op.end));
        if (apcg_operator_setup_pre(&c->op, .001*PC(s)->rmain[0] + 1e-30, meff, 0)) return -1;
        apcg_operator_prepare(&c->op);
    } else {
        if (apcg_operator_setup(&c->op, &s->controller.stats, PC(s)->rmain, edge, coef, 1, .001*PC(s)->rmain[0] + 1e-30, meff)) return -1;
        if (refine) {
            memcpy(s->pool_spec.cf, c->op.cf, sizeof(c->op.cf)); memcpy(s->pool_spec.e0, c->op.edges[0], sizeof(c->op.edges[0]));
            memcpy(s->pool_spec.end, c->op.end, sizeof(c->op.end));
            s->pool_spec.stop = s->controller.stats.samples; s->pool_spec.t0 = t0; s->pool_spec.valid = 1;
        }
    }
#elif APCG_OPT_EVSHARE
    /* the refine and the stationary solve of one frame share r, edge and history: spectra computed once per (stop, t0) */
    if (!s->spec_valid || s->spec_stop != s->controller.stats.samples || s->spec_t0 != t0) {
        if (apcg_operator_setup_spectra(&c->op, &s->controller.stats, PC(s)->rmain, edge, coef, 1)) return -1;
        s->spec_valid = 1; s->spec_stop = s->controller.stats.samples; s->spec_t0 = t0;
    }
    if (apcg_operator_setup_pre(&c->op, .001*PC(s)->rmain[0] + 1e-30, meff, 0)) return -1;
    apcg_operator_prepare(&c->op);
#else
    if (apcg_operator_setup(&c->op, &s->controller.stats, PC(s)->rmain, edge, coef, 1, .001*PC(s)->rmain[0] + 1e-30, meff)) return -1;
#endif
    for (i = 0; i < 512; i++) {
        POOL_RHS(s)[i] = i < meff ? -PC(s)->pmain[i] : 0; c->p[i] = PC(s)->pmain[i];
        if (i >= meff) s->controller.w[i] = 0;
    }
    c->e0 = PC(s)->emain; c->n = (double)n; c->stop_enabled = !refine && n >= 1024;
    return apcg_pcg64(512, POOL_RHS(s), s->controller.w, POOL_PCG(s), cap, apcg_operator_apply,
                      apcg_operator_precondition, stat_stop, c);
}

/* One-step residual of the current w on the newest hop: d_hat + X_hop w. */
static void predicted_residual(apcg_abs *s, uint64_t start) {
    const apcg_stats *h = &s->controller.stats; const double *w = s->controller.w; size_t i, k;
    uint32_t t_pred = APCG_PROF_NOW();
#if APCG_OPT >= 1
    {
        /* Linear copy of xf[tb .. start+H) with tb = max(0, start-(M-1)); x[-k] is xf[t-k] for the time t.
         * The copy uses pcg_work, which apcg_pcg64 writes before it reads and which carries nothing between hops. */
        uint64_t tb = start >= APCG_M-1 ? start-(APCG_M-1) : 0;
        size_t m, n = (size_t)(start + APCG_H - tb);
        double *lin = POOL_PCG(s);
        for (m = 0; m < n; m++) lin[m] = h->xf[(tb + m) % APCG_HISTORY];
        for (i = 0; i < APCG_H; i++) {
            uint64_t t = start + i; double y = 0;
            size_t kmax = t < APCG_M ? (size_t)t + 1 : APCG_M;   /* same terms as k < M && k <= t */
            const double *x = lin + (size_t)(t - tb);
            for (k = 0; k < kmax; k++) y += w[k]*x[-(ptrdiff_t)k];
            PC(s)->predicted[i] = h->dh[t % APCG_HISTORY] + y;
        }
    }
#else
    for (i = 0; i < APCG_H; i++) {
        uint64_t t = start + i; double y = 0;
        for (k = 0; k < APCG_M && k <= t; k++) y += w[k]*h->xf[(t - k) % APCG_HISTORY];
        PC(s)->predicted[i] = h->dh[t % APCG_HISTORY] + y;
    }
#endif
    APCG_PROF_ADD(APCG_P_PRED, t_pred);
}

#if APCG_OPT_MEMSHARE && APCG_PLACE_ONCHIP
/* One arena and one per-call block for all states: calls do not overlap, and bind() sets the pointers at every call.
 * Placement (MCU, onchip.ld.inc): arena in OCRAM, per-call block and w in DTCM, the xf/dh history in OCRAM (the largest
 * persistent piece that fits next to the arena; the screen and event state follow below, the pooled spectra cache stays in
 * SDRAM). The history and w are persistent for one state: apcg_abs_init clears them, and the replay uses one state at
 * a time. */
static APCG_OCRAM_DATA apcg_abs_arena abs_arena_ocram;
static APCG_DTCM_DATA apcg_abs_percall abs_percall_dtcm;
static APCG_DTCM_DATA double abs_w_dtcm[APCG_M];
static APCG_OCRAM_DATA struct { double xf[APCG_HISTORY], dh[APCG_HISTORY]; } abs_hist_ocram;
/* persistent state moved from SDRAM (item 13): screen history, event state and the detection ring (the pooled spectra
 * cache does not fit next to them with the 4 KB margin, and stays in SDRAM) */
static APCG_OCRAM_DATA apcg_screen abs_screen_ocram;
static APCG_OCRAM_DATA apcg_abs_event abs_event_ocram;
static APCG_OCRAM_DATA struct { uint64_t stop[APCG_ABS_MAX_EVENTS], tau[APCG_ABS_MAX_EVENTS]; } abs_ring_ocram;
#endif

/* APCG_OPT_MEMSHARE: the feature builder's work pointers refer to the arena (set per call, so the state may be copied). */
static void bind(apcg_abs *s) {
#if APCG_OPT_MEMSHARE
#if APCG_PLACE_ONCHIP
    s->arp = &abs_arena_ocram; s->pc = &abs_percall_dtcm;
    s->controller.w = abs_w_dtcm;
    s->controller.stats.xf = abs_hist_ocram.xf; s->controller.stats.dh = abs_hist_ocram.dh;
    s->scr = &abs_screen_ocram; s->evt = &abs_event_ocram;
    s->det_stop = abs_ring_ocram.stop; s->det_tau = abs_ring_ocram.tau;
#endif
    s->features.residual = AR(s)->features.residual; s->features.work = AR(s)->features.work;
    s->features.range = &AR(s)->features.range;
#else
    (void)s;
#endif
}

#if APCG_OPT_RFFT
static int abs_rfft_failed;   /* apcg_rfft_init failed: apcg_abs_update returns -1 */
#endif

void apcg_abs_init(apcg_abs *s) {
    apcg_fft_init();
#if APCG_OPT_RFFT
    abs_rfft_failed = apcg_rfft_init() != 0;
#endif
#if APCG_PLACE_ONCHIP
    memset(&abs_arena_ocram, 0, sizeof(abs_arena_ocram)); memset(&abs_percall_dtcm, 0, sizeof(abs_percall_dtcm));
    memset(abs_w_dtcm, 0, sizeof(abs_w_dtcm)); memset(&abs_hist_ocram, 0, sizeof(abs_hist_ocram));
    memset(&abs_screen_ocram, 0, sizeof(abs_screen_ocram)); memset(&abs_event_ocram, 0, sizeof(abs_event_ocram));
    memset(&abs_ring_ocram, 0, sizeof(abs_ring_ocram));
#endif
    if (s) { memset(s, 0, sizeof(*s)); bind(s); }
}

int apcg_abs_update(apcg_abs *s, const double *xf, const double *dhat) {
    uint64_t start, stop, t0, tau; double q, m0, rho; size_t its; int eligible, rc; apcg_screen_result scr;
    uint32_t t_sec;
    if (!s || !xf || !dhat) return -1;
#if APCG_OPT_RFFT
    if (abs_rfft_failed) return -1;
#endif
    bind(s);
    start = s->controller.stats.samples;
    t_sec = APCG_PROF_NOW();
    if (STATS_ADD(s, xf, dhat)) return -1;
    APCG_PROF_ADD(APCG_P_STATS, t_sec);
    stop = s->controller.stats.samples;
    t0 = stop > 6144 ? stop - 6144 : 0; if (s->restart > t0) t0 = s->restart;
    if (EVT(s)->active) {
        t_sec = APCG_PROF_NOW();
        if (apcg_abs_event_add_hop(EVT(s), &s->controller.stats)) return -1;
        APCG_PROF_ADD(APCG_P_EVENT_ADD, t_sec);
        if (t0 >= EVT(s)->tau) EVT(s)->active = 0;      /* pre-change data aged out of the window */
    }
    t_sec = APCG_PROF_NOW();
    if (window_stats(s, t0)) return -1;
    APCG_PROF_ADD(APCG_P_WINSTATS, t_sec);
    /* stage 1: residual-energy screening of the newest hop under the applied controller */
    predicted_residual(s, start);
    eligible = (stop - s->restart >= 1280 && stop - s->noise_t0 >= 1280);
    t_sec = APCG_PROF_NOW();
    if (apcg_screen_hop(SCREEN(s), PC(s)->predicted, start, s->restart, s->noise_t0, eligible, &scr)) return -1;
    APCG_PROF_ADD(APCG_P_SCREEN, t_sec);
    s->detected = 0; s->score = 0; s->screened = scr.passed;
    if (scr.passed) {
        int was_event = EVT(s)->active;
        if (was_event) memcpy(PC(s)->old_w, s->controller.w, sizeof(PC(s)->old_w));
        t_sec = APCG_PROF_NOW();
        if (pooled_solve(s, t0, 1) < 0) return -1;          /* sw_refine = 8 on the window */
        APCG_PROF_ADD(APCG_P_REFINE, t_sec);
        t_sec = APCG_PROF_NOW();
#if APCG_OPT_WINREUSE
        /* the statistics of [t0, stop) are those of window_stats(s, t0) above: same window, not recomputed */
        if (apcg_detect_features_window_stats(&s->features, &s->controller.stats, s->controller.w, s->noise_t0,
                                              s->restart, t0, PC(s)->rmain, PC(s)->pmain, PC(s)->emain)) return -1;
#else
        if (apcg_detect_features_window(&s->features, &s->controller.stats, s->controller.w, s->noise_t0, s->restart)) return -1;
#endif
        APCG_PROF_ADD(APCG_P_FEATURES, t_sec);
        rho = fmax(1.0 - (double)s->features.nJ/s->features.nwin, 1e-3);
        m0 = 512.0*rho*s->features.nwin/fmax((double)s->features.nwin - 512, 1);
        t_sec = APCG_PROF_NOW();
        if (apcg_sandwich_q_cv(SANDWICH(s), s->features.segment, s->features.nJ, s->features.gam,
                               s->features.cpre, s->features.g, APCG_ABS_THR*m0, 16, 1, &q, &its)) return -1;
        APCG_PROF_ADD(APCG_P_SANDWICH, t_sec);
        s->score = q;
        if (q >= APCG_ABS_THR*m0) {
            t_sec = APCG_PROF_NOW();
            if (apcg_localize_residual(s->features.localization, s->features.loc_count, start, &tau)) return -1;
            if (was_event && EVT(s)->tau > t0) {           /* new event inside an event: drop data before the old tau */
                s->restart = EVT(s)->tau; t0 = s->restart;
                if (window_stats(s, t0)) return -1;
            }
            if (apcg_abs_event_start(EVT(s), EV_START_SC(s) &s->controller.stats, t0, tau, PC(s)->rmain, PC(s)->pmain, PC(s)->emain,
                                     s->controller.w, SCREEN(s))) return -1;
            APCG_PROF_ADD(APCG_P_LOC_START, t_sec);
            if (was_event) memcpy(s->controller.w, PC(s)->old_w, sizeof(PC(s)->old_w));
            s->noise_t0 = tau;
            { size_t slot = s->event_count % APCG_ABS_MAX_EVENTS; DSTOP(s)[slot] = stop; DTAU(s)[slot] = tau; }
            s->event_count++;
            s->detected = 1;
        } else if (was_event) memcpy(s->controller.w, PC(s)->old_w, sizeof(PC(s)->old_w));
    }
    if (EVT(s)->active) {
        t_sec = APCG_PROF_NOW();
        if (apcg_abs_event_solve(EVT(s), EV_SOLVE_SC(s) &s->controller.stats, s->controller.w)) return -1;
        APCG_PROF_ADD(APCG_P_EVENT_SOLVE, t_sec);
        s->branch = 1; s->iterations = EVT(s)->nits ? EVT(s)->its[EVT(s)->nits - 1] : 0;
    } else {
        t_sec = APCG_PROF_NOW();
        rc = pooled_solve(s, t0, 0); if (rc < 0) return -1;
        APCG_PROF_ADD(APCG_P_POOLED, t_sec);
        s->branch = 0; s->iterations = rc;
    }
    return 0;
}
size_t apcg_abs_size(void) { return sizeof(apcg_abs); }
const double *apcg_abs_weights(const apcg_abs *s) { return s ? s->controller.w : 0; }
size_t apcg_abs_events(const apcg_abs *s) { return s ? s->event_count : 0; }
static int kept(const apcg_abs *s, size_t i) { return s && i < s->event_count && s->event_count - i <= APCG_ABS_MAX_EVENTS; }
uint64_t apcg_abs_event_stop(const apcg_abs *s, size_t i) { return kept(s, i) ? DSTOP(s)[i % APCG_ABS_MAX_EVENTS] : 0; }
uint64_t apcg_abs_event_tau(const apcg_abs *s, size_t i) { return kept(s, i) ? DTAU(s)[i % APCG_ABS_MAX_EVENTS] : 0; }
int apcg_abs_branch(const apcg_abs *s) { return s ? s->branch : -1; }
