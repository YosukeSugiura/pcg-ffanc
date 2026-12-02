#include "apcg_full.h"
#include "apcg_fft.h"
#include "apcg_localize.h"
#include "apcg_pcg.h"
#include <math.h>
#include <string.h>
static int stat_stop(void *p,const double *x,const double *res,double rz,size_t n){
    apcg_event_solve_context *ctx=p;double xp=0,xr=0,xx=0;size_t i;
    if(!ctx->stop_enabled)return 0;
    for(i=0;i<n;i++){xp+=x[i]*ctx->p[i];xr+=x[i]*res[i];xx+=x[i]*x[i];}
    return rz<=0.1*512*fmax(ctx->e0+xp-xr-ctx->op.ridge*xx,0)/fmax(ctx->n-512,1);
}
static int pooled_solve(apcg_full *s,uint64_t t0,int refine){
    apcg_event_solve_context *c=&s->event.solve;size_t i,n=s->features.nwin,meff,cap;uint64_t edge[1]={t0};double coef[1]={1};
    meff=refine?512:(n<1024?n/2:512);if(!meff)meff=1;
    cap=refine?8:(n<=768?16:(n>3072?4:8));
    if(apcg_operator_setup(&c->op,&s->controller.stats,s->features.rmain,edge,coef,1,
                           .001*s->features.rmain[0]+1e-30,meff))return -1;
    for(i=0;i<512;i++){
        s->rhs[i]=i<meff?-s->features.pmain[i]:0;c->p[i]=s->features.pmain[i];
        if(i>=meff)s->controller.w[i]=0;
    }
    c->e0=s->features.emain;c->n=(double)n;c->stop_enabled=!refine&&n>=1024;
    return apcg_pcg64(512,s->rhs,s->controller.w,s->pcg_work,cap,apcg_operator_apply,
                      apcg_operator_precondition,stat_stop,c);
}
void apcg_full_init(apcg_full *s){apcg_fft_init();if(s)memset(s,0,sizeof(*s));}
int apcg_full_hop(apcg_full *s,const double *x,const double *uncontrolled,
                  const double *path,size_t ns,const double *shat,size_t nhat){
    uint64_t start,stop,t0,tau;double q,m0,rho;size_t its;int eligible,rc,window_changed=0;apcg_screen_result scr;
    if(!s)return -1;
    start=s->controller.stats.samples;
    if(apcg_signal_hop(&s->signal,x,uncontrolled,s->controller.w,path,ns,shat,nhat,s->y,s->e,s->xf,s->dhat))return -1;
    if(apcg_steady_add(&s->controller,s->xf,s->dhat))return -1;
    stop=s->controller.stats.samples;t0=stop>6144?stop-6144:0;if(s->restart>t0)t0=s->restart;
    if(s->event.active&&t0>=s->event.tau)s->event.active=0;
    if(apcg_detect_features_window(&s->features,&s->controller.stats,s->controller.w,s->noise_t0,s->restart))return -1;
    eligible=(stop-s->restart>=1280 && stop-s->noise_t0>=1280);
    if(apcg_screen_hop(&s->detector.screen,s->features.predicted,start,s->restart,s->noise_t0,eligible,&scr))return -1;
    s->detected=0;s->score=0;
    if(scr.passed){
        int was_event=s->event.active;
        if(was_event)memcpy(s->old_w,s->controller.w,sizeof(s->old_w));
        rc=pooled_solve(s,t0,1);if(rc<0)return -1;
        if(apcg_detect_features_window(&s->features,&s->controller.stats,s->controller.w,s->noise_t0,s->restart))return -1;
        rho=fmax(1.0-(double)s->features.nJ/s->features.nwin,1e-3);
        m0=512.0*rho*s->features.nwin/fmax((double)s->features.nwin-512,1);
        if(apcg_sandwich_q(&s->detector.sandwich,s->features.segment,s->features.nJ,s->features.gam,
                           s->features.cpre,s->features.g,1.3595193572942847*m0,16,&q,&its))return -1;
        s->score=q;
        if(q>=1.3595193572942847*m0){
            if(apcg_localize_residual(s->features.localization,s->features.loc_count,start,&tau))return -1;
            if(s->event_count>=APCG_FULL_MAX_EVENTS)return -1;
            if(was_event&&s->event.tau>t0){s->restart=s->event.tau;t0=s->restart;window_changed=1;}
            if(apcg_event_start(&s->event,&s->controller.stats,t0,tau,s->controller.w,&s->detector.screen))return -1;
            if(was_event)memcpy(s->controller.w,s->old_w,sizeof(s->old_w));
            s->noise_t0=tau;s->detected_stop[s->event_count]=stop;s->detected_tau[s->event_count]=tau;s->event_count++;s->detected=1;
        }else if(was_event)memcpy(s->controller.w,s->old_w,sizeof(s->old_w));
    }
    if(s->event.active){
        rc=apcg_event_update(&s->event,&s->controller.stats,t0,s->controller.w);
        if(rc)return -1;
        s->branch=s->event.nested_on?2:1;s->iterations=s->event.iterations;
    }else{
        rc=pooled_solve(s,t0,0);if(rc<0)return -1;s->branch=0;s->iterations=rc;
    }
    if(window_changed && apcg_detect_features_window(&s->features,&s->controller.stats,s->controller.w,s->noise_t0,s->restart))return -1;
    /* Objective is a diagnostic and is never used to decide acceptance. */
    {
        uint64_t edge[1]={t0};double co[1]={1};size_t i;double v=0;
        if(apcg_operator_setup(&s->event.solve.op,&s->controller.stats,s->features.rmain,edge,co,1,0,512))return -1;
        apcg_operator_apply(&s->event.solve.op,s->controller.w,s->rhs,512);
        for(i=0;i<512;i++)v+=2*s->controller.w[i]*s->features.pmain[i]+s->controller.w[i]*s->rhs[i];
        s->objective=s->features.emain+v;
    }
    return 0;
}
size_t apcg_full_size(void){return sizeof(apcg_full);}
const double *apcg_full_signal(const apcg_full *s,unsigned index){if(!s)return 0;switch(index){case 0:return s->y;case 1:return s->e;case 2:return s->xf;case 3:return s->dhat;default:return 0;}}
const double *apcg_full_weights(const apcg_full *s){return s?s->controller.w:0;}
size_t apcg_full_events(const apcg_full *s){return s?s->event_count:0;}
uint64_t apcg_full_event_stop(const apcg_full *s,size_t i){return s&&i<s->event_count?s->detected_stop[i]:0;}
uint64_t apcg_full_event_tau(const apcg_full *s,size_t i){return s&&i<s->event_count?s->detected_tau[i]:0;}
int apcg_full_branch(const apcg_full *s){return s?s->branch:-1;}
int apcg_full_iterations(const apcg_full *s){return s?s->iterations:-1;}
double apcg_full_objective(const apcg_full *s){return s?s->objective:NAN;}
