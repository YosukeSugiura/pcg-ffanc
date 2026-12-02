#include "apcg_screen.h"
#include <math.h>
#include <string.h>
#include "apcg_prof.h"
#include "apcg_opt.h"

/* Regularized upper incomplete gamma Q(a,x), evaluated with a convergent
 * power series or Lentz continued fraction. */
#if APCG_OPT >= 1 || APCG_OPT_CHI2
/* lga = lgamma(a), computed once per chi-square quantile by the caller (same value, same expression). */
static double gamma_q(double a,double x,double lga) {
    const double eps=2.0e-15,tiny=1.0e-300;
    double b,c,d,h,an,term,sum,ap;int i;
    if(x<=0)return 1;
    if(x<a+1.0) {
        ap=a;term=1.0/a;sum=term;
        for(i=1;i<=10000;i++){ap+=1;term*=x/ap;sum+=term;if(fabs(term)<fabs(sum)*eps)break;}
        return 1.0-sum*exp(-x+a*log(x)-lga);
    }
    b=x+1-a;c=1.0/tiny;d=1.0/fmax(fabs(b),tiny)*(b<0?-1:1);h=d;
    for(i=1;i<=10000;i++){
        an=-(double)i*((double)i-a);b+=2;d=an*d+b;if(fabs(d)<tiny)d=copysign(tiny,d);
        c=b+an/c;if(fabs(c)<tiny)c=copysign(tiny,c);d=1/d;term=d*c;h*=term;
        if(fabs(term-1)<eps)break;
    }
    return exp(-x+a*log(x)-lga)*h;
}
#else
static double gamma_q(double a,double x) {
    const double eps=2.0e-15,tiny=1.0e-300;
    double b,c,d,h,an,term,sum,ap;int i;
    if(x<=0)return 1;
    if(x<a+1.0) {
        ap=a;term=1.0/a;sum=term;
        for(i=1;i<=10000;i++){ap+=1;term*=x/ap;sum+=term;if(fabs(term)<fabs(sum)*eps)break;}
        return 1.0-sum*exp(-x+a*log(x)-lgamma(a));
    }
    b=x+1-a;c=1.0/tiny;d=1.0/fmax(fabs(b),tiny)*(b<0?-1:1);h=d;
    for(i=1;i<=10000;i++){
        an=-(double)i*((double)i-a);b+=2;d=an*d+b;if(fabs(d)<tiny)d=copysign(tiny,d);
        c=b+an/c;if(fabs(c)<tiny)c=copysign(tiny,c);d=1/d;term=d*c;h*=term;
        if(fabs(term-1)<eps)break;
    }
    return exp(-x+a*log(x)-lgamma(a))*h;
}
#endif

#if APCG_OPT_CHI2
/* Same root as the bisection below: chi-square isf at 0.01, i.e. the x with Q(df/2, x/2) = 0.01.
 * Newton iteration on log Q (derivative of Q is -(x/2)^(a-1) exp(-x/2)/Gamma(a), times 1/2), started at the
 * Wilson-Hilferty approximation. The bracket [lo,hi] of the bisection is kept: a Newton step outside it is
 * replaced by the midpoint. Stops when the step or the bracket is below 4 ulp. */
static double chi2_isf_newton(double df) {
    const double a = df/2, lga = lgamma(a), target = 0.01, lt = log(target);
    const double z = 2.3263478740408408;   /* standard normal quantile of 0.99 */
    const double wh = 1.0 - 2.0/(9.0*df) + z*sqrt(2.0/(9.0*df));
    double lo = 0, hi = fmax(1.0, df), x, q, g, dg, xn, tol;
    int i;
    while (gamma_q(a, hi/2, lga) > target) { hi *= 2; if (!isfinite(hi)) return NAN; }
    x = df*wh*wh*wh;
    if (!(x > lo && x < hi)) x = 0.5*(lo + hi);
    for (i = 0; i < 100; ++i) {
        q = gamma_q(a, x/2, lga);
        if (q > target) lo = x; else if (q < target) hi = x; else return x;
        g = log(q) - lt;
        dg = -0.5*exp((a - 1.0)*log(x/2) - x/2 - lga)/q;      /* d/dx log Q(a, x/2) */
        xn = x - g/dg;
        if (!(xn > lo && xn < hi) || !isfinite(xn)) xn = 0.5*(lo + hi);
        tol = 4.0*2.220446049250313e-16*fabs(xn);
        if (fabs(xn - x) <= tol || hi - lo <= tol) return xn;
        x = xn;
    }
    return x;
}
#endif

