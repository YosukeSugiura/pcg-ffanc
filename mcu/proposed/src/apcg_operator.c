#include "apcg_operator.h"
#include "apcg_fft.h"
#include "apcg_prof.h"
#include "apcg_opt.h"
#include "apcg_rfft.h"
#include <math.h>
#include <string.h>
#if !APCG_OPT_RFFT
static void fft(double *x,int inv){(void)apcg_fft64(x,1024,inv);}
#endif

#if APCG_OPT_RFFT
/* Spectra of real signals are stored as bins 0..512 (APCG_OPT_RFFT). The product of two such spectra and the
 * inverse transform of a Hermitian product are real, so only these bins are formed. */
enum { OP_BINS = 513 };
#else
enum { OP_BINS = 1024 };
#endif

#if APCG_OPT_RFFT
static void edge_fft(apcg_operator *s,uint64_t t,double *out){
    size_t i;
    for(i=0;i<1024;i++)out[i]=(i<511&&t+i>=511)?s->history->xf[(t+i-511)%APCG_HISTORY]:0;
    (void)apcg_rfft64(out,out,1024);
}
static void edge_add(apcg_operator *s,const double *e,double sign){
    const double *rotation=apcg_fft_rotation_1024();size_t i;
    for(i=0;i<=512;i++){
        double ar=e[2*i],ai=e[2*i+1],br=s->freq[2*i],bi=s->freq[2*i+1];
        s->work[2*i]=ar*br-ai*bi;s->work[2*i+1]=ar*bi+ai*br;
    }
    (void)apcg_irfft64(s->work,s->work,1024);            /* real product-time signal in work[0..1023] */
    for(i=0;i<511;i++)s->work[i]=s->work[511+i];
    for(i=511;i<1024;i++)s->work[i]=0;
    (void)apcg_rfft64(s->work,s->work,1024);
    for(i=0;i<=512;i++){
        double cr=rotation[2*i],ci=rotation[2*i+1];
        double ar=s->work[2*i],ai=s->work[2*i+1],br=e[2*i],bi=-e[2*i+1];
        double rr=cr*ar-ci*ai,ri=cr*ai+ci*ar;
        s->acc[2*i]+=sign*(rr*br-ri*bi);s->acc[2*i+1]+=sign*(rr*bi+ri*br);
    }
}
#else
static void edge_fft(apcg_operator *s,uint64_t t,double *out){
    size_t i;memset(out,0,2048*sizeof(double));
    for(i=0;i<511;i++)if(t+i>=511)out[2*i]=s->history->xf[(t+i-511)%APCG_HISTORY];
    fft(out,0);
}
static void edge_add(apcg_operator *s,const double *e,double sign){
    const double *rotation=apcg_fft_rotation_1024();size_t i;
    for(i=0;i<1024;i++){
        double ar=e[2*i],ai=e[2*i+1],br=s->freq[2*i],bi=s->freq[2*i+1];
        s->work[2*i]=ar*br-ai*bi;s->work[2*i+1]=ar*bi+ai*br;
    }
    fft(s->work,1);
    for(i=0;i<511;i++){s->work[2*i]=s->work[2*(511+i)];s->work[2*i+1]=0;}
    memset(s->work+1022,0,2*(1024-511)*sizeof(double));fft(s->work,0);
    for(i=0;i<1024;i++){
        double cr=rotation[2*i],ci=rotation[2*i+1];
        double ar=s->work[2*i],ai=s->work[2*i+1],br=e[2*i],bi=-e[2*i+1];
        double rr=cr*ar-ci*ai,ri=cr*ai+ci*ar;
        s->acc[2*i]+=sign*(rr*br-ri*bi);s->acc[2*i+1]+=sign*(rr*bi+ri*br);
    }
}
#endif

#if APCG_OPT_EVSHARE || APCG_OPT_RFFT
/* The setup in parts (used by APCG_OPT_EVSHARE and APCG_OPT_RFFT). The spectra (cf, edges, end) depend on r,
 * positions and the history only; pre depends on (meff, ridge). */
