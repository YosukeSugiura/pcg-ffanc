#include "apcg_signal.h"
#include <string.h>

void apcg_signal_init(apcg_signal *state) { if (state) memset(state, 0, sizeof(*state)); }

int apcg_signal_hop(apcg_signal *state, const double *x, const double *uncontrolled,
                    const double *w, const double *s, size_t ns,
                    const double *shat, size_t nhat,
                    double *y, double *e, double *xf, double *dhat) {
    size_t i,k;
    if (!state || !x || !uncontrolled || !w || !s || !shat || !y || !e || !xf || !dhat ||
        !ns || !nhat || ns > APCG_SIGNAL_HISTORY || nhat > APCG_SIGNAL_HISTORY) return -1;
    for (i=0; i<APCG_SIGNAL_H; ++i) {
        uint64_t t=state->samples+i;
        double yi=0.0, filt=0.0, actual=0.0, estimate=0.0;
        state->x_history[t % APCG_SIGNAL_HISTORY]=x[i];
        for (k=0; k<APCG_SIGNAL_M && k<=t; ++k)
            yi+=w[k]*state->x_history[(t-k)%APCG_SIGNAL_HISTORY];
        for (k=0; k<nhat && k<=t; ++k)
            filt+=shat[k]*state->x_history[(t-k)%APCG_SIGNAL_HISTORY];
        state->y_history[t % APCG_SIGNAL_HISTORY]=yi;
        for (k=0; k<ns && k<=t; ++k)
            actual+=s[k]*state->y_history[(t-k)%APCG_SIGNAL_HISTORY];
        for (k=0; k<nhat && k<=t; ++k)
            estimate+=shat[k]*state->y_history[(t-k)%APCG_SIGNAL_HISTORY];
        y[i]=yi;e[i]=uncontrolled[i]+actual;xf[i]=filt;dhat[i]=e[i]-estimate;
    }
    state->samples+=APCG_SIGNAL_H;
    return 0;
}
