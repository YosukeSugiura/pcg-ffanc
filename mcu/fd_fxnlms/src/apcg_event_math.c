#include "apcg_event_math.h"
#include <math.h>
#include <string.h>
int apcg_event_tail(size_t n,size_t meff,double alpha,size_t nA,size_t nB,
                    const double *wA,double *tail,double *gamma) {
    size_t i;double an,den;
    if(!n||meff>n||!isfinite(alpha)||alpha<0||!wA||!tail||!gamma)return -1;
    an=alpha*(double)nA;den=an+(double)nB;if(den<=0)return -1;
    *gamma=an/den;for(i=0;i<n;i++)tail[i]=i<meff?0:*gamma*wA[i];return 0;
}
int apcg_event_stein(size_t n,size_t blocks,const size_t *orders,double sigma2,
                     const double *w0,const double *solutions,const double *g_deltas,
                     double *out,double *lambdas) {
    size_t j,i,previous=0;
    if(!n||!blocks||!orders||!w0||!solutions||!g_deltas||!out||!lambdas||!isfinite(sigma2)||sigma2<0)return -1;
    for(j=0;j<blocks;j++){if(orders[j]<=previous||orders[j]>n)return -1;previous=orders[j];}
    memcpy(out,w0,n*sizeof(double));previous=0;
    for(j=0;j<blocks;j++){
        double d=0,lambda;
        for(i=0;i<n;i++){
            double delta=solutions[j*n+i]-(j?solutions[(j-1)*n+i]:0.0);
            d+=delta*g_deltas[j*n+i];
        }
        d=fmax(d,0);lambda=d>0?1.0-fmin(1.0,(orders[j]-previous)*sigma2/d):0;
        lambdas[j]=lambda;
        for(i=0;i<n;i++){
            double delta=solutions[j*n+i]-(j?solutions[(j-1)*n+i]:0.0);
            out[i]+=lambda*delta;
        }
        previous=orders[j];
    }
    return 0;
}
