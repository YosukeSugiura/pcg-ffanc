#include "apcg_operator.h"
#include "apcg_fft.h"
#include <math.h>
#include <string.h>
static void fft(double *x,int inv){(void)apcg_fft64(x,1024,inv);}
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
int apcg_operator_setup(apcg_operator *s,const apcg_stats *history,const double *r,
                        const uint64_t *positions,const double *coeff,size_t count,double ridge,size_t meff){
    size_t i;double maxv;
    if(!s||!history||!r||count>APCG_OPERATOR_EDGES||(count&&(!positions||!coeff))||
       !isfinite(ridge)||ridge<0||!meff||meff>512)return -1;
    memset(s,0,sizeof(*s));s->history=history;s->ridge=ridge;s->meff=meff;s->edge_count=count;
    for(i=0;i<512;i++)s->cf[2*i]=r[i];
    for(i=1;i<512;i++)s->cf[2*(1024-i)]=r[i];
    fft(s->cf,0);
    for(i=0;i<count;i++){
        if(positions[i]>history->samples || (positions[i] && history->samples+511-positions[i]>APCG_HISTORY))return -1;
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
    return 0;
}
void apcg_operator_apply(void *state,const double *x,double *out,size_t n){
    apcg_operator *s=state;size_t i;(void)n;
    memset(s->freq,0,sizeof(s->freq));for(i=0;i<s->meff;i++)s->freq[2*i]=x[i];fft(s->freq,0);
    for(i=0;i<1024;i++){
        double ar=s->cf[2*i],ai=s->cf[2*i+1],br=s->freq[2*i],bi=s->freq[2*i+1];
        s->acc[2*i]=ar*br-ai*bi;s->acc[2*i+1]=ar*bi+ai*br;
    }
    for(i=0;i<s->edge_count;i++)if(s->coefficients[i])edge_add(s,s->edges[i],s->coefficients[i]);
    edge_add(s,s->end,-1);fft(s->acc,1);
    for(i=0;i<512;i++)out[i]=i<s->meff?s->acc[2*i]+s->ridge*x[i]:0;
}
void apcg_operator_precondition(void *state,const double *x,double *out,size_t n){
    apcg_operator *s=state;size_t i;(void)n;memset(s->work,0,sizeof(s->work));
    for(i=0;i<s->meff;i++)s->work[2*i]=x[i];
    fft(s->work,0);
    for(i=0;i<1024;i++){s->work[2*i]/=s->pre[i];s->work[2*i+1]/=s->pre[i];}
    fft(s->work,1);for(i=0;i<512;i++)out[i]=i<s->meff?s->work[2*i]:0;
}