double apcg_screen_chi2_isf(double df) {
#if APCG_OPT_CHI2
    if(!isfinite(df)||df<=0)return NAN;
    return chi2_isf_newton(df);
#else
    double lo=0,hi,mid;int i;
#if APCG_OPT >= 1
    double lga;
    if(!isfinite(df)||df<=0)return NAN;
    hi=fmax(1.0,df);
    lga=lgamma(df/2);
    while(gamma_q(df/2,hi/2,lga)>0.01){hi*=2;if(!isfinite(hi))return NAN;}
    /* once mid equals lo or hi the bracket is fixed for all remaining iterations */
    for(i=0;i<100;i++){mid=(lo+hi)/2;if(mid==lo||mid==hi)break;if(gamma_q(df/2,mid/2,lga)>0.01)lo=mid;else hi=mid;}
#else
    if(!isfinite(df)||df<=0)return NAN;
    hi=fmax(1.0,df);
    while(gamma_q(df/2,hi/2)>0.01){hi*=2;if(!isfinite(hi))return NAN;}
    for(i=0;i<100;i++){mid=(lo+hi)/2;if(gamma_q(df/2,mid/2)>0.01)lo=mid;else hi=mid;}
#endif
    return (lo+hi)/2;
#endif
}

void apcg_screen_init(apcg_screen *state){if(state)memset(state,0,sizeof(*state));}
int apcg_screen_hop(apcg_screen *state,const double *res,uint64_t start,
                    uint64_t restart,uint64_t noise_t0,int eligible,apcg_screen_result *out) {
    double energy=0,mean=0,gm[APCG_SCREEN_HOP]={0},den,nu,ratio,thr;uint64_t lo,stop;
    size_t i,j,k,n=0,keep=0;
    if(!state||!res||!out||start>UINT64_MAX-APCG_SCREEN_HOP)return -1;
    stop=start+APCG_SCREEN_HOP;lo=stop>49*APCG_SCREEN_HOP?stop-49*APCG_SCREEN_HOP:0;
    if(restart>lo)lo=restart;
    if(noise_t0>lo)lo=noise_t0;
    for(i=0;i<state->count;i++)if(state->start[i]>=lo){
        if(keep!=i){state->start[keep]=state->start[i];state->energy[keep]=state->energy[i];
            memcpy(state->autocorr[keep],state->autocorr[i],sizeof(state->autocorr[0]));}
        keep++;
    }
    state->count=keep;
    if(keep>=APCG_SCREEN_HISTORY)return -1;
    for(i=0;i<APCG_SCREEN_HOP;i++){if(!isfinite(res[i]))return -1;energy+=res[i]*res[i];}
    energy/=APCG_SCREEN_HOP;
    out->evaluated=0;out->passed=0;out->ratio=out->dof=out->threshold=0;
    if(eligible && keep){
        for(i=0;i<keep;i++){mean+=state->energy[i];for(j=0;j<APCG_SCREEN_HOP;j++)gm[j]+=state->autocorr[i][j];}
        mean/=keep;for(j=0;j<APCG_SCREEN_HOP;j++)gm[j]/=keep;
        den=gm[0]*gm[0];for(j=1;j<APCG_SCREEN_HOP;j++)den+=2*(1.0-(double)j/APCG_SCREEN_HOP)*gm[j]*gm[j];
        nu=APCG_SCREEN_HOP*gm[0]*gm[0]/fmax(den,1e-300);
        if(nu<=0 || !isfinite(nu))return -1;
        ratio=energy/fmax(mean,1e-300);{uint32_t t_chi=APCG_PROF_NOW();double isf=apcg_screen_chi2_isf(nu);APCG_PROF_ADD(APCG_P_CHI2,t_chi);thr=isf/nu;}
        if(!isfinite(thr))return -1;
        out->evaluated=1;out->ratio=ratio;out->dof=nu;out->threshold=thr;out->passed=ratio>thr;
    }
    state->start[keep]=start;state->energy[keep]=energy;
    for(j=0;j<APCG_SCREEN_HOP;j++){
        double sum=0;for(k=0;k+j<APCG_SCREEN_HOP;k++)sum+=res[k]*res[k+j];
        state->autocorr[keep][j]=sum;
    }
    n=keep+1;state->count=n;return 0;
}
