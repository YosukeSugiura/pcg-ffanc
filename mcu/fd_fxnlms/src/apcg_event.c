#include "apcg_event.h"
#include "apcg_event_math.h"
#include "apcg_event_weight.h"
#include "apcg_pcg.h"
#include <math.h>
#include <string.h>

static int event_stop(void *ptr,const double *x,const double *res,double rz,size_t n){
    apcg_event_solve_context *ctx=ptr;double xp=0,xr=0,xx=0,j;size_t i;
    if(!ctx->stop_enabled)return 0;
    for(i=0;i<n;i++){xp+=x[i]*ctx->p[i];xr+=x[i]*res[i];xx+=x[i]*x[i];}
    j=fmax(ctx->e0+xp-xr-ctx->op.ridge*xx,0.0);
    return rz<=0.1*512*j/fmax(ctx->n-512,1.0);
}
static int configure(apcg_event *ev,const apcg_stats *h,const double *r,
                     const uint64_t *edges,const double *coeff,size_t count,double ridge,size_t meff){
    return apcg_operator_setup(&ev->solve.op,h,r,edges,coeff,count,ridge,meff);
}
static int solve(apcg_event *ev,double *w,size_t cap){
    return apcg_pcg64(512,ev->rhs,w,ev->scratch,cap,apcg_operator_apply,
                      apcg_operator_precondition,event_stop,&ev->solve);
}
void apcg_event_init(apcg_event *ev){if(ev)memset(ev,0,sizeof(*ev));}
int apcg_event_start(apcg_event *ev,const apcg_stats *h,uint64_t t0,uint64_t tau,
                     const double *w,const apcg_screen *screen){
    size_t i,n=0;double mean=0;uint64_t edge[3];double coeff[3]={1,-1,1};
    if(!ev||!h||!w||!screen||t0>tau||tau>=h->samples)return -1;
    apcg_event_init(ev);ev->tau=tau;ev->t0_start=t0;ev->nA0=(size_t)(tau-t0);
    if(apcg_range_stats(h,tau,h->samples,&ev->range,ev->rB,ev->pB,&ev->eB))return -1;
    if(apcg_range_stats(h,t0,h->samples,&ev->range,ev->rmain,ev->pmain,&ev->emain))return -1;
    for(i=0;i<screen->count;i++)if(screen->start[i]+128<=tau){mean+=screen->energy[i];n++;}
    if(n)mean/=n;else mean=fmax(ev->emain/fmax((double)(h->samples-t0),1),1e-300);
    ev->sA2=mean/(1.0+512.0/fmax((double)ev->nA0-512.0,1.0));
    memcpy(ev->wA,w,sizeof(ev->wA));memcpy(ev->wB,w,sizeof(ev->wB));
    if(ev->nA0){
        for(i=0;i<512;i++){ev->rwork[i]=ev->rmain[i]-ev->rB[i];ev->rhs[i]=-(ev->pmain[i]-ev->pB[i]);}
        edge[0]=t0;edge[1]=tau;edge[2]=h->samples;
        if(configure(ev,h,ev->rwork,edge,coeff,3,.001*ev->rwork[0]+1e-30,512))return -1;
        ev->solve.stop_enabled=0;ev->iterations=solve(ev,ev->wA,16);
        if(ev->iterations<0)return -1;
    }
    ev->active=1;return 0;
}
int apcg_event_weighted(apcg_event *ev,const apcg_stats *h,uint64_t t0,double *w){
    uint64_t edges[2];double coeff[2],ridge,rw,ew,gamma;size_t nA,nB,i,cap;
    apcg_event_weight_result par;
    if(!ev||!ev->active||!h||!w||t0>ev->tau||ev->tau>=h->samples)return -1;
    nA=(size_t)(ev->tau-t0);nB=(size_t)(h->samples-ev->tau);
    if(nB>=1024)return -2; /* nested path not implemented */
    if(apcg_range_stats(h,ev->tau,h->samples,&ev->range,ev->rB,ev->pB,&ev->eB) ||
       apcg_range_stats(h,t0,h->samples,&ev->range,ev->rmain,ev->pmain,&ev->emain))return -1;
    edges[0]=ev->tau;coeff[0]=1;
    if(nB>640){
        if(!ev->plug){memcpy(ev->wB,w,sizeof(ev->wB));ev->plug=1;}
        if(configure(ev,h,ev->rB,edges,coeff,1,.001*ev->rB[0]+1e-30,512))return -1;
        for(i=0;i<512;i++){ev->rhs[i]=-ev->pB[i];ev->solve.p[i]=ev->pB[i];}
        ev->solve.e0=ev->eB;ev->solve.n=(double)nB;ev->solve.stop_enabled=nB>=1024;
        ev->iterations=solve(ev,ev->wB,64);if(ev->iterations<0)return -1;
    }
    if(configure(ev,h,ev->rB,edges,coeff,1,0,512))return -1;
    if(apcg_event_weight_parameters(512,128,nA,ev->nA0,nB,ev->wA,ev->wB,ev->pB,ev->eB,ev->sA2,
        apcg_operator_apply,&ev->solve.op,ev->tmp,&par))return -1;
    ev->alpha=par.alpha;
    for(i=0;i<512;i++){
        ev->rwork[i]=par.alpha*ev->rmain[i]+(1-par.alpha)*ev->rB[i];
        ev->rhs[i]=-(par.alpha*ev->pmain[i]+(1-par.alpha)*ev->pB[i]);
    }
    edges[0]=t0;edges[1]=ev->tau;coeff[0]=par.alpha;coeff[1]=1-par.alpha;
    ridge=.001*ev->rmain[0]+1e-30;
    rw=ridge*(par.alpha*(ev->rmain[0]-ev->rB[0])+ev->rB[0])/fmax(ev->rmain[0],1e-300)+1e-30;
    if(!par.full_order&&nA){
        if(apcg_event_tail(512,par.meff,par.alpha,nA,nB,ev->wA,ev->tail,&gamma))return -1;
        if(configure(ev,h,ev->rwork,edges,coeff,2,0,512))return -1;
        apcg_operator_apply(&ev->solve.op,ev->tail,ev->tmp,512);
        for(i=0;i<512;i++)ev->rhs[i]-=ev->tmp[i];
    }else memset(ev->tail,0,sizeof(ev->tail));
    if(configure(ev,h,ev->rwork,edges,coeff,2,rw,par.meff))return -1;
    ew=par.alpha*(ev->emain-ev->eB)+ev->eB;
    for(i=0;i<512;i++){ev->solve.p[i]=-ev->rhs[i];if(i>=par.meff)w[i]=0;}
    ev->solve.e0=ew;ev->solve.n=par.neff;ev->solve.stop_enabled=par.full_order&&par.neff>=1024;
    cap=nB<=768?16:(nB<=3072?8:4);ev->iterations=solve(ev,w,cap);if(ev->iterations<0)return -1;
    for(i=0;i<512;i++)w[i]+=ev->tail[i];
    return 0;
}

