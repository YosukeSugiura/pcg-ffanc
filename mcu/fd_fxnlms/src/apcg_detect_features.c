#include "apcg_detect_features.h"
#include "apcg_fft.h"
#include <math.h>
#include <string.h>
static double x_at(const apcg_stats *s,uint64_t t){return s->xf[t%APCG_HISTORY];}
static double residual_at(const apcg_stats *s,const double *w,uint64_t t){
    size_t k;double y=0;
    for(k=0;k<APCG_M && k<=t;k++)y+=w[k]*x_at(s,t-k);
    return s->dh[t%APCG_HISTORY]+y;
}
int apcg_detect_features_window(apcg_detect_features *o,const apcg_stats *s,const double *w,uint64_t noise_t0,uint64_t restart){
    uint64_t stop,t0,tj,lo,a0,t;size_t i,k,nL;double r;
    if(!o||!s||!w||s->samples<APCG_H||noise_t0>s->samples||restart>=s->samples)return -1;
    stop=s->samples;t0=stop>APCG_WINDOW*APCG_H?stop-APCG_WINDOW*APCG_H:0;
    tj=stop>6*APCG_H?stop-6*APCG_H:0;
    if(restart>t0)t0=restart;
    if(restart>tj)tj=restart;
    o->nwin=(size_t)(stop-t0);
    if(apcg_range_stats(s,t0,stop,&o->range,o->rmain,o->pmain,&o->emain))return -1;
    if(noise_t0>t0)t0=noise_t0;
    o->nJ=(size_t)(stop-tj);
    if(stop-t0>6144 || stop-t0+APCG_M-1>APCG_HISTORY)return -1;
    for(i=0;i<APCG_H;i++)o->predicted[i]=residual_at(s,w,stop-APCG_H+i);
    a0=stop>=2*APCG_H?stop-2*APCG_H:0;o->loc_count=(size_t)(stop-a0);
    for(i=0;i<o->loc_count;i++)o->localization[i]=residual_at(s,w,a0+i);
    lo=tj>=APCG_M-1?tj-(APCG_M-1):0;
    memset(o->segment,0,sizeof(o->segment));
    for(t=lo;t<stop;t++)o->segment[APCG_M-1-(tj-lo)+(t-lo)]=x_at(s,t);
    memset(o->g,0,sizeof(o->g));
    for(t=tj;t<stop;t++){
        r=residual_at(s,w,t);
        for(k=0;k<APCG_M&&k<=t;k++)o->g[k]+=r*x_at(s,t-k);
    }
    if(tj>=t0 && tj-t0>=512) nL=(size_t)(tj-t0); else nL=(size_t)(stop-t0);
    if(!nL)return -1;
    for(i=0;i<nL;i++)o->residual[i]=residual_at(s,w,t0+i);
    for(k=0;k<APCG_H;k++){
        double sum=0;for(i=0;i+k<nL;i++)sum+=o->residual[i]*o->residual[i+k];
        o->gam[k]=sum/(double)nL*(1.0-(double)k/APCG_H);
    }
    memset(o->work,0,sizeof(o->work));
    for(i=0;i<APCG_M;i++)o->work[2*i]=o->rmain[i];
    for(i=1;i<APCG_M;i++)o->work[2*(APCG_FFT-i)]=o->rmain[i];
    if(apcg_fft64(o->work,APCG_FFT,0))return -1;
    for(i=0;i<=APCG_M;i++)o->cpre[i]=o->work[2*i]*(double)o->nJ/(double)o->nwin;
    return 0;
}

int apcg_detect_features_build(apcg_detect_features *o,const apcg_stats *s,const double *w,uint64_t noise_t0){
    return apcg_detect_features_window(o,s,w,noise_t0,0);
}
