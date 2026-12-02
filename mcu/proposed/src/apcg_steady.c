#include "apcg_steady.h"
#include "apcg_fft.h"
#include "apcg_pcg.h"
#include "apcg_memshare.h"
#if !APCG_OPT_MEMSHARE   /* MEMSHARE: the ABS controller is apcg_abs_controller (apcg_abs.h) */
#include <math.h>
#include <string.h>

static void fft(double *a, int inv) { (void)apcg_fft64(a, APCG_FFT, inv); }
static void mul(double *out, const double *a, const double *b) {
    size_t k;
    for(k=0;k<APCG_FFT;k++) { double ar=a[2*k], ai=a[2*k+1], br=b[2*k], bi=b[2*k+1]; out[2*k]=ar*br-ai*bi; out[2*k+1]=ar*bi+ai*br; }
}
static void edge_fft(apcg_steady *s, uint64_t t, double *out) {
    size_t i; memset(out,0,2*APCG_FFT*sizeof(double));
    for(i=0;i<APCG_M-1;i++) if(t+i>=APCG_M-1) out[2*i]=s->stats.xf[(t+i-(APCG_M-1))%APCG_HISTORY];
    fft(out,0);
}
static void edge_accumulate(apcg_steady *s, const double *e, double sign) {
    const double *rotation=apcg_fft_rotation_1024(); size_t k;
    mul(s->tmp,e,s->freq); fft(s->tmp,1);
    for(k=0;k<APCG_M-1;k++) {s->tmp[2*k]=s->tmp[2*(APCG_M-1+k)];s->tmp[2*k+1]=0;}
    memset(s->tmp+2*(APCG_M-1),0,2*(APCG_FFT-(APCG_M-1))*sizeof(double)); fft(s->tmp,0);
    for(k=0;k<APCG_FFT;k++) {
        double ar=s->tmp[2*k], ai=s->tmp[2*k+1], br=e[2*k], bi=-e[2*k+1];
        double cr=rotation[2*k], ci=rotation[2*k+1];
        double rr=cr*ar-ci*ai, ri=cr*ai+ci*ar;
        s->acc[2*k]+=sign*(rr*br-ri*bi); s->acc[2*k+1]+=sign*(rr*bi+ri*br);
    }
}
static void apply(void *ctx,const double *x,double *out,size_t n) {
    apcg_steady *s=ctx; size_t i; (void)n;
    memset(s->freq,0,sizeof(s->freq)); for(i=0;i<s->meff;i++)s->freq[2*i]=x[i];
    fft(s->freq,0); mul(s->acc,s->cf,s->freq);
    if(s->stats.samples>s->nwin) edge_accumulate(s,s->e0,1.0);
    edge_accumulate(s,s->e1,-1.0); fft(s->acc,1);
    for(i=0;i<APCG_M;i++) out[i]=i<s->meff ? s->acc[2*i]+s->ridge*x[i] : 0.0;
}
static void precond(void *ctx,const double *x,double *out,size_t n) {
    apcg_steady *s=ctx; size_t i;(void)n;
    memset(s->tmp,0,sizeof(s->tmp));for(i=0;i<s->meff;i++)s->tmp[2*i]=x[i];fft(s->tmp,0);
    for(i=0;i<APCG_FFT;i++){s->tmp[2*i]/=s->pre[i];s->tmp[2*i+1]/=s->pre[i];}fft(s->tmp,1);
    for(i=0;i<APCG_M;i++)out[i]=i<s->meff?s->tmp[2*i]:0.0;
}
static int stop(void *ctx,const double *x,const double *res,double rz,size_t n) {
    apcg_steady *s=ctx; double xp=0,xr=0,xx=0,j; size_t i;(void)n;
    if(!s->stop_enabled) return 0;
    for(i=0;i<APCG_M;i++){xp+=x[i]*s->stats.p[i];xr+=x[i]*res[i];xx+=x[i]*x[i];}
    j=s->stats.e0+xp-xr-s->ridge*xx; if(j<0)j=0;
    return rz<=0.1*APCG_M*j/(s->nwin-APCG_M);
}
void apcg_steady_init(apcg_steady *s) { apcg_fft_init(); if(s)memset(s,0,sizeof(*s)); }
int apcg_steady_add(apcg_steady *s,const double *xf,const double *dh) {
    if(!s)return -1;
    return apcg_stats_hop(&s->stats,xf,dh);
}
int apcg_steady_solve(apcg_steady *s,int refine) {
    size_t i,k; double maxv; size_t cap;
    if(!s || !s->stats.samples || (refine!=0 && refine!=1))return -1;
    s->nwin=s->stats.samples<APCG_WINDOW*APCG_H?s->stats.samples:APCG_WINDOW*APCG_H;
    s->meff=refine?APCG_M:(s->nwin<2*APCG_M?s->nwin/2:APCG_M);
    cap=refine?8:(s->nwin<=6*APCG_H?16:(s->nwin>24*APCG_H?4:8));
    s->stop_enabled=!refine && s->nwin>=2*APCG_M;
    s->ridge=0.001*s->stats.r[0]+1e-30;
    memset(s->cf,0,sizeof(s->cf));for(i=0;i<APCG_M;i++)s->cf[2*i]=s->stats.r[i];
    for(i=1;i<APCG_M;i++)s->cf[2*(APCG_FFT-i)]=s->stats.r[i];
    fft(s->cf,0);
    edge_fft(s,s->stats.samples-s->nwin,s->e0);edge_fft(s,s->stats.samples,s->e1);
    if(s->meff==APCG_M) {
        memcpy(s->tmp,s->cf,sizeof(s->tmp));fft(s->tmp,1);
        for(i=0;i<APCG_M;i++){s->tmp[2*i]*=1.0-(double)i/APCG_M;s->tmp[2*i+1]=0;}
        s->tmp[2*APCG_M]=s->tmp[2*APCG_M+1]=0;
        for(i=1;i<APCG_M;i++){s->tmp[2*(APCG_FFT-i)]=s->tmp[2*i];s->tmp[2*(APCG_FFT-i)+1]=0;}
        fft(s->tmp,0);maxv=s->tmp[0];for(i=1;i<APCG_FFT;i++)if(s->tmp[2*i]>maxv)maxv=s->tmp[2*i];
        for(i=0;i<APCG_FFT;i++)s->pre[i]=fmax(s->tmp[2*i],1e-9*maxv)+s->ridge;
    } else {
        maxv=s->cf[0];for(i=1;i<APCG_FFT;i++)if(s->cf[2*i]>maxv)maxv=s->cf[2*i];
        for(i=0;i<APCG_FFT;i++)s->pre[i]=fmax(s->cf[2*i],1e-3*maxv)+s->ridge;
    }
    for(i=0;i<APCG_M;i++){s->rhs[i]=i<s->meff?-s->stats.p[i]:0.0;if(i>=s->meff)s->w[i]=0;}
    k=(size_t)apcg_pcg64(APCG_M,s->rhs,s->w,s->scratch,cap,apply,precond,stop,s);
    return (int)k;
}
int apcg_steady_hop(apcg_steady *s,const double *xf,const double *dh) {
    if(apcg_steady_add(s,xf,dh))return -1;
    return apcg_steady_solve(s,0);
}
size_t apcg_steady_size(void) { return sizeof(apcg_steady); }
const double *apcg_steady_weights(const apcg_steady *s) { return s ? s->w : 0; }
#endif
