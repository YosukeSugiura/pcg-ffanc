#include "apcg_sandwich.h"
#include "apcg_fft.h"
#include "apcg_opt.h"
#include "apcg_rfft.h"
#include <math.h>
#include <string.h>

#if !APCG_OPT_RFFT
static void transform(double *a,size_t n,int inverse){(void)apcg_fft64(a,n,inverse);}
static void mult(double *out,const double *a,const double *b,size_t n,int conjugate){
    size_t k;for(k=0;k<n;k++){
        double ar=a[2*k],ai=a[2*k+1],br=b[2*k],bi=b[2*k+1];if(conjugate)ai=-ai;
        out[2*k]=ar*br-ai*bi;out[2*k+1]=ar*bi+ai*br;
    }
}
#endif
static double dot(const double *a,const double *b,size_t n){double v=0;size_t i;for(i=0;i<n;i++)v+=a[i]*b[i];return v;}

#if APCG_OPT_RFFT
/* Real-signal form (APCG_OPT_RFFT): every signal is real and every spectrum is stored as bins 0..n/2 (in place).
 * xs and kernel hold such half spectra; pre holds bins 0..M (symmetric preconditioner, see the setup). */
static void precondition(apcg_sandwich *s,const double *input,double *out,double eps){
    size_t i;
#if APCG_OPT_LOOPS
    (void)eps;  /* pre holds 1/(pre+eps) from the setup */
#endif
    for(i=0;i<APCG_SW_N2;i++)s->work[i]=i<APCG_SW_M?input[i]:0;
    (void)apcg_rfft64(s->work,s->work,APCG_SW_N2);
    for(i=0;i<=APCG_SW_N2/2;i++){
#if APCG_OPT_LOOPS
        s->work[2*i]*=s->pre[i];s->work[2*i+1]*=s->pre[i];
#else
        s->work[2*i]/=s->pre[i]+eps;s->work[2*i+1]/=s->pre[i]+eps;
#endif
    }
    (void)apcg_irfft64(s->work,s->work,APCG_SW_N2);
    for(i=0;i<APCG_SW_M;i++)out[i]=s->work[i];
}
static void apply(apcg_sandwich *s,const double *u,double *out,size_t nJ,double eps,size_t nc){
    size_t i,k;
    for(i=0;i<APCG_SW_N;i++)s->work[i]=i<APCG_SW_M?u[i]:0;
    (void)apcg_rfft64(s->work,s->work,APCG_SW_N);
    for(k=0;k<=APCG_SW_N/2;k++){
        double ar=s->work[2*k],ai=s->work[2*k+1],br=s->xs[2*k],bi=s->xs[2*k+1];
        s->work[2*k]=ar*br-ai*bi;s->work[2*k+1]=ar*bi+ai*br;
    }
    (void)apcg_irfft64(s->work,s->work,APCG_SW_N);
    for(i=0;i<nJ;i++)s->work[i]=s->work[APCG_SW_M-1+i];
    for(i=nJ;i<nc;i++)s->work[i]=0;
    (void)apcg_rfft64(s->work,s->work,nc);
    for(k=0;k<=nc/2;k++){
        double ar=s->work[2*k],ai=s->work[2*k+1],br=s->kernel[2*k],bi=s->kernel[2*k+1];
        s->work[2*k]=ar*br-ai*bi;s->work[2*k+1]=ar*bi+ai*br;
    }
    (void)apcg_irfft64(s->work,s->work,nc);
    for(i=0;i<APCG_SW_N;i++)s->aux[i]=0;
    for(i=0;i<nJ;i++)s->aux[APCG_SW_M-1+i]=s->work[i];
    (void)apcg_rfft64(s->aux,s->aux,APCG_SW_N);
    for(k=0;k<=APCG_SW_N/2;k++){                       /* conj(xs) * aux */
        double ar=s->xs[2*k],ai=-s->xs[2*k+1],br=s->aux[2*k],bi=s->aux[2*k+1];
        s->work[2*k]=ar*br-ai*bi;s->work[2*k+1]=ar*bi+ai*br;
    }
    (void)apcg_irfft64(s->work,s->work,APCG_SW_N);
    for(i=0;i<APCG_SW_M;i++)out[i]=s->work[i]+eps*u[i];
}
#else
static void precondition(apcg_sandwich *s,const double *input,double *out,double eps){
#if APCG_OPT_LOOPS
    (void)eps;  /* the reciprocal of pre+eps is in s->pre, computed by the caller */
#endif
    size_t i;memset(s->work,0,2*APCG_SW_N2*sizeof(double));
    for(i=0;i<APCG_SW_M;i++)s->work[2*i]=input[i];
    transform(s->work,APCG_SW_N2,0);
#if APCG_OPT_LOOPS
    for(i=0;i<APCG_SW_N2;i++){s->work[2*i]*=s->pre[i];s->work[2*i+1]*=s->pre[i];}   /* pre holds 1/(pre+eps) */
#else
    for(i=0;i<APCG_SW_N2;i++){s->work[2*i]/=s->pre[i]+eps;s->work[2*i+1]/=s->pre[i]+eps;}
#endif
    transform(s->work,APCG_SW_N2,1);for(i=0;i<APCG_SW_M;i++)out[i]=s->work[2*i];
}
static void apply(apcg_sandwich *s,const double *u,double *out,size_t nJ,double eps,size_t nc){
    size_t i;
    memset(s->work,0,sizeof(s->work));for(i=0;i<APCG_SW_M;i++)s->work[2*i]=u[i];
    transform(s->work,APCG_SW_N,0);mult(s->work,s->xs,s->work,APCG_SW_N,0);
    transform(s->work,APCG_SW_N,1);
    for(i=0;i<nJ;i++)s->work[2*i]=s->work[2*(APCG_SW_M-1+i)];
    for(i=0;i<nJ;i++)s->work[2*i+1]=0;
    memset(s->work+2*nJ,0,2*(APCG_SW_N-nJ)*sizeof(double));
    transform(s->work,nc,0);mult(s->work,s->kernel,s->work,nc,0);
    transform(s->work,nc,1);
    memset(s->aux,0,sizeof(s->aux));for(i=0;i<nJ;i++)s->aux[2*(APCG_SW_M-1+i)]=s->work[2*i];
    transform(s->aux,APCG_SW_N,0);mult(s->work,s->xs,s->aux,APCG_SW_N,1);
    transform(s->work,APCG_SW_N,1);
    for(i=0;i<APCG_SW_M;i++)out[i]=s->work[2*i]+eps*u[i];
}
#endif
int apcg_sandwich_q(apcg_sandwich *s,const double *seg,size_t nJ,
                    const double *gam,const double *cpre,const double *g,
                    double threshold,size_t maxit,double *q,size_t *iterations){
    return apcg_sandwich_q_cv(s,seg,nJ,gam,cpre,g,threshold,maxit,0,q,iterations);
}
int apcg_sandwich_q_cv(apcg_sandwich *s,const double *seg,size_t nJ,
                       const double *gam,const double *cpre,const double *g,
                       double threshold,size_t maxit,int cv_short,double *q,size_t *iterations){
    size_t i,it,nc=APCG_SW_N;double maxpre,mean=0,eps,rz;
    if(!s||!seg||!gam||!cpre||!g||!q||!iterations||!nJ||nJ>APCG_SW_JMAX||!isfinite(threshold))return -1;
    /* X2 (sw_cv_short): C v on the shortest power of two >= nJ + K - 1 (K = 128 lags) */
    if(cv_short){nc=1;while(nc<nJ+APCG_SW_H-1)nc*=2;}
    memset(s,0,sizeof(*s));
#if APCG_OPT_RFFT
    /* real signals in place: xs, kernel and the preconditioner spectrum are half spectra (bins 0..n/2) */
    for(i=0;i<APCG_SW_M-1+nJ;i++)s->xs[i]=seg[i];
    (void)apcg_rfft64(s->xs,s->xs,APCG_SW_N);
    for(i=0;i<APCG_SW_H;i++)s->kernel[i]=gam[i];
    for(i=1;i<APCG_SW_H;i++)s->kernel[nc-i]=gam[i];
    (void)apcg_rfft64(s->kernel,s->kernel,nc);
    for(i=0;i<APCG_SW_N2;i++)s->work[i]=0;
    for(i=0;i<APCG_SW_H;i++)s->work[i]=gam[i];
    for(i=1;i<APCG_SW_H;i++)s->work[APCG_SW_N2-i]=gam[i];
    (void)apcg_rfft64(s->work,s->work,APCG_SW_N2);
    for(i=0;i<=APCG_SW_M;i++)s->pre[i]=cpre[i]*s->work[2*i];   /* pre is symmetric: bins 0..M suffice */
    maxpre=s->pre[0];for(i=1;i<=APCG_SW_M;i++)if(s->pre[i]>maxpre)maxpre=s->pre[i];
    for(i=0;i<=APCG_SW_M;i++)s->pre[i]=fmax(s->pre[i],1e-6*maxpre);
    for(i=0;i<=APCG_SW_M;i++)mean+=s->pre[i];
    eps=1e-6*mean/(APCG_SW_M+1);
#if APCG_OPT_LOOPS
    for(i=0;i<=APCG_SW_M;i++)s->pre[i]=1.0/(s->pre[i]+eps);   /* eps is fixed for this call */
#endif
#else
    for(i=0;i<APCG_SW_M-1+nJ;i++)s->xs[2*i]=seg[i];
    transform(s->xs,APCG_SW_N,0);
    for(i=0;i<APCG_SW_H;i++)s->kernel[2*i]=gam[i];
    for(i=1;i<APCG_SW_H;i++)s->kernel[2*(nc-i)]=gam[i];
    transform(s->kernel,nc,0);
    memset(s->work,0,2*APCG_SW_N2*sizeof(double));for(i=0;i<APCG_SW_H;i++)s->work[2*i]=gam[i];
    for(i=1;i<APCG_SW_H;i++)s->work[2*(APCG_SW_N2-i)]=gam[i];
    transform(s->work,APCG_SW_N2,0);
    for(i=0;i<APCG_SW_N2;i++){size_t k=i<=APCG_SW_M?i:APCG_SW_N2-i;s->pre[i]=cpre[k]*s->work[2*i];}
    maxpre=s->pre[0];for(i=1;i<=APCG_SW_M;i++)if(s->pre[i]>maxpre)maxpre=s->pre[i];
    for(i=0;i<APCG_SW_N2;i++)s->pre[i]=fmax(s->pre[i],1e-6*maxpre);
    for(i=0;i<=APCG_SW_M;i++)mean+=s->pre[i];
    eps=1e-6*mean/(APCG_SW_M+1);
#if APCG_OPT_LOOPS
    for(i=0;i<APCG_SW_N2;i++)s->pre[i]=1.0/(s->pre[i]+eps);   /* eps is fixed for this call */
#endif
#endif
    memcpy(s->res,g,sizeof(s->res));precondition(s,s->res,s->z,eps);memcpy(s->direction,s->z,sizeof(s->z));
    rz=dot(s->res,s->z,APCG_SW_M);*q=0;*iterations=0;
    for(it=0;it<maxit;it++){
        double a,rznew,beta;
        apply(s,s->direction,s->applied,nJ,eps,nc);
        a=rz/(dot(s->direction,s->applied,APCG_SW_M)+1e-300);
        for(i=0;i<APCG_SW_M;i++){s->x[i]+=a*s->direction[i];s->res[i]-=a*s->applied[i];}
        *q=dot(g,s->x,APCG_SW_M);*iterations=it+1;
        if(*q>=threshold)break;
        precondition(s,s->res,s->z,eps);rznew=dot(s->res,s->z,APCG_SW_M);
        beta=rznew/(rz+1e-300);for(i=0;i<APCG_SW_M;i++)s->direction[i]=s->z[i]+beta*s->direction[i];rz=rznew;
    }
    return 0;
}
