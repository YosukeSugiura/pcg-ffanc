#!/usr/bin/env python3
"""Count executed C arithmetic/FFT/dot operations on the four locked inputs.

Uses pycparser 3.12 in a separate tooling environment. Instrumented sources live
only in a temporary build. Production arithmetic and tolerances are not changed.
"""
import ctypes as ct
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from pycparser import c_parser, c_generator
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests'),str(ROOT/'tools')]
from test_apcg_full import SOURCES, build
def configure(l):
 l.apcg_full_weights.argtypes=[ct.c_void_p];l.apcg_full_weights.restype=ct.POINTER(ct.c_double)
 l.apcg_full_branch.argtypes=[ct.c_void_p];l.apcg_full_branch.restype=ct.c_int
 l.apcg_full_events.argtypes=[ct.c_void_p];l.apcg_full_events.restype=ct.c_size_t

HEADER='''
extern unsigned long long apcg_ops[4],apcg_ffts[14][2],apcg_dots[8193],apcg_math[8];
extern unsigned long long apcg_candidate;
#define COUNT(x,k) (_Generic((x), double: ++apcg_ops[k], float: ++apcg_ops[k], default: (unsigned long long)0),(x))
'''
FAKE={
 'stddef.h':'#ifndef _FAKE_STDDEF\n#define _FAKE_STDDEF\ntypedef unsigned long size_t;\n#define NULL ((void*)0)\n#endif\n',
 'stdint.h':'#ifndef _FAKE_STDINT\n#define _FAKE_STDINT\ntypedef unsigned long uint64_t; typedef unsigned int uint32_t;\n#define UINT64_MAX 18446744073709551615UL\n#endif\n',
 'string.h':'#include <stddef.h>\nvoid *memcpy(void *,const void *,size_t); void *memset(void *,int,size_t); void *memmove(void *,const void *,size_t);\n',
 'math.h':'''double copysign(double,double); double sqrt(double); double cos(double); double sin(double); double exp(double); double log(double); double lgamma(double); double pow(double,double); double fabs(double); double fmax(double,double); double fmin(double,double);
#define NAN (__builtin_nan(""))
#define INFINITY (__builtin_inf())
#define isfinite(x) __builtin_isfinite(x)
'''}
class Instrument(c_generator.CGenerator):
 active=False
 def visit_BinaryOp(self,n):
  text=super().visit_BinaryOp(n)
  return f'COUNT(({text}),{["+","-","*","/"].index(n.op)})' if self.active and n.op in ('+','-','*','/') else text
 def visit_Assignment(self,n):
  text=super().visit_Assignment(n)
  return f'COUNT(({text}),{["+=","-=","*=","/="].index(n.op)})' if n.op in ('+=','-=','*=','/=') else text
 def visit_FuncCall(self,n):
  text=super().visit_FuncCall(n)
  names=['sqrt','cos','sin','exp','log','lgamma','pow','fabs']
  name=getattr(n.name,'name','')
  return f'((++apcg_math[{names.index(name)}]),({text}))' if name in names else text
 def visit_FuncDef(self,n):
  self.active=True
  text=super().visit_FuncDef(n);name=n.decl.name;prefix=''
  self.active=False
  if name=='apcg_fft64':prefix='size_t z=n,k=0; while(z>1){z>>=1;k++;} if(k<14)apcg_ffts[k][inverse]++;'
  if name=='dot':prefix='if(n<=8192)apcg_dots[n]++;'
  if name=='event_dot':prefix='apcg_dots[512]++;'
  return text.replace('{','{'+prefix,1) if prefix else text


