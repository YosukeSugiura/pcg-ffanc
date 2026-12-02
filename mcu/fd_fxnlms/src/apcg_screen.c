#include "apcg_screen.h"
#include <math.h>
#include <string.h>

/* Regularized upper incomplete gamma Q(a,x), evaluated with a convergent
 * power series or Lentz continued fraction. */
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

double apcg_screen_chi2_isf(double df) {
    double lo=0,hi,mid;int i;
    if(!isfinite(df)||df<=0)return NAN;
    hi=fmax(1.0,df);
    while(gamma_q(df/2,hi/2)>0.01){hi*=2;if(!isfinite(hi))return NAN;}
    for(i=0;i<100;i++){mid=(lo+hi)/2;if(gamma_q(df/2,mid/2)>0.01)lo=mid;else hi=mid;}
    return (lo+hi)/2;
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
        ratio=energy/fmax(mean,1e-300);thr=apcg_screen_chi2_isf(nu)/nu;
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
