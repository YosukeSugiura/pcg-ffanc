#include "apcg_full.h"
#include "apcg_fft.h"
#include "platform.h"
#include "vectors.h"
#include <math.h>
#include <stdio.h>
#include <string.h>
#ifndef APCG_DUMP_WEIGHTS
#define APCG_DUMP_WEIGHTS 0
#endif
#ifdef APCG_MCU
#define SDRAM __attribute__((section(".apcg_sdram"),aligned(32)))
#else
#define SDRAM
#endif
static SDRAM apcg_full state;
static SDRAM double input_x[312*128],input_u[312*128],path[2048],shat[2048];
static SDRAM double fft_work[2*8192],left[1024],right[1024];
static SDRAM volatile double product[1024];
static volatile double sink;
static void weights(void){size_t i;printf(",\"weights\":[");for(i=0;i<512;i++)printf("%s%.17g",i?",":"",state.controller.w[i]);printf("]");}
static void microbench(void){
 const size_t sizes[]={256,1024,2048,8192};size_t k,i;int inverse;uint64_t a,b;
 for(i=0;i<1024;i++){left[i]=sin(.03*(double)i);right[i]=cos(.02*(double)i);}
 for(k=0;k<4;k++)for(inverse=0;inverse<=1;inverse++){
  for(i=0;i<2*sizes[k];i++)fft_work[i]=sin((double)i*.01);
  a=apcg_clock();if(apcg_fft64(fft_work,sizes[k],inverse))return;b=apcg_clock();sink=fft_work[0];
  printf("{\"kind\":\"micro\",\"op\":\"fft\",\"n\":%zu,\"inverse\":%d,\"ticks\":%llu}\n",sizes[k],inverse,(unsigned long long)(b-a));
 }
 for(i=0;i<1024;i++){left[i]=sin((double)i);right[i]=cos((double)i);}
 a=apcg_clock();for(i=0;i<512;i++){product[2*i]=left[2*i]*right[2*i]-left[2*i+1]*right[2*i+1];product[2*i+1]=left[2*i]*right[2*i+1]+left[2*i+1]*right[2*i];}b=apcg_clock();sink=product[0];
 printf("{\"kind\":\"micro\",\"op\":\"complex_multiply\",\"n\":512,\"ticks\":%llu}\n",(unsigned long long)(b-a));
 a=apcg_clock();{double z=0;for(i=0;i<512;i++)z+=left[i]*right[i];sink=z;}b=apcg_clock();
 printf("{\"kind\":\"micro\",\"op\":\"dot\",\"n\":512,\"ticks\":%llu}\n",(unsigned long long)(b-a));
}
int main(void){
 size_t c,h,i;uint64_t begin,end,overhead,table_init_ticks;
 apcg_board_init();begin=apcg_clock();apcg_fft_init();end=apcg_clock();table_init_ticks=end-begin;
 begin=apcg_clock();end=apcg_clock();overhead=end-begin;
 printf("{\"kind\":\"header\",\"clock\":\"%s\",\"timer_overhead_ticks\":%llu,\"state_bytes\":%zu,\"double_bytes\":%zu,\"core_clock_hz\":%u,\"table_bytes\":%zu,\"table_init_ticks\":%llu}\n",apcg_clock_unit(),(unsigned long long)overhead,sizeof(state),sizeof(double),apcg_core_clock_hz(),apcg_fft_table_bytes(),(unsigned long long)table_init_ticks);
 microbench();
 for(c=0;c<apcg_input_count;c++){
  const apcg_input *v=&apcg_inputs[c];
  if(v->hops!=312||v->ns>2048||v->nhat>2048)return 2;
  memcpy(input_x,v->x,sizeof(input_x));memcpy(input_u,v->uncontrolled,sizeof(input_u));memcpy(path,v->s,v->ns*sizeof(double));memcpy(shat,v->shat,v->nhat*sizeof(double));
  apcg_full_init(&state);
  for(h=0;h<v->hops;h++){
   double tp=0,up=0,norm=0,max_abs_error=0;size_t prior=state.event_count;int rc;
   begin=apcg_clock();rc=apcg_full_hop(&state,input_x+h*128,input_u+h*128,path,v->ns,shat,v->nhat);end=apcg_clock();
   if(rc){printf("{\"kind\":\"error\",\"case\":\"%s\",\"hop\":%zu,\"rc\":%d}\n",v->name,h+1,rc);return 2;}
   for(i=0;i<128;i++){if(!isfinite(state.e[i]))return 2;if(fabs(state.e[i])>max_abs_error)max_abs_error=fabs(state.e[i]);tp+=state.e[i]*state.e[i];up+=input_u[h*128+i]*input_u[h*128+i];}
   for(i=0;i<512;i++){if(!isfinite(state.controller.w[i]))return 2;norm+=state.controller.w[i]*state.controller.w[i];}
   if(!isfinite(state.objective))return 2;
   printf("{\"kind\":\"hop\",\"case\":\"%s\",\"hop\":%zu,\"ticks\":%llu,\"tp\":%.17g,\"up\":%.17g,\"coefficient_norm\":%.17g,\"max_abs_error\":%.17g,\"objective\":%.17g,\"iterations\":%d,\"branch\":%d,\"detected\":%d,\"tau\":%llu",v->name,h+1,(unsigned long long)(end-begin),tp/128,up/128,sqrt(norm),max_abs_error,state.objective,state.iterations,state.branch,state.event_count>prior,(unsigned long long)(state.event_count>prior?state.detected_tau[state.event_count-1]:0));
   if(APCG_DUMP_WEIGHTS||h+1==v->hops)weights();
   printf("}\n");
  }
 }
 printf("{\"kind\":\"complete\",\"cases\":%zu}\n",apcg_input_count);return 0;
}
