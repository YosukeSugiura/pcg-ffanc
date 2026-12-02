#include "apcg_detect_features.h"
#include "apcg_fft.h"
#include "apcg_rfft.h"
#include "apcg_opt.h"
#include <math.h>
#include <string.h>
#if APCG_OPT_MEMSHARE
#define RNG(o) ((o)->range)
/* APCG_OPT_MEMSHARE: the range work has two n+2 buffers (A, B); the FFT steps below use them as a and b */
#define RA(o) (RNG(o)->A)
#define RB(o) (RNG(o)->B)
#else
#define RNG(o) (&(o)->range)
#define RA(o) (RNG(o)->a)
#define RB(o) (RNG(o)->b)
#endif
static double x_at(const apcg_stats *s,uint64_t t){return s->xf[t%APCG_HISTORY];}
#if APCG_OPT < 1
static double residual_at(const apcg_stats *s,const double *w,uint64_t t){
    size_t k;double y=0;
    for(k=0;k<APCG_M && k<=t;k++)y+=w[k]*x_at(s,t-k);
    return s->dh[t%APCG_HISTORY]+y;
}
#endif
#if APCG_OPT >= 1
/* residual_at with one history index per time; the ring index wraps with the mask (HISTORY is a power of two). */
static double residual_fast(const apcg_stats *s,const double *w,uint64_t t){
    size_t k,kmax=t<APCG_M?(size_t)t+1:APCG_M,p=(size_t)(t%APCG_HISTORY);double y=0;
    for(k=0;k<kmax;k++)y+=w[k]*s->xf[(p-k)&(APCG_HISTORY-1)];
    return s->dh[p]+y;
}
/* residual of time t from the cache of [c0, c0+n), otherwise computed */
static double cached_residual(const apcg_stats *s,const double *w,const double *cache,uint64_t c0,size_t n,uint64_t t){
    return (t>=c0 && t-c0<n) ? cache[t-c0] : residual_fast(s,w,t);
}
#endif

#if APCG_OPT_FEATCONV
/* APCG_OPT_FEATCONV: residual_at(t) = dh[t] + sum_{k<min(M,t+1)} w[k] x[t-k] for t in [t0, stop) by overlap-save
 * (blocks of H-multiples of 512 outputs, circular convolution of length 1024). x before time 0 and after stop is
 * zero, so the terms with k > t are excluded exactly as in residual_fast. Work storage: o->range (caller-owned). */
static void residuals_fft(apcg_detect_features *o,const apcg_stats *s,const double *w,uint64_t t0,uint64_t stop){
    double *a=RA(o),*b=RB(o);
    size_t nout=(size_t)(stop-t0),blk,q,j;
    for(j=0;j<1024;j++)b[j]=j<APCG_M?w[j]:0;
    (void)apcg_rfft64(b,b,1024);                       /* spectrum of w, bins 0..512 */
    for(blk=0;blk*512<nout;++blk){
        const uint64_t u=t0+blk*512;
        for(j=0;j<1024;j++){
            int64_t tau=(int64_t)u-(int64_t)(APCG_M-1)+(int64_t)j;
            a[j]=(tau>=0&&(uint64_t)tau<stop)?s->xf[(uint64_t)tau%APCG_HISTORY]:0;
        }
        (void)apcg_rfft64(a,a,1024);
        for(j=0;j<=512;j++){
            double ar=a[2*j],ai=a[2*j+1],br=b[2*j],bi=b[2*j+1];
            a[2*j]=ar*br-ai*bi;a[2*j+1]=ar*bi+ai*br;
        }
        (void)apcg_irfft64(a,a,1024);
        for(q=0;q<512&&blk*512+q<nout;++q)o->residual[blk*512+q]=s->dh[(u+q)%APCG_HISTORY]+a[(APCG_M-1)+q];
    }
}
/* gam[k] = sum_{i+k<nL} r[i] r[i+k] for k < H, by the autocorrelation (power spectrum) of the zero-padded residuals;
 * the transform length N >= nL + H avoids wrap-around in the lags used. */
static void gam_fft(apcg_detect_features *o,size_t nL){
    double *a=RA(o);size_t n=32,i,k;
    while(n<nL+APCG_H)n*=2;
    for(i=0;i<n;i++)a[i]=i<nL?o->residual[i]:0;
    (void)apcg_rfft64(a,a,n);
    for(k=0;k<=n/2;k++){double re=a[2*k],im=a[2*k+1];a[2*k]=re*re+im*im;a[2*k+1]=0;}
    (void)apcg_irfft64(a,a,n);
    for(k=0;k<APCG_H;k++)o->gam[k]=a[k]/(double)nL*(1.0-(double)k/APCG_H);
}
/* g[k] = sum_{t'} R[t'] S[t'+511-k], R[t'] = residual(tj+t') for t' < nJ, S = segment (S[j] = x(tj-511+j)),
 * by circular correlation with length 2048 >= 1279 + 512 (no wrap in the lags used). */
