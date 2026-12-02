#include "apcg_sandwich.h"
#include "apcg_fft.h"
#include <math.h>
#include <string.h>

static void transform(double *a,size_t n,int inverse){(void)apcg_fft64(a,n,inverse);}
static void mult(double *out,const double *a,const double *b,size_t n,int conjugate){
    size_t k;for(k=0;k<n;k++){
        double ar=a[2*k],ai=a[2*k+1],br=b[2*k],bi=b[2*k+1];if(conjugate)ai=-ai;
        out[2*k]=ar*br-ai*bi;out[2*k+1]=ar*bi+ai*br;
    }
}
static double dot(const double *a,const double *b,size_t n){double v=0;size_t i;for(i=0;i<n;i++)v+=a[i]*b[i];return v;}
static void precondition(apcg_sandwich *s,const double *input,double *out,double eps){
    size_t i;memset(s->work,0,2*APCG_SW_N2*sizeof(double));
    for(i=0;i<APCG_SW_M;i++)s->work[2*i]=input[i];
    transform(s->work,APCG_SW_N2,0);
    for(i=0;i<APCG_SW_N2;i++){s->work[2*i]/=s->pre[i]+eps;s->work[2*i+1]/=s->pre[i]+eps;}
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
