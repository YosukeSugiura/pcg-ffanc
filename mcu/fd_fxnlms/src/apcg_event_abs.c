#include "apcg_event_abs.h"
#include "apcg_event_math.h"
#include "apcg_pcg.h"
#include <math.h>
#include <string.h>

static const size_t grid[4] = {64, 128, 256, 512};   /* ns_grid None -> (M/8, M/4, M/2, M) */

static double dot(const double *a, const double *b) { size_t i; double s = 0; for (i = 0; i < 512; i++) s += a[i]*b[i]; return s; }

/* _stat_stop with cg_stat_exactJ: rz <= tol M max(e0 + x.p - x.res - ridge x.x, 0) / max(n - M, 1) */
static int abs_stop(void *ptr, const double *x, const double *res, double rz, size_t n) {
    apcg_event_solve_context *c = ptr; double xp = 0, xr = 0, xx = 0; size_t i;
    if (!c->stop_enabled) return 0;
    for (i = 0; i < n; i++) { xp += x[i]*c->p[i]; xr += x[i]*res[i]; xx += x[i]*x[i]; }
    return rz <= 0.1*512*fmax(c->e0 + xp - xr - c->op.ridge*xx, 0.0)/fmax(c->n - 512, 1.0);
}
static int solve(apcg_abs_event *ev, double *x, size_t cap) {
    return apcg_pcg64(512, ev->rhs, x, ev->scratch, cap, apcg_operator_apply, apcg_operator_precondition,
                      abs_stop, &ev->solve);
}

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

int apcg_abs_event_start(apcg_abs_event *ev, const apcg_stats *h, uint64_t t0, uint64_t tau,
                         const double *rmain, const double *pmain, double emain,
                         const double *w, const apcg_screen *screen) {
    size_t i, n = 0; double mean = 0; uint64_t edge[3]; const double coeff[3] = {1, -1, 1};
    if (!ev || !h || !rmain || !pmain || !w || !screen || t0 > tau || tau >= h->samples) return -1;
    apcg_abs_event_init(ev);
    ev->tau = tau; ev->nA0 = (size_t)(tau - t0);
    if (apcg_range_stats(h, tau, h->samples, &ev->range, ev->rB, ev->pB, &ev->eB)) return -1;
    /* pre-change in-sample level from the one-step residuals of hops ending at or before tau */
    for (i = 0; i < screen->count; i++) if (screen->start[i] + 128 <= tau) { mean += screen->energy[i]; n++; }
    if (n) mean /= (double)n; else mean = fmax(emain/fmax((double)(h->samples - t0), 1), 1e-300);
    ev->sA2 = mean/(1.0 + 512.0/fmax((double)ev->nA0 - 512.0, 1.0));
    memcpy(ev->w0, w, sizeof(ev->w0));
    if (ev->nA0) {
        /* w_A: LS solution of A = [t0, tau), G_A = Circ(r_A) + Z(t0) - Z(tau) (+ Z(stop) cancels the stop edge) */
        for (i = 0; i < 512; i++) { ev->rA[i] = rmain[i] - ev->rB[i]; ev->pA[i] = pmain[i] - ev->pB[i]; ev->rhs[i] = -ev->pA[i]; }
        edge[0] = t0; edge[1] = tau; edge[2] = h->samples;
        if (apcg_operator_setup(&ev->solve.op, h, ev->rA, edge, coeff, 3, .001*ev->rA[0] + 1e-30, 512)) return -1;
        ev->solve.stop_enabled = 0;
        ev->start_iterations = solve(ev, ev->w0, 16);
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

int apcg_abs_event_solve(apcg_abs_event *ev, const apcg_stats *h, double *w) {
    const double one[1] = {1}; uint64_t edge[1]; size_t i, j, nB, mtop, cap; double rid, e_r0;
    static const double zeros[512];
    if (!ev || !ev->active || !h || !w || h->samples <= ev->tau) return -1;
    nB = (size_t)(h->samples - ev->tau); edge[0] = ev->tau;
    if (apcg_operator_setup(&ev->gb, h, ev->rB, edge, one, 1, 0, 512)) return -1;
    apcg_operator_apply(&ev->gb, ev->w0, ev->gbw0, 512);
    for (i = 0; i < 512; i++) ev->g0[i] = ev->pB[i] + ev->gbw0[i];         /* X_B^T (d_B + X_B w0) */
    e_r0 = ev->eB + 2.0*dot(ev->w0, ev->pB) + dot(ev->w0, ev->gbw0);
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
        if (!x0) x0 = j ? ev->sol[j-1] : (ev->has_top ? ev->top : zeros);
        memcpy(ev->sol[j], x0, sizeof(ev->sol[j]));
        for (i = m; i < 512; i++) ev->sol[j][i] = 0;
        if (apcg_operator_setup(&ev->solve.op, h, ev->rB, edge, one, 1, rid, m)) return -1;
        for (i = 0; i < 512; i++) { ev->rhs[i] = i < m ? -ev->g0[i] : 0; ev->solve.p[i] = ev->g0[i]; }
        ev->solve.e0 = e_r0; ev->solve.n = (double)nB; ev->solve.stop_enabled = m >= 512 && nB >= 1024;
        ev->its[ev->nits] = solve(ev, ev->sol[j], cap);
        if (ev->its[ev->nits++] < 0) return -1;
        memcpy(store, ev->sol[j], sizeof(ev->sol[j])); *valid = 1;
    }
    /* ns_var = 'B': residual level of the full-order LS of B once n_B > M + H, else the pre-change level */
    if (nB > 640) {
        const double *last = ev->sol[ev->nords - 1];
        if (mtop >= 512) { for (i = 0; i < 512; i++) ev->wbf[i] = ev->w0[i] + last[i]; }
        else {
            if (!ev->has_wbf) for (i = 0; i < 512; i++) ev->wbf[i] = ev->w0[i] + last[i];
            if (apcg_operator_setup(&ev->solve.op, h, ev->rB, edge, one, 1, rid, 512)) return -1;
            for (i = 0; i < 512; i++) { ev->rhs[i] = -ev->pB[i]; ev->solve.p[i] = ev->pB[i]; }
            ev->solve.e0 = ev->eB; ev->solve.n = (double)nB; ev->solve.stop_enabled = nB >= 1024;
            ev->its[ev->nits] = solve(ev, ev->wbf, 64);
            if (ev->its[ev->nits++] < 0) return -1;
        }
        ev->has_wbf = 1;
        apcg_operator_apply(&ev->gb, ev->wbf, ev->tmp, 512);
        ev->s2 = fmax(ev->eB + 2.0*dot(ev->wbf, ev->pB) + dot(ev->wbf, ev->tmp), 1e-300)/(double)(nB - 512);
        ev->s2_from_B = 1;
    } else { ev->s2 = ev->sA2; ev->s2_from_B = 0; }
    for (j = 0; j < ev->nords; j++) {
        for (i = 0; i < 512; i++) ev->delta[i] = ev->sol[j][i] - (j ? ev->sol[j-1][i] : 0.0);
        apcg_operator_apply(&ev->gb, ev->delta, ev->gd[j], 512);
    }
    if (apcg_event_stein(512, ev->nords, ev->orders, ev->s2, ev->w0, &ev->sol[0][0], &ev->gd[0][0], w, ev->lambdas))
        return -1;
    ev->mtop_prev = mtop;
    return 0;
}
size_t apcg_abs_event_size(void) { return sizeof(apcg_abs_event); }
