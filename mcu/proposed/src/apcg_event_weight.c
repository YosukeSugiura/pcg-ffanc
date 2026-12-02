#include "apcg_event_weight.h"
#include <math.h>
static double dot(const double *a,const double *b,size_t n){size_t i;double sum=0;for(i=0;i<n;i++)sum+=a[i]*b[i];return sum;}
int apcg_event_weight_parameters(size_t M,size_t H,size_t nA,size_t nA0,size_t nB,
    const double *wA,const double *wB,const double *pB,double eB,double sA2,
    apcg_linear_op GB,void *ctx,double *scratch,apcg_event_weight_result *result){
    double D,sB2=0;size_t i;
    if(!M||!H||!nB||!wA||!pB||!GB||!scratch||!result||!isfinite(eB)||!isfinite(sA2)||sA2<=0)return -1;
    if(nB<=M+H){
        double eBA;
        GB(ctx,wA,scratch,M);eBA=eB+2.0*dot(wA,pB,M)+dot(wA,scratch,M);
        D=fmax(0.0,eBA/(nB*sA2)-1.0-(double)M/(nA0?nA0:1));
        result->late_plugin=0;
    }else{
        double rss;
        if(!wB || nB<=M)return -1;
        GB(ctx,wB,scratch,M);rss=fmax(eB+2.0*dot(wB,pB,M)+dot(wB,scratch,M),1e-300);
        sB2=rss/(nB-M);
        for(i=0;i<M;i++)scratch[i]=wB[i]-wA[i];
        /* Caller supplies 2*M doubles so the input and output do not alias. */
        GB(ctx,scratch,scratch+M,M);
        D=fmax(0.0,dot(scratch,scratch+M,M)/(nB*sB2)-(double)M*(1.0/(nA0?nA0:1)+1.0/nB));
        result->late_plugin=1;
    }
    result->D=D;result->sB2=sB2;result->alpha=nA?1.0/(1.0+nA*D/M):0;
    result->neff=result->alpha*nA+nB;
    result->gamma=result->neff>0?result->alpha*nA/result->neff:0;
    result->full_order=result->neff>=2.0*M;
    result->meff=result->full_order?M:(size_t)(result->neff/2.0);
    if(result->meff<1)result->meff=1;
    return 0;
}