int apcg_operator_setup_spectra(apcg_operator *s,const apcg_stats *history,const double *r,
                                const uint64_t *positions,const double *coeff,size_t count){
    size_t i;uint32_t t_op=APCG_PROF_NOW();
    if(!s||!history||!r||count>APCG_OPERATOR_EDGES||(count&&(!positions||!coeff))){APCG_PROF_ADD(APCG_P_OP_SETUP,t_op);return -1;}
    s->history=history;s->edge_count=count;
#if APCG_OPT_RFFT
    /* real symmetric sequence r (r[i] at i and 1024-i): real half spectrum */
    memset(s->cf,0,1024*sizeof(double));
    for(i=0;i<512;i++)s->cf[i]=r[i];
    for(i=1;i<512;i++)s->cf[1024-i]=r[i];
    (void)apcg_rfft64(s->cf,s->cf,1024);
#else
    memset(s->cf,0,sizeof(s->cf));
    for(i=0;i<512;i++)s->cf[2*i]=r[i];
    for(i=1;i<512;i++)s->cf[2*(1024-i)]=r[i];
    fft(s->cf,0);
#endif
    for(i=0;i<count;i++){
        if(positions[i]>history->samples || (positions[i] && history->samples+511-positions[i]>APCG_HISTORY)){APCG_PROF_ADD(APCG_P_OP_SETUP,t_op);return -1;}
        s->coefficients[i]=positions[i]?coeff[i]:0;
        if(s->coefficients[i]!=0)edge_fft(s,positions[i],s->edges[i]);
    }
    edge_fft(s,history->samples,s->end);
    APCG_PROF_ADD(APCG_P_OP_SETUP,t_op);
    return 0;
}
int apcg_operator_setup_pre(apcg_operator *s,double ridge,size_t meff,const double *base512){
    size_t i;double maxv;uint32_t t_op=APCG_PROF_NOW();
    if(!s||!s->history||!isfinite(ridge)||ridge<0||!meff||meff>512){APCG_PROF_ADD(APCG_P_OP_SETUP,t_op);return -1;}
    s->ridge=ridge;s->meff=meff;
    if(meff==512){
        if(base512){for(i=0;i<OP_BINS;i++)s->pre[i]=base512[i]+ridge;}
        else{
#if APCG_OPT_RFFT
            /* window in time: inverse of cf, taper, mirror, back to the (real, symmetric) spectrum */
            memcpy(s->work,s->cf,2*OP_BINS*sizeof(double));
            (void)apcg_irfft64(s->work,s->work,1024);
            for(i=0;i<512;i++)s->work[i]*=1.0-(double)i/512;
            s->work[512]=0;
            for(i=1;i<512;i++)s->work[1024-i]=s->work[i];
            (void)apcg_rfft64(s->work,s->work,1024);
            maxv=s->work[0];for(i=1;i<=512;i++)if(s->work[2*i]>maxv)maxv=s->work[2*i];
            for(i=0;i<OP_BINS;i++)s->pre[i]=fmax(s->work[2*i],1e-9*maxv)+ridge;
#else
            memcpy(s->work,s->cf,sizeof(s->work));fft(s->work,1);
            for(i=0;i<512;i++){s->work[2*i]*=1.0-(double)i/512;s->work[2*i+1]=0;}
            s->work[1024]=s->work[1025]=0;
            for(i=1;i<512;i++){s->work[2*(1024-i)]=s->work[2*i];s->work[2*(1024-i)+1]=0;}
            fft(s->work,0);maxv=s->work[0];for(i=1;i<=512;i++)if(s->work[2*i]>maxv)maxv=s->work[2*i];
            for(i=0;i<1024;i++)s->pre[i]=fmax(s->work[2*i],1e-9*maxv)+ridge;
#endif
        }
    }else{
        maxv=s->cf[0];for(i=1;i<=512;i++)if(s->cf[2*i]>maxv)maxv=s->cf[2*i];
        for(i=0;i<OP_BINS;i++)s->pre[i]=fmax(s->cf[2*i],1e-3*maxv)+ridge;
    }
    APCG_PROF_ADD(APCG_P_OP_SETUP,t_op);
    return 0;
}
void apcg_operator_prepare(apcg_operator *s){
    size_t i;(void)s;(void)i;
#if APCG_OPT_LOOPS
    for(i=0;i<OP_BINS;i++)s->pre[i]=1.0/s->pre[i];   /* reciprocal once per setup; precondition multiplies */
#endif
}
void apcg_operator_copy_spectra(apcg_operator *s,const apcg_operator *src){
    size_t i;
    s->history=src->history;s->edge_count=src->edge_count;
    for(i=0;i<src->edge_count;i++){s->coefficients[i]=src->coefficients[i];memcpy(s->edges[i],src->edges[i],sizeof(s->edges[i]));}
    memcpy(s->cf,src->cf,sizeof(s->cf));memcpy(s->end,src->end,sizeof(s->end));
}
/* one-call setup: the spectra and the preconditioner, as the two parts above */
int apcg_operator_setup(apcg_operator *s,const apcg_stats *history,const double *r,
                        const uint64_t *positions,const double *coeff,size_t count,double ridge,size_t meff){
    if(apcg_operator_setup_spectra(s,history,r,positions,coeff,count))return -1;
    if(apcg_operator_setup_pre(s,ridge,meff,0))return -1;
    apcg_operator_prepare(s);
    return 0;
}
#else
int apcg_operator_setup(apcg_operator *s,const apcg_stats *history,const double *r,
                        const uint64_t *positions,const double *coeff,size_t count,double ridge,size_t meff){
    size_t i;double maxv;uint32_t t_op=APCG_PROF_NOW();
    if(!s||!history||!r||count>APCG_OPERATOR_EDGES||(count&&(!positions||!coeff))||
       !isfinite(ridge)||ridge<0||!meff||meff>512){APCG_PROF_ADD(APCG_P_OP_SETUP,t_op);return -1;}
#if APCG_OPT >= 1
    /* Only cf is read before it is written (fft(cf) reads imaginary parts and bin 512, which are zero). Every other
     * member is written before it is read: edges[i] and end by edge_fft, pre fully, work by memcpy or precondition,
     * acc by apply, freq by apply; coefficients and edges beyond count are never read. */
    s->history=history;s->ridge=ridge;s->meff=meff;s->edge_count=count;
    memset(s->cf,0,sizeof(s->cf));
#else
    memset(s,0,sizeof(*s));s->history=history;s->ridge=ridge;s->meff=meff;s->edge_count=count;
#endif
    for(i=0;i<512;i++)s->cf[2*i]=r[i];
    for(i=1;i<512;i++)s->cf[2*(1024-i)]=r[i];
    fft(s->cf,0);
    for(i=0;i<count;i++){
        if(positions[i]>history->samples || (positions[i] && history->samples+511-positions[i]>APCG_HISTORY)){APCG_PROF_ADD(APCG_P_OP_SETUP,t_op);return -1;}
        s->coefficients[i]=positions[i]?coeff[i]:0;
        if(s->coefficients[i]!=0)edge_fft(s,positions[i],s->edges[i]);
    }
    edge_fft(s,history->samples,s->end);
    if(meff==512){
        memcpy(s->work,s->cf,sizeof(s->work));fft(s->work,1);
        for(i=0;i<512;i++){s->work[2*i]*=1.0-(double)i/512;s->work[2*i+1]=0;}
        s->work[1024]=s->work[1025]=0;
        for(i=1;i<512;i++){s->work[2*(1024-i)]=s->work[2*i];s->work[2*(1024-i)+1]=0;}
        fft(s->work,0);maxv=s->work[0];for(i=1;i<=512;i++)if(s->work[2*i]>maxv)maxv=s->work[2*i];
        for(i=0;i<1024;i++)s->pre[i]=fmax(s->work[2*i],1e-9*maxv)+ridge;
    }else{
        maxv=s->cf[0];for(i=1;i<=512;i++)if(s->cf[2*i]>maxv)maxv=s->cf[2*i];
        for(i=0;i<1024;i++)s->pre[i]=fmax(s->cf[2*i],1e-3*maxv)+ridge;
    }
#if APCG_OPT_LOOPS
    for(i=0;i<1024;i++)s->pre[i]=1.0/s->pre[i];   /* reciprocal once per setup; pre is read only by precondition */
#endif
    APCG_PROF_ADD(APCG_P_OP_SETUP,t_op);
    return 0;
}
#endif