size_t apcg_event_size(void){return sizeof(apcg_event);}
const double *apcg_event_anchor(const apcg_event *ev){return ev?ev->wA:0;}
double apcg_event_alpha(const apcg_event *ev){return ev?ev->alpha:NAN;}

const double *apcg_event_postfit(const apcg_event *ev){return ev?ev->wB:0;}

static double event_dot(const double *a,const double *b){
    size_t i;double sum=0;for(i=0;i<512;i++)sum+=a[i]*b[i];return sum;
}
static int apcg_event_nested(apcg_event *ev,const apcg_stats *h,double *w){
    static const size_t orders[4]={64,128,256,512};
    const double coeff[1]={1};uint64_t edges[1]={ev->tau};
    size_t i,j,nB=(size_t)(h->samples-ev->tau),cap=nB<=3072?8:4;
    double rid,sigma2,rss,e_r0;int first=!ev->nested_on;
    if(nB<1024)return -1;
    if(apcg_range_stats(h,ev->tau,h->samples,&ev->range,ev->rB,ev->pB,&ev->eB))return -1;
    if(first){for(i=0;i<512;i++)ev->solutions[3][i]=w[i]-ev->wA[i];ev->nested_on=1;}
    if(configure(ev,h,ev->rB,edges,coeff,1,0,512))return -1;
    apcg_operator_apply(&ev->solve.op,ev->wA,ev->gbw0,512);
    for(i=0;i<512;i++)ev->g0[i]=ev->pB[i]+ev->gbw0[i];
    e_r0=ev->eB+2*event_dot(ev->wA,ev->pB)+event_dot(ev->wA,ev->gbw0);
    rid=.001*ev->rB[0]+1e-30;
    for(j=0;j<4;j++){
        double *current=ev->solutions[j];
        if(first && j<3){
            const double *initial=j?ev->solutions[j-1]:ev->solutions[3];
            memcpy(current,initial,512*sizeof(double));
        }
        for(i=orders[j];i<512;i++)current[i]=0;
        if(configure(ev,h,ev->rB,edges,coeff,1,rid,orders[j]))return -1;
        for(i=0;i<512;i++){ev->rhs[i]=i<orders[j]?-ev->g0[i]:0;ev->solve.p[i]=ev->g0[i];}
        ev->solve.n=(double)nB;ev->solve.e0=e_r0;ev->solve.stop_enabled=(j==3);
        ev->iterations=solve(ev,current,cap);if(ev->iterations<0)return -1;
        ev->nested_iterations[j]=(size_t)ev->iterations;
    }
    for(i=0;i<512;i++)ev->wbf[i]=ev->wA[i]+ev->solutions[3][i];
    if(configure(ev,h,ev->rB,edges,coeff,1,0,512))return -1;
    apcg_operator_apply(&ev->solve.op,ev->wbf,ev->tmp,512);
    rss=fmax(ev->eB+2*event_dot(ev->wbf,ev->pB)+event_dot(ev->wbf,ev->tmp),1e-300);
    sigma2=rss/(nB-512);
    for(j=0;j<4;j++){
        for(i=0;i<512;i++)ev->delta[i]=ev->solutions[j][i]-(j?ev->solutions[j-1][i]:0.0);
        apcg_operator_apply(&ev->solve.op,ev->delta,ev->gdelta[j],512);
    }
    return apcg_event_stein(512,4,orders,sigma2,ev->wA,&ev->solutions[0][0],&ev->gdelta[0][0],w,ev->lambdas);
}
int apcg_event_update(apcg_event *ev,const apcg_stats *history,uint64_t t0,double *w){
    if(!ev||!ev->active||!history||!w)return -1;
    if(t0>=ev->tau){ev->active=0;return 1;}
    if(history->samples<=ev->tau)return -1;
    if(history->samples-ev->tau>=1024)return apcg_event_nested(ev,history,w);
    return apcg_event_weighted(ev,history,t0,w);
}
