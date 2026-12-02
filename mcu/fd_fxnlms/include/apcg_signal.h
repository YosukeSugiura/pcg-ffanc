#ifndef APCG_SIGNAL_HEADER_H
#define APCG_SIGNAL_HEADER_H
#include <stddef.h>
#include <stdint.h>

enum { APCG_SIGNAL_M=512, APCG_SIGNAL_H=128, APCG_SIGNAL_HISTORY=2048 };
/* Caller-owned histories. Reinitialize between independent runs. */
typedef struct {
    double x_history[APCG_SIGNAL_HISTORY];
    double y_history[APCG_SIGNAL_HISTORY];
    uint64_t samples;
} apcg_signal;
void apcg_signal_init(apcg_signal *state);
/* One hop. `uncontrolled` is physical primary disturbance plus sensor noise.
 * True secondary path s may change by hop; shat is the estimator's model.
 * The controller w is held fixed for the whole hop. Caller updates it after
 * processing the returned xf,dhat. No dynamic memory allocation. */
int apcg_signal_hop(apcg_signal *state, const double *x, const double *uncontrolled,
                    const double *w, const double *s, size_t ns,
                    const double *shat, size_t nhat,
                    double *y, double *e, double *xf, double *dhat);
#endif
