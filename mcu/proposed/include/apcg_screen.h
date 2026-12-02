#ifndef APCG_SCREEN_H
#define APCG_SCREEN_H
#include <stdint.h>
#include <stddef.h>
enum { APCG_SCREEN_HOP=128, APCG_SCREEN_HISTORY=49 };
typedef struct {
    double energy[APCG_SCREEN_HISTORY];
    double autocorr[APCG_SCREEN_HISTORY][APCG_SCREEN_HOP];
    uint64_t start[APCG_SCREEN_HISTORY];
    size_t count;
} apcg_screen;
typedef struct { double ratio, dof, threshold; int evaluated, passed; } apcg_screen_result;
void apcg_screen_init(apcg_screen *state);
/* Quantile of chi-square survival probability 0.01; positive df required. */
double apcg_screen_chi2_isf(double df);
/* predicted_residual is the current hop under the previous controller.
 * eligible represents _update_core's run_score precondition. */
int apcg_screen_hop(apcg_screen *state,const double *predicted_residual,
                    uint64_t start,uint64_t restart,uint64_t noise_t0,
                    int eligible,apcg_screen_result *out);
#endif
