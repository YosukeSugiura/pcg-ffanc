#include "apcg_event_abs.h"
#include "apcg_event_math.h"
#include "apcg_pcg.h"
#include "apcg_prof.h"
#include "apcg_evshare_event.h"
#include <math.h>
#include <string.h>

/* The scratch of the event: without APCG_OPT_MEMSHARE it is the event itself; with it, the phase struct of the ABS
 * arena passed as sc (start or solve). Each entry point binds it to the local wk, so the bodies are the same code. */
#if APCG_OPT_MEMSHARE
#define EV_START_SC , apcg_abs_event_start_work *sc
#define EV_SOLVE_SC , apcg_abs_event_solve_work *sc
#else
#define EV_START_SC
#define EV_SOLVE_SC
#endif

static const size_t grid[4] = {64, 128, 256, 512};   /* ns_grid None -> (M/8, M/4, M/2, M) */

static double dot(const double *a, const double *b) { size_t i; double s = 0; for (i = 0; i < 512; i++) s += a[i]*b[i]; return s; }

/* _stat_stop with cg_stat_exactJ: rz <= tol M max(e0 + x.p - x.res - ridge x.x, 0) / max(n - M, 1) */
static int abs_stop(void *ptr, const double *x, const double *res, double rz, size_t n) {
    apcg_event_solve_context *c = ptr; double xp = 0, xr = 0, xx = 0; size_t i; int stop = 0;
    uint32_t t_stop = APCG_PROF_NOW();
    if (!c->stop_enabled) { APCG_PROF_ADD(APCG_P_PCG_STOP, t_stop); return 0; }
    for (i = 0; i < n; i++) { xp += x[i]*c->p[i]; xr += x[i]*res[i]; xx += x[i]*x[i]; }
    stop = rz <= 0.1*512*fmax(c->e0 + xp - xr - c->op.ridge*xx, 0.0)/fmax(c->n - 512, 1.0);
    APCG_PROF_ADD(APCG_P_PCG_STOP, t_stop);
    return stop;
}
#if APCG_OPT_MEMSHARE
static int solve(const double *rhs, double *scratch, apcg_event_solve_context *c, double *x, size_t cap) {
    return apcg_pcg64(512, rhs, x, scratch, cap, apcg_operator_apply, apcg_operator_precondition, abs_stop, c);
}
#define SOLVE(ev, x, cap) solve(wk->rhs, wk->scratch, &wk->solve, x, cap)   /* wk: the caller's scratch */
#else
static int solve(apcg_abs_event *ev, double *x, size_t cap) {
    return apcg_pcg64(512, ev->rhs, x, ev->scratch, cap, apcg_operator_apply, apcg_operator_precondition,
                      abs_stop, &ev->solve);
}
#define SOLVE(ev, x, cap) solve(ev, x, cap)
#endif

size_t apcg_abs_orders(size_t mtop, size_t *out) {
    size_t j, n = 0, prev = 0;
    if (!out || !mtop || mtop > 512) return 0;
    for (j = 0; j < 4; j++)
        if (grid[j] + APCG_ABS_DMIN <= mtop && grid[j] - prev >= APCG_ABS_DMIN) { out[n++] = grid[j]; prev = grid[j]; }
    out[n++] = mtop;
    return n;
}
size_t apcg_abs_cap(size_t nB) {
    /* k_first if nB <= min(k_first_hops H, M + H) else (k if nB <= k_hops H else max(k_steady, 2)) */
    return nB <= 640 ? 16 : (nB <= 3072 ? 8 : 4);
}
void apcg_abs_event_init(apcg_abs_event *ev) { if (ev) memset(ev, 0, sizeof(*ev)); }

#if APCG_OPT_EVSHARE_EVENT
/* Operator of a solve on the spectra of src (same r, edges and history: cf, edges and end are copied, not
 * recomputed); pre from (meff, ridge): base512 = pre of src for meff 512 (its ridge is 0), NULL otherwise. */
static int setup_shared(apcg_operator *dst, const apcg_operator *src, double ridge, size_t meff, const double *base512) {
    apcg_operator_copy_spectra(dst, src);
    if (apcg_operator_setup_pre(dst, ridge, meff, base512)) return -1;
    apcg_operator_prepare(dst);
    return 0;
}
#endif

