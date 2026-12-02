#include "apcg_range_stats.h"
#include "apcg_fft.h"
#include "apcg_opt.h"
#include "apcg_rfft.h"
#include <string.h>
int apcg_range_stats(const apcg_stats *s,uint64_t begin,uint64_t end,
                     apcg_range_work *w,double *r,double *p,double *e){
    uint64_t lo;size_t n=1,length,i;
    if(!s||!w||!r||!p||!e||begin>=end||end>s->samples)return -1;
    lo=begin>=APCG_M-1?begin-(APCG_M-1):0;
    if(s->samples-lo>APCG_HISTORY)return -1;
    length=(size_t)(end-begin);
    if(length>APCG_RANGE_MAX_FFT-(APCG_M-1))return -1;
    while(n<length+APCG_M-1)n*=2;
    if(n<APCG_FFT)n=APCG_FFT;
#if APCG_OPT_MEMSHARE
    /* two n+2 buffers (apcg_range_work): B = spectrum of b; A = a, then d (same products and inverses as below) */
    memset(w->B,0,n*sizeof(double));
    for(i=0;i<APCG_M-1+length;i++)if(begin+i>=APCG_M-1)
        w->B[i]=s->xf[(begin+i-(APCG_M-1))%APCG_HISTORY];
    if(apcg_rfft64(w->B,w->B,n))return -1;
    memset(w->A,0,n*sizeof(double));
    *e=0;
    for(i=0;i<length;i++){
        double x=s->xf[(begin+i)%APCG_HISTORY];
        w->A[i]=x;
    }
    if(apcg_rfft64(w->A,w->A,n))return -1;
    for(i=0;i<=n/2;i++){
        double ar=w->A[2*i],ai=w->A[2*i+1];
        double br=w->B[2*i],bi=w->B[2*i+1];
        w->A[2*i]=ar*br+ai*bi;w->A[2*i+1]=ar*bi-ai*br;
    }
    if(apcg_irfft64(w->A,w->A,n))return -1;
    for(i=0;i<APCG_M;i++)r[i]=w->A[APCG_M-1-i];
    memset(w->A,0,n*sizeof(double));
    for(i=0;i<length;i++){
        double d=s->dh[(begin+i)%APCG_HISTORY];
        w->A[i]=d;*e+=d*d;
    }
    if(apcg_rfft64(w->A,w->A,n))return -1;
    for(i=0;i<=n/2;i++){
        double dr=w->A[2*i],di=w->A[2*i+1];
        double br=w->B[2*i],bi=w->B[2*i+1];
        w->A[2*i]=dr*br+di*bi;w->A[2*i+1]=dr*bi-di*br;
    }
    if(apcg_irfft64(w->A,w->A,n))return -1;
    for(i=0;i<APCG_M;i++)p[i]=w->A[APCG_M-1-i];
    return 0;
#elif APCG_OPT_RFFT
    /* real signals in the first n doubles of a, b, d; half spectra and real inverses in place */
    memset(w->a,0,n*sizeof(double));memset(w->b,0,n*sizeof(double));memset(w->d,0,n*sizeof(double));
    *e=0;
    for(i=0;i<length;i++){
        double x=s->xf[(begin+i)%APCG_HISTORY],d=s->dh[(begin+i)%APCG_HISTORY];
        w->a[i]=x;w->d[i]=d;*e+=d*d;
    }
    for(i=0;i<APCG_M-1+length;i++)if(begin+i>=APCG_M-1)
        w->b[i]=s->xf[(begin+i-(APCG_M-1))%APCG_HISTORY];
    if(apcg_rfft64(w->a,w->a,n)||apcg_rfft64(w->b,w->b,n)||apcg_rfft64(w->d,w->d,n))return -1;
    for(i=0;i<=n/2;i++){
        double ar=w->a[2*i],ai=w->a[2*i+1],dr=w->d[2*i],di=w->d[2*i+1];
        double br=w->b[2*i],bi=w->b[2*i+1];
        w->a[2*i]=ar*br+ai*bi;w->a[2*i+1]=ar*bi-ai*br;
        w->d[2*i]=dr*br+di*bi;w->d[2*i+1]=dr*bi-di*br;
    }
    if(apcg_irfft64(w->a,w->a,n)||apcg_irfft64(w->d,w->d,n))return -1;
    for(i=0;i<APCG_M;i++){r[i]=w->a[APCG_M-1-i];p[i]=w->d[APCG_M-1-i];}
    return 0;
#else
    memset(w->a,0,2*n*sizeof(double));memset(w->b,0,2*n*sizeof(double));memset(w->d,0,2*n*sizeof(double));
    *e=0;
    for(i=0;i<length;i++){
        double x=s->xf[(begin+i)%APCG_HISTORY],d=s->dh[(begin+i)%APCG_HISTORY];
        w->a[2*i]=x;w->d[2*i]=d;*e+=d*d;
    }
    for(i=0;i<APCG_M-1+length;i++)if(begin+i>=APCG_M-1)
        w->b[2*i]=s->xf[(begin+i-(APCG_M-1))%APCG_HISTORY];
    if(apcg_fft64(w->a,n,0)||apcg_fft64(w->b,n,0)||apcg_fft64(w->d,n,0))return -1;
    for(i=0;i<n;i++){
        double ar=w->a[2*i],ai=w->a[2*i+1],dr=w->d[2*i],di=w->d[2*i+1];
        double br=w->b[2*i],bi=w->b[2*i+1];
        w->a[2*i]=ar*br+ai*bi;w->a[2*i+1]=ar*bi-ai*br;
        w->d[2*i]=dr*br+di*bi;w->d[2*i+1]=dr*bi-di*br;
    }
    if(apcg_fft64(w->a,n,1)||apcg_fft64(w->d,n,1))return -1;
    for(i=0;i<APCG_M;i++){r[i]=w->a[2*(APCG_M-1-i)];p[i]=w->d[2*(APCG_M-1-i)];}
    return 0;
#endif
}
