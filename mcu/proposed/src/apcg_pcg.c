#include "apcg_pcg.h"
#include "apcg_opt.h"
#ifdef APCG_PCG_TRACE
typedef void (*trace_callback)(size_t, const double *, const double *, const double *, size_t);
static trace_callback trace_fn;
void apcg_pcg_trace_set(trace_callback callback) { trace_fn = callback; }
#endif

static double dot(const double *a, const double *b, size_t n) {
    double s = 0.0;
    size_t i;
    for (i = 0; i < n; ++i) s += a[i] * b[i];
    return s;
}

int apcg_pcg64(size_t n, const double *b, double *x, double *scratch, size_t max_iterations,
               apcg_linear_op apply, apcg_linear_op precondition, apcg_pcg_stop stop, void *ctx) {
    size_t i, it;
    double *r, *z, *p, *ap, rz;
    int nonzero = 0;
    if (!n || !b || !x || !scratch || !apply || !precondition) return -1;
    r = scratch; z = r+n; p = z+n; ap = p+n;
    for (i = 0; i < n; ++i) nonzero |= (x[i] != 0.0);
    if (nonzero) {
        apply(ctx, x, ap, n);
        for (i = 0; i < n; ++i) r[i] = b[i] - ap[i];
    } else {
        for (i = 0; i < n; ++i) r[i] = b[i];
    }
    precondition(ctx, r, z, n);
    for (i = 0; i < n; ++i) p[i] = z[i];
    rz = dot(r, z, n);
#ifdef APCG_PCG_TRACE
    if (trace_fn) trace_fn(0, r, z, p, n);
#endif
    for (it = 0; it < max_iterations; ++it) {
        double alpha, rz_new, beta;
        if (stop && stop(ctx, x, r, rz, n)) break;
        apply(ctx, p, ap, n);
        alpha = rz / (dot(p, ap, n) + 1e-300);
#if APCG_OPT_LOOPS
        for (i = 0; i < n; ++i) { x[i] += alpha*p[i]; r[i] -= alpha*ap[i]; }   /* independent per element */
#else
        for (i = 0; i < n; ++i) x[i] += alpha*p[i];
        for (i = 0; i < n; ++i) r[i] -= alpha*ap[i];
#endif
        precondition(ctx, r, z, n);
        rz_new = dot(r, z, n);
        beta = rz_new / (rz + 1e-300);
        for (i = 0; i < n; ++i) p[i] = z[i] + beta*p[i];
        rz = rz_new;
#ifdef APCG_PCG_TRACE
        if (trace_fn) trace_fn(it+1, r, z, p, n);
#endif
    }
    return (int)it;
}
