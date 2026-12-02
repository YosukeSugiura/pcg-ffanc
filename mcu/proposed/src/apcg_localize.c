#include "apcg_localize.h"
#include <math.h>

int apcg_localize_residual(const double *r, size_t count, uint64_t start, uint64_t *tau) {
    double sums[257],best=-INFINITY;
    uint64_t a0,stop,t;
    size_t i;
    if (!r || !tau) return -1;
    a0=start>128?start-128:0;
    if (start>UINT64_MAX-128) return -1;
    stop=start+128;
    if (count!=stop-a0 || count>256) return -1;
    sums[0]=0;
    for(i=0;i<count;i++) {
        if (!isfinite(r[i])) return -1;
        sums[i+1]=sums[i]+r[i]*r[i];
    }
    *tau=start;
    for(t=start;t<stop-8;t+=12) {
        size_t n1=(size_t)(t-a0),n2=(size_t)(stop-t);
        double s1,s2,ll;
        /* The reference requires n1>0; valid detector calls are past startup. */
        if (!n1 || !n2) return -1;
        s1=fmax(sums[n1]/n1,1e-300);s2=fmax((sums[count]-sums[n1])/n2,1e-300);
        ll=-0.5*(n1*log(s1)+n2*log(s2));
        if(ll>best){best=ll;*tau=t;}
    }
    return 0;
}