def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
 out=args.output
 if out.exists() and any(out.iterdir()):parser.error('output must be empty; previous measurements are preserved')
 out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory() as td:
  tmp=Path(td);fake=tmp/'fake';fake.mkdir()
  for k,v in FAKE.items():(fake/k).write_text(v)
  generated=[]
  for name in SOURCES:
   raw=subprocess.check_output(['gcc','-E','-P','-nostdinc','-I',str(fake),'-I',str(ROOT/'include'),str(ROOT/'src'/name)],text=True)
   tree=c_parser.CParser().parse(raw,filename=name)
   code=Instrument().visit(tree)
   if name=='apcg_full.c':code=code.replace('if (scr.passed)\n  {','if (scr.passed)\n  {apcg_candidate=1;')
   dest=tmp/name;dest.write_text(HEADER+code);generated.append(dest)
  counter=tmp/'counters.c';counter.write_text('''#include <string.h>
unsigned long long apcg_ops[4],apcg_ffts[14][2],apcg_dots[8193],apcg_math[8],apcg_candidate;
void apcg_profile_reset(void){memset(apcg_ops,0,sizeof(apcg_ops));memset(apcg_ffts,0,sizeof(apcg_ffts));memset(apcg_dots,0,sizeof(apcg_dots));memset(apcg_math,0,sizeof(apcg_math));apcg_candidate=0;}
''')
  subprocess.run(['gcc','-std=c11','-O2','-fPIC','-shared',*(str(p) for p in generated),str(counter),'-lm','-o',str(tmp/'profile.so')],check=True)
  lib=ct.CDLL(str(tmp/'profile.so'));plain=build(tmp/'plain.so')
  p=ct.POINTER(ct.c_double)
  for l in (lib,plain):
   l.apcg_full_size.restype=ct.c_size_t;l.apcg_full_init.argtypes=[ct.c_void_p]
   l.apcg_full_hop.argtypes=[ct.c_void_p,p,p,p,ct.c_size_t,p,ct.c_size_t]
   l.apcg_full_signal.argtypes=[ct.c_void_p,ct.c_uint];l.apcg_full_signal.restype=p
   configure(l)
  ops=(ct.c_uint64*4).in_dll(lib,'apcg_ops');ffts=((ct.c_uint64*2)*14).in_dll(lib,'apcg_ffts')
  dots=(ct.c_uint64*8193).in_dll(lib,'apcg_dots');math=(ct.c_uint64*8).in_dll(lib,'apcg_math')
  rows=[];initializations=[]
  for ip in sorted((ROOT/'results/r16b/mcu/continuation').glob('*_input.npz')):
   data=np.load(ip);a=ct.create_string_buffer(lib.apcg_full_size());b=ct.create_string_buffer(plain.apcg_full_size());lib.apcg_profile_reset();lib.apcg_full_init(a);plain.apcg_full_init(b)
   initializations.append(dict(case=ip.stem,flops=sum(ops),math=dict(zip(('sqrt','cos','sin','exp','log','lgamma','pow','fabs'),map(int,math)))))
   path=np.ascontiguousarray(data['s']);shat=np.ascontiguousarray(data['shat'])
   for h in range(312):
    x=np.ascontiguousarray(data['x'][h*128:(h+1)*128]);u=np.ascontiguousarray(data['uncontrolled'][h*128:(h+1)*128])
    lib.apcg_profile_reset()
    for l,s in ((lib,a),(plain,b)):
     assert l.apcg_full_hop(s,x.ctypes.data_as(p),u.ctypes.data_as(p),path.ctypes.data_as(p),len(path),shat.ctypes.data_as(p),len(shat))==0
    for getter,n in (('apcg_full_weights',512),):
     assert np.ctypeslib.as_array(getattr(lib,getter)(a),shape=(n,)).tobytes()==np.ctypeslib.as_array(getattr(plain,getter)(b),shape=(n,)).tobytes()
    assert np.ctypeslib.as_array(lib.apcg_full_signal(a,1),shape=(128,)).tobytes()==np.ctypeslib.as_array(plain.apcg_full_signal(b,1),shape=(128,)).tobytes()
    det=lib.apcg_full_events(a);previous=rows[-1]['events'] if h else 0
    branch=lib.apcg_full_branch(a)
    category='detected' if det>previous else ('candidate_rejected' if ct.c_uint64.in_dll(lib,'apcg_candidate').value else ('steady','weighted','nested')[branch])
    row=dict(case=ip.stem.replace('_input',''),hop=h+1,category=category,branch=('steady','weighted','nested')[branch],events=det,
     flops=dict(zip(('add','subtract','multiply','divide'),map(int,ops))),total_flops=sum(ops),
     fft={str(1<<k):dict(forward=int(v[0]),inverse=int(v[1])) for k,v in enumerate(ffts) if any(v)},
     dots={str(n):int(v) for n,v in enumerate(dots) if v},math=dict(zip(('sqrt','cos','sin','exp','log','lgamma','pow','fabs'),map(int,math))))
    rows.append(row)
   print('profiled',ip.stem,flush=True)
  (out/'hops.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows))
  aggregate={}
  for category in ('steady','candidate_rejected','detected','weighted','nested'):
   group=[r for r in rows if r['category']==category]
   aggregate[category]=dict(hops=len(group),total_flops=sum(r['total_flops'] for r in group),
     maximum=max(group,key=lambda r:r['total_flops']) if group else None)
  result=dict(counting='Executed double/float +,-,*,/ incl compound assignments; FFT arithmetic included, not added twice. Transcendentals separate; integer/address/comparison/copy operations excluded. Diagnostic objective INCLUDED.',
   controller_state_bytes=lib.apcg_full_size(),rows=len(rows),total_flops=sum(r['total_flops'] for r in rows),categories=aggregate,
   initializations=initializations,instrumentation_control_outputs_bit_equal=True,source_sha256={n:hashlib.sha256((ROOT/'src'/n).read_bytes()).hexdigest() for n in SOURCES},
   compiler=subprocess.check_output(['gcc','--version'],text=True).splitlines()[0],tooling_python=sys.version,pycparser_version=__import__('pycparser').__version__)
  (out/'summary.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 print(result['controller_state_bytes'],result['total_flops'],flush=True)
if __name__=='__main__':main()