void apcg_operator_apply(void *state,const double *x,double *out,size_t n){
    apcg_operator *s=state;size_t i;uint32_t t_op=APCG_PROF_NOW();(void)n;
#if APCG_OPT_RFFT
    for(i=0;i<1024;i++)s->freq[i]=i<s->meff?x[i]:0;
    (void)apcg_rfft64(s->freq,s->freq,1024);
    for(i=0;i<=512;i++){
        double ar=s->cf[2*i],ai=s->cf[2*i+1],br=s->freq[2*i],bi=s->freq[2*i+1];
        s->acc[2*i]=ar*br-ai*bi;s->acc[2*i+1]=ar*bi+ai*br;
    }
    for(i=0;i<s->edge_count;i++)if(s->coefficients[i])edge_add(s,s->edges[i],s->coefficients[i]);
    edge_add(s,s->end,-1);(void)apcg_irfft64(s->acc,s->acc,1024);
    for(i=0;i<512;i++)out[i]=i<s->meff?s->acc[i]+s->ridge*x[i]:0;
#else
#if APCG_OPT_LOOPS
    for(i=0;i<1024;i++){s->freq[2*i]=i<s->meff?x[i]:0;s->freq[2*i+1]=0;}   /* every element written once */
#else
    memset(s->freq,0,sizeof(s->freq));for(i=0;i<s->meff;i++)s->freq[2*i]=x[i];
#endif
    fft(s->freq,0);
    for(i=0;i<1024;i++){
        double ar=s->cf[2*i],ai=s->cf[2*i+1],br=s->freq[2*i],bi=s->freq[2*i+1];
        s->acc[2*i]=ar*br-ai*bi;s->acc[2*i+1]=ar*bi+ai*br;
    }
    for(i=0;i<s->edge_count;i++)if(s->coefficients[i])edge_add(s,s->edges[i],s->coefficients[i]);
    edge_add(s,s->end,-1);fft(s->acc,1);
    for(i=0;i<512;i++)out[i]=i<s->meff?s->acc[2*i]+s->ridge*x[i]:0;
#endif
    APCG_PROF_ADD(APCG_P_OP_APPLY,t_op);
}
void apcg_operator_precondition(void *state,const double *x,double *out,size_t n){
    apcg_operator *s=state;size_t i;uint32_t t_op=APCG_PROF_NOW();(void)n;
#if APCG_OPT_RFFT
    for(i=0;i<1024;i++)s->work[i]=i<s->meff?x[i]:0;
    (void)apcg_rfft64(s->work,s->work,1024);
    /* pre is symmetric, so bins 0..512 determine the whole preconditioned spectrum */
#if APCG_OPT_LOOPS
    for(i=0;i<=512;i++){s->work[2*i]*=s->pre[i];s->work[2*i+1]*=s->pre[i];}
#else
    for(i=0;i<=512;i++){s->work[2*i]/=s->pre[i];s->work[2*i+1]/=s->pre[i];}
#endif
    (void)apcg_irfft64(s->work,s->work,1024);
    for(i=0;i<512;i++)out[i]=i<s->meff?s->work[i]:0;
#else
#if APCG_OPT_LOOPS
    for(i=0;i<1024;i++){s->work[2*i]=i<s->meff?x[i]:0;s->work[2*i+1]=0;}   /* every element written once */
#else
    memset(s->work,0,sizeof(s->work));
    for(i=0;i<s->meff;i++)s->work[2*i]=x[i];
#endif
    fft(s->work,0);
#if APCG_OPT_LOOPS
    for(i=0;i<1024;i++){s->work[2*i]*=s->pre[i];s->work[2*i+1]*=s->pre[i];}
#else
    for(i=0;i<1024;i++){s->work[2*i]/=s->pre[i];s->work[2*i+1]/=s->pre[i];}
#endif
    fft(s->work,1);for(i=0;i<512;i++)out[i]=i<s->meff?s->work[2*i]:0;
#endif
    APCG_PROF_ADD(APCG_P_OP_PRECOND,t_op);
}
