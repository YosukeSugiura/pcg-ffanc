#ifndef APCG_CLOSED_LOOP_H
#define APCG_CLOSED_LOOP_H
#include "apcg_signal.h"
#include "apcg_steady.h"

/* Incomplete prototype: this path does not implement detection or events. */
typedef struct {
    apcg_signal signal;
    apcg_steady controller;
    double y[APCG_SIGNAL_H], e[APCG_SIGNAL_H];
    double xf[APCG_SIGNAL_H], dhat[APCG_SIGNAL_H];
} apcg_closed_loop;
void apcg_closed_loop_init(apcg_closed_loop *state);
/* Same sample timing as prototype_new_algorithms.run: current w produces y,
 * then e is observed and w is updated for the next hop. */
int apcg_closed_loop_hop(apcg_closed_loop *state, const double *x, const double *uncontrolled,
                         const double *s, size_t ns, const double *shat, size_t nhat);
size_t apcg_closed_loop_size(void);
const double *apcg_closed_loop_signal(const apcg_closed_loop *state, unsigned index);
#endif
