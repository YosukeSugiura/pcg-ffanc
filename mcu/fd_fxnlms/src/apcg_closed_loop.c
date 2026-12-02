#include "apcg_closed_loop.h"
#include <string.h>
void apcg_closed_loop_init(apcg_closed_loop *state) { if (state) memset(state,0,sizeof(*state)); }
int apcg_closed_loop_hop(apcg_closed_loop *state, const double *x, const double *uncontrolled,
                         const double *s, size_t ns, const double *shat, size_t nhat) {
    int rc;
    if (!state) return -1;
    rc=apcg_signal_hop(&state->signal,x,uncontrolled,state->controller.w,s,ns,shat,nhat,
                       state->y,state->e,state->xf,state->dhat);
    if (rc) return rc;
    return apcg_steady_hop(&state->controller,state->xf,state->dhat);
}

size_t apcg_closed_loop_size(void) { return sizeof(apcg_closed_loop); }
const double *apcg_closed_loop_signal(const apcg_closed_loop *state, unsigned index) {
    if (!state) return 0;
    switch (index) { case 0: return state->y; case 1: return state->e;
    case 2: return state->xf; case 3: return state->dhat; default: return 0; }
}