int apcg_abs_event_start(apcg_abs_event *ev EV_START_SC, const apcg_stats *h, uint64_t t0, uint64_t tau,
                         const double *rmain, const double *pmain, double emain,
                         const double *w, const apcg_screen *screen) {
#if APCG_OPT_MEMSHARE
    apcg_abs_event_start_work *wk = sc;
#else
    apcg_abs_event *wk = ev;
#endif
    size_t i, n = 0; double mean = 0; uint64_t edge[3]; const double coeff[3] = {1, -1, 1};
    if (!ev || !h || !rmain || !pmain || !w || !screen || t0 > tau || tau >= h->samples) return -1;
    apcg_abs_event_init(ev);
    ev->tau = tau; ev->nA0 = (size_t)(tau - t0);
    if (apcg_range_stats(h, tau, h->samples, &wk->range, ev->rB, ev->pB, &ev->eB)) return -1;
    /* pre-change in-sample level from the one-step residuals of hops ending at or before tau */
    for (i = 0; i < screen->count; i++) if (screen->start[i] + 128 <= tau) { mean += screen->energy[i]; n++; }
    if (n) mean /= (double)n; else mean = fmax(emain/fmax((double)(h->samples - t0), 1), 1e-300);
    ev->sA2 = mean/(1.0 + 512.0/fmax((double)ev->nA0 - 512.0, 1.0));
    memcpy(ev->w0, w, sizeof(ev->w0));
    if (ev->nA0) {
        /* w_A: LS solution of A = [t0, tau), G_A = Circ(r_A) + Z(t0) - Z(tau) (+ Z(stop) cancels the stop edge) */
        for (i = 0; i < 512; i++) { wk->rA[i] = rmain[i] - ev->rB[i]; wk->pA[i] = pmain[i] - ev->pB[i]; wk->rhs[i] = -wk->pA[i]; }
        edge[0] = t0; edge[1] = tau; edge[2] = h->samples;
        if (apcg_operator_setup(&wk->solve.op, h, wk->rA, edge, coeff, 3, .001*wk->rA[0] + 1e-30, 512)) return -1;
        wk->solve.stop_enabled = 0;
        ev->start_iterations = SOLVE(ev, ev->w0, 16);
        if (ev->start_iterations < 0) return -1;
    }
    ev->active = 1;
    return 0;
}

int apcg_abs_event_add_hop(apcg_abs_event *ev, const apcg_stats *h) {
    size_t i, slot;
    if (!ev || !h || !h->hops) return -1;
    slot = (size_t)((h->hops - 1) % APCG_WINDOW);
    for (i = 0; i < 512; i++) { ev->rB[i] += h->seg_r[slot][i]; ev->pB[i] += h->seg_p[slot][i]; }
    ev->eB += h->seg_e[slot];
    return 0;
}

static double *slot_of(apcg_abs_event *ev, size_t m, int **valid) {
    size_t k = m == 64 ? 0 : (m == 128 ? 1 : 2);
    *valid = &ev->has_grid[k]; return ev->grid[k];
}

