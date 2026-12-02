    if(noise_t0>t0)t0=noise_t0;
#if APCG_OPT_FEATCONV
    (void)k;(void)r;
#endif
    o->nJ=(size_t)(stop-tj);
    if(stop-t0>6144 || stop-t0+APCG_M-1>APCG_HISTORY)return -1;
#if APCG_OPT >= 1
    /* every residual of [t0, stop) is computed once; the L segment is its first nL entries */
#if APCG_OPT_FEATCONV
    residuals_fft(o,s,w,t0,stop);
#else
    for(i=0;i<(size_t)(stop-t0);i++)o->residual[i]=residual_fast(s,w,t0+i);
#endif
    for(i=0;i<APCG_H;i++)o->predicted[i]=cached_residual(s,w,o->residual,t0,(size_t)(stop-t0),stop-APCG_H+i);
    a0=stop>=2*APCG_H?stop-2*APCG_H:0;o->loc_count=(size_t)(stop-a0);
    for(i=0;i<o->loc_count;i++)o->localization[i]=cached_residual(s,w,o->residual,t0,(size_t)(stop-t0),a0+i);
    lo=tj>=APCG_M-1?tj-(APCG_M-1):0;
    memset(o->segment,0,sizeof(o->segment));
    for(t=lo;t<stop;t++)o->segment[APCG_M-1-(tj-lo)+(t-lo)]=x_at(s,t);
#if APCG_OPT_FEATCONV
    corr_fft(o,s,w,t0,(size_t)(stop-t0),tj,(size_t)(stop-tj));
#else
    memset(o->g,0,sizeof(o->g));
    for(t=tj;t<stop;t++){
        /* x_at(s,t-k) is segment[t-tj+(M-1)-k] (zero before time 0, and k <= t as before) */
        const double *x=o->segment+(size_t)(t-tj)+(APCG_M-1);
        size_t kmax=t<APCG_M?(size_t)t+1:APCG_M;
        r=cached_residual(s,w,o->residual,t0,(size_t)(stop-t0),t);
        for(k=0;k<kmax;k++)o->g[k]+=r*x[-(ptrdiff_t)k];
    }
#endif
    if(tj>=t0 && tj-t0>=512) nL=(size_t)(tj-t0); else nL=(size_t)(stop-t0);
    if(!nL)return -1;
#else
    for(i=0;i<APCG_H;i++)o->predicted[i]=residual_at(s,w,stop-APCG_H+i);
    a0=stop>=2*APCG_H?stop-2*APCG_H:0;o->loc_count=(size_t)(stop-a0);
    for(i=0;i<o->loc_count;i++)o->localization[i]=residual_at(s,w,a0+i);
    lo=tj>=APCG_M-1?tj-(APCG_M-1):0;
    memset(o->segment,0,sizeof(o->segment));
    for(t=lo;t<stop;t++)o->segment[APCG_M-1-(tj-lo)+(t-lo)]=x_at(s,t);
    memset(o->g,0,sizeof(o->g));
    for(t=tj;t<stop;t++){
        r=residual_at(s,w,t);
        for(k=0;k<APCG_M&&k<=t;k++)o->g[k]+=r*x_at(s,t-k);
    }
    if(tj>=t0 && tj-t0>=512) nL=(size_t)(tj-t0); else nL=(size_t)(stop-t0);
    if(!nL)return -1;
    for(i=0;i<nL;i++)o->residual[i]=residual_at(s,w,t0+i);
#endif
#if APCG_OPT_FEATCONV
    gam_fft(o,nL);
#else
    for(k=0;k<APCG_H;k++){
        double sum=0;for(i=0;i+k<nL;i++)sum+=o->residual[i]*o->residual[i+k];
        o->gam[k]=sum/(double)nL*(1.0-(double)k/APCG_H);
    }
#endif
#if APCG_OPT_RFFT
    /* real symmetric sequence: its spectrum is real, bins 0..M are the real parts of the half spectrum */
    memset(o->work,0,APCG_FFT*sizeof(double));
    for(i=0;i<APCG_M;i++)o->work[i]=o->rmain[i];
    for(i=1;i<APCG_M;i++)o->work[APCG_FFT-i]=o->rmain[i];
    if(apcg_rfft64(o->work,o->work,APCG_FFT))return -1;
    for(i=0;i<=APCG_M;i++)o->cpre[i]=o->work[2*i]*(double)o->nJ/(double)o->nwin;
#else
    memset(o->work,0,sizeof(o->work));
    for(i=0;i<APCG_M;i++)o->work[2*i]=o->rmain[i];
    for(i=1;i<APCG_M;i++)o->work[2*(APCG_FFT-i)]=o->rmain[i];
    if(apcg_fft64(o->work,APCG_FFT,0))return -1;
    for(i=0;i<=APCG_M;i++)o->cpre[i]=o->work[2*i]*(double)o->nJ/(double)o->nwin;
#endif
    return 0;
