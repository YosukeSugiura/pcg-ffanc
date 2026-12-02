#include "apcg_detection.h"
#include "apcg_localize.h"
#include <string.h>

void apcg_detection_init(apcg_detection *state) { if(state)memset(state,0,sizeof(*state)); }
int apcg_detection_hop(apcg_detection *state,const double *predicted,
    uint64_t start,uint64_t restart,uint64_t noise_t0,size_t nwin,size_t nJ,
    const double *segment,const double *gam,const double *cpre,const double *g,
    const double *loc_residual,size_t loc_count,apcg_detection_result *result) {
    const double chi2_mean_threshold=1.3595193572942847;
    uint64_t stop;int eligible;double m0,rho;
    if(!state || !predicted || !result || start>UINT64_MAX-128)return -1;
    stop=start+128;
    if(restart>stop||noise_t0>stop)return -1;
    eligible=(stop-restart>=10*128 && stop-noise_t0>=10*128);
    memset(result,0,sizeof(*result));
    if(apcg_screen_hop(&state->screen,predicted,start,restart,noise_t0,eligible,&result->screen))return -1;
    if(!result->screen.passed)return 0;
    if(!nJ||nJ>768||nwin<=512||nJ>nwin||!segment||!gam||!cpre||!g)return -1;
    rho=1.0-(double)nJ/(double)nwin;if(rho<1e-3)rho=1e-3;
    m0=512.0*rho*(double)nwin/(double)(nwin-512);
    result->score_threshold=chi2_mean_threshold*m0;
    if(apcg_sandwich_q(&state->sandwich,segment,nJ,gam,cpre,g,result->score_threshold,16,
                       &result->score,&result->sandwich_iterations))return -1;
    result->evaluated=1;
    if(result->score>=result->score_threshold){
        if(apcg_localize_residual(loc_residual,loc_count,start,&result->tau))return -1;
        result->detected=1;
    }
    return 0;
}