int apcg_abs_event_solve(apcg_abs_event *ev EV_SOLVE_SC, const apcg_stats *h, double *w) {
#if APCG_OPT_MEMSHARE
    apcg_abs_event_solve_work *wk = sc;
#else
    apcg_abs_event *wk = ev;
#endif
    const double one[1] = {1}; uint64_t edge[1]; size_t i, j, nB, mtop, cap; double rid, e_r0;
    static const double zeros[512];
    if (!ev || !ev->active || !h || !w || h->samples <= ev->tau) return -1;
    nB = (size_t)(h->samples - ev->tau); edge[0] = ev->tau;
#if APCG_OPT_EVSHARE_EVENT
    /* gb is never preconditioned: its pre is the window preconditioner without ridge, shared by the solves below */
    if (apcg_operator_setup_spectra(&wk->gb, h, ev->rB, edge, one, 1)) return -1;
    if (apcg_operator_setup_pre(&wk->gb, 0, 512, 0)) return -1;
#else
    if (apcg_operator_setup(&wk->gb, h, ev->rB, edge, one, 1, 0, 512)) return -1;
#endif
    apcg_operator_apply(&wk->gb, ev->w0, wk->gbw0, 512);
    for (i = 0; i < 512; i++) wk->g0[i] = ev->pB[i] + wk->gbw0[i];         /* X_B^T (d_B + X_B w0) */
    e_r0 = ev->eB + 2.0*dot(ev->w0, ev->pB) + dot(ev->w0, wk->gbw0);
    rid = .001*ev->rB[0] + 1e-30;
    mtop = nB/2 < 512 ? nB/2 : 512;
    ev->nords = apcg_abs_orders(mtop, ev->orders);
    if (!ev->nords) return -1;
    cap = apcg_abs_cap(nB); ev->nits = 0;
    for (j = 0; j < ev->nords; j++) {
        size_t m = ev->orders[j]; int top = j + 1 == ev->nords, *valid = 0; const double *x0 = 0; double *store;
        if (top) { store = ev->top; valid = &ev->has_top; }
        else store = slot_of(ev, m, &valid);
        if (top || m != ev->mtop_prev) x0 = *valid ? store : 0;
        else x0 = ev->has_top ? ev->top : 0;
        if (!x0) x0 = j ? wk->sol[j-1] : (ev->has_top ? ev->top : zeros);
        memcpy(wk->sol[j], x0, sizeof(wk->sol[j]));
        for (i = m; i < 512; i++) wk->sol[j][i] = 0;
#if APCG_OPT_EVSHARE_EVENT
        if (setup_shared(&wk->solve.op, &wk->gb, rid, m, m == 512 ? wk->gb.pre : 0)) return -1;
#else
        if (apcg_operator_setup(&wk->solve.op, h, ev->rB, edge, one, 1, rid, m)) return -1;
#endif
        for (i = 0; i < 512; i++) { wk->rhs[i] = i < m ? -wk->g0[i] : 0; wk->solve.p[i] = wk->g0[i]; }
        wk->solve.e0 = e_r0; wk->solve.n = (double)nB; wk->solve.stop_enabled = m >= 512 && nB >= 1024;
        ev->its[ev->nits] = SOLVE(ev, wk->sol[j], cap);
        if (ev->its[ev->nits++] < 0) return -1;
        memcpy(store, wk->sol[j], sizeof(wk->sol[j])); *valid = 1;
    }
    /* ns_var = 'B': residual level of the full-order LS of B once n_B > M + H, else the pre-change level */
    if (nB > 640) {
        const double *last = wk->sol[ev->nords - 1];
        if (mtop >= 512) { for (i = 0; i < 512; i++) ev->wbf[i] = ev->w0[i] + last[i]; }
        else {
            if (!ev->has_wbf) for (i = 0; i < 512; i++) ev->wbf[i] = ev->w0[i] + last[i];
#if APCG_OPT_EVSHARE_EVENT
            if (setup_shared(&wk->solve.op, &wk->gb, rid, 512, wk->gb.pre)) return -1;
#else
            if (apcg_operator_setup(&wk->solve.op, h, ev->rB, edge, one, 1, rid, 512)) return -1;
#endif
            for (i = 0; i < 512; i++) { wk->rhs[i] = -ev->pB[i]; wk->solve.p[i] = ev->pB[i]; }
            wk->solve.e0 = ev->eB; wk->solve.n = (double)nB; wk->solve.stop_enabled = nB >= 1024;
            ev->its[ev->nits] = SOLVE(ev, ev->wbf, 64);
            if (ev->its[ev->nits++] < 0) return -1;
        }
        ev->has_wbf = 1;
        apcg_operator_apply(&wk->gb, ev->wbf, wk->tmp, 512);
        ev->s2 = fmax(ev->eB + 2.0*dot(ev->wbf, ev->pB) + dot(ev->wbf, wk->tmp), 1e-300)/(double)(nB - 512);
        ev->s2_from_B = 1;
    } else { ev->s2 = ev->sA2; ev->s2_from_B = 0; }
    for (j = 0; j < ev->nords; j++) {
        for (i = 0; i < 512; i++) wk->delta[i] = wk->sol[j][i] - (j ? wk->sol[j-1][i] : 0.0);
        apcg_operator_apply(&wk->gb, wk->delta, wk->gd[j], 512);
    }
    if (apcg_event_stein(512, ev->nords, ev->orders, ev->s2, ev->w0, &wk->sol[0][0], &wk->gd[0][0], w, ev->lambdas))
        return -1;
    ev->mtop_prev = mtop;
    return 0;
}
size_t apcg_abs_event_size(void) { return sizeof(apcg_abs_event); }