static void corr_fft(apcg_detect_features *o,const apcg_stats *s,const double *w,uint64_t t0,size_t n_out,uint64_t tj,size_t nJ){
    double *a=RA(o),*b=RB(o);size_t n=2048,i,k;
    (void)s;(void)w;
    for(i=0;i<n;i++)a[i]=i<1279?o->segment[i]:0;
    for(i=0;i<n;i++)b[i]=i<nJ?cached_residual(s,w,o->residual,t0,n_out,tj+i):0;
    (void)apcg_rfft64(a,a,n);
    (void)apcg_rfft64(b,b,n);
    for(k=0;k<=n/2;k++){                               /* conj(R) * S */
        double br=b[2*k],bi=b[2*k+1],ar=a[2*k],ai=a[2*k+1];
        a[2*k]=br*ar+bi*ai;a[2*k+1]=br*ai-bi*ar;
    }
    (void)apcg_irfft64(a,a,n);
    for(k=0;k<APCG_M;k++)o->g[k]=a[APCG_M-1-k];
}
#endif

#if APCG_OPT_WINREUSE
/* Shared tail of the window feature builder (src/apcg_detect_features_tail.inc): the same statements serve the
 * APCG_OPT_WINREUSE=0 window function below and features_rest. The window statistics are in o on entry. */
static int features_rest(apcg_detect_features *o,const apcg_stats *s,const double *w,uint64_t noise_t0,
                         uint64_t restart,uint64_t stop,uint64_t t0,uint64_t tj){
    uint64_t lo,a0,t;size_t i,k,nL;double r;
    (void)restart;
#include "apcg_detect_features_tail.inc"
}
#endif
#if !APCG_OPT_WINREUSE
int apcg_detect_features_window(apcg_detect_features *o,const apcg_stats *s,const double *w,uint64_t noise_t0,uint64_t restart){
    uint64_t stop,t0,tj,lo,a0,t;size_t i,k,nL;double r;
    if(!o||!s||!w||s->samples<APCG_H||noise_t0>s->samples||restart>=s->samples)return -1;
    stop=s->samples;t0=stop>APCG_WINDOW*APCG_H?stop-APCG_WINDOW*APCG_H:0;
    tj=stop>6*APCG_H?stop-6*APCG_H:0;
    if(restart>t0)t0=restart;
    if(restart>tj)tj=restart;
    o->nwin=(size_t)(stop-t0);
    if(apcg_range_stats(s,t0,stop,RNG(o),o->rmain,o->pmain,&o->emain))return -1;
#include "apcg_detect_features_tail.inc"
}
#else
int apcg_detect_features_window(apcg_detect_features *o,const apcg_stats *s,const double *w,uint64_t noise_t0,uint64_t restart){
#if APCG_OPT_MEMSHARE
    /* APCG_OPT_MEMSHARE: the arena has no storage for the window statistics (they are read-only pointers into the caller's
     * arrays, see apcg_detect_features_window_stats). The ABS path never calls this function; apcg_full is not supported. */
    (void)o;(void)s;(void)w;(void)noise_t0;(void)restart;
    return -1;
#else
    uint64_t stop,t0,tj;
    if(!o||!s||!w||s->samples<APCG_H||noise_t0>s->samples||restart>=s->samples)return -1;
    stop=s->samples;t0=stop>APCG_WINDOW*APCG_H?stop-APCG_WINDOW*APCG_H:0;
    tj=stop>6*APCG_H?stop-6*APCG_H:0;
    if(restart>t0)t0=restart;
    if(restart>tj)tj=restart;
    o->nwin=(size_t)(stop-t0);
    if(apcg_range_stats(s,t0,stop,RNG(o),o->rmain,o->pmain,&o->emain))return -1;
    return features_rest(o,s,w,noise_t0,restart,stop,t0,tj);
#endif
}

/* APCG_OPT_WINREUSE: as apcg_detect_features_window with the statistics of [window_t0, stop) given by the caller
 * (rmain, pmain, emain as computed by apcg_abs_update for that window). window_t0 must equal the start used here
 * (max(stop - WINDOW*H, restart)); otherwise -1. The statistics are copied, not recomputed. */
int apcg_detect_features_window_stats(apcg_detect_features *o,const apcg_stats *s,const double *w,uint64_t noise_t0,
                                      uint64_t restart,uint64_t window_t0,const double *rmain,const double *pmain,double emain){
    uint64_t stop,t0,tj;
    if(!o||!s||!w||!rmain||!pmain||s->samples<APCG_H||noise_t0>s->samples||restart>=s->samples)return -1;
    stop=s->samples;t0=stop>APCG_WINDOW*APCG_H?stop-APCG_WINDOW*APCG_H:0;
    tj=stop>6*APCG_H?stop-6*APCG_H:0;
    if(restart>t0)t0=restart;
    if(restart>tj)tj=restart;
    if(t0!=window_t0)return -1;
    o->nwin=(size_t)(stop-t0);
#if APCG_OPT_MEMSHARE
    /* read-only use of the caller's arrays: no copy into the arena (the features read rmain and pmain for cpre only) */
    o->rmain=rmain;o->pmain=pmain;
#else
    memcpy(o->rmain,rmain,APCG_M*sizeof(double));
    memcpy(o->pmain,pmain,APCG_M*sizeof(double));
#endif
    o->emain=emain;
    return features_rest(o,s,w,noise_t0,restart,stop,t0,tj);
}
#endif

int apcg_detect_features_build(apcg_detect_features *o,const apcg_stats *s,const double *w,uint64_t noise_t0){
    return apcg_detect_features_window(o,s,w,noise_t0,0);
}
