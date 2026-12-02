#include "apcg_metrics.h"
#include <math.h>

static int nr(const double *tp,const double *up,size_t a,size_t b,double *out) {
    double t=0.0,u=0.0;size_t i;
    if (a>=b) return -1;
    for(i=a;i<b;++i) {
        if(!isfinite(tp[i]) || !isfinite(up[i]) || tp[i]<0 || up[i]<0) return -1;
        t+=tp[i];u+=up[i];
    }
    if(t<=0 || u<=0)return -1;
    *out=10.0*log10(t/u);return 0;
}
int apcg_metrics_abrupt(const double *tp,const double *up,size_t hops,
                        int stationary,int failed,size_t stop_hop,
                        size_t one_second_hops_floor,double *a1,double *a2) {
    size_t a,b,c,d;
    if(!tp || !up || !a1 || !a2 || (stationary!=0 && stationary!=1) || (failed!=0 && failed!=1))return -1;
    if(failed){*a1=0;*a2=0;return 0;}
    if(stationary){
        if(hops<32 || one_second_hops_floor>hops)return -1;
        a=0;b=32;c=hops-one_second_hops_floor;d=hops;
    }else{
        if(stop_hop>hops || hops-stop_hop<32)return -1;
        a=stop_hop;b=stop_hop+32;c=b;d=hops;
    }
    if(nr(tp,up,a,b,a1) || nr(tp,up,c,d,a2))return -1;
    return 0;
}
