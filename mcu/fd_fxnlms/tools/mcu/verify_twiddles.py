"""Bit-exact replay vs 7910ccb: all coefficients, errors and detection history.

On mismatch this script exits nonzero without accepting a tolerance. Caller
must revert the table change and stop; it never changes the acceptance rules.
"""
import ctypes as ct
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests'))
from test_apcg_full import SOURCES
BASE='7910ccb90c8faaddcb70242903711c4b6f6d1cbb'

def build(root,dest):
 cmd=['gcc','-std=c11','-Wall','-Wextra','-Werror','-O2','-fPIC','-shared','-I',str(root/'include'),*[str(root/'src'/n) for n in SOURCES],'-lm','-o',str(dest)]
 subprocess.run(cmd,check=True)
 l=ct.CDLL(str(dest));p=ct.POINTER(ct.c_double)
 l.apcg_full_size.restype=ct.c_size_t;l.apcg_full_init.argtypes=[ct.c_void_p]
 l.apcg_full_hop.argtypes=[ct.c_void_p,p,p,p,ct.c_size_t,p,ct.c_size_t]
 l.apcg_full_weights.argtypes=[ct.c_void_p];l.apcg_full_weights.restype=p
 l.apcg_full_signal.argtypes=[ct.c_void_p,ct.c_uint];l.apcg_full_signal.restype=p
 l.apcg_full_events.argtypes=[ct.c_void_p];l.apcg_full_events.restype=ct.c_size_t
 for name in ('apcg_full_event_stop','apcg_full_event_tau'):
  f=getattr(l,name);f.argtypes=[ct.c_void_p,ct.c_size_t];f.restype=ct.c_uint64
 l.apcg_fft64.argtypes=[p,ct.c_size_t,ct.c_int]
 return l

def main():
 out=ROOT/'results/r16b/mcu/twiddles';out.mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp);baseline=tmp/'baseline';baseline.mkdir()
  archive=subprocess.check_output(['git','archive',BASE,'src','include'],cwd=ROOT)
  with tarfile.open(fileobj=io.BytesIO(archive)) as t:t.extractall(baseline,filter='data')
  old=build(baseline,tmp/'old.so');new=build(ROOT,tmp/'new.so');p=ct.POINTER(ct.c_double)
  fft_checks=[]
  for power in range(1,14):
   n=1<<power
   for inv in (0,1):
    # Analytic nonzero and signed-zero inputs; no experiment seeds consumed.
    for kind in ('analytic','zero'):
     a=np.sin(np.arange(2*n,dtype=float)*.123) if kind=='analytic' else np.zeros(2*n)
     a[::7]=-0.0;b=a.copy()
     assert old.apcg_fft64(a.ctypes.data_as(p),n,inv)==new.apcg_fft64(b.ctypes.data_as(p),n,inv)==0
     assert a.tobytes()==b.tobytes(),('FFT',n,inv,kind)
     fft_checks.append(dict(n=n,inverse=inv,input=kind,bit_equal=True))
  rows=[];cases=[]
  for ip in sorted((ROOT/'results/r16b/mcu/continuation').glob('*_input.npz')):
   data=np.load(ip);states=[ct.create_string_buffer(l.apcg_full_size()) for l in (old,new)]
   for l,s in zip((old,new),states):l.apcg_full_init(s)
   path=np.ascontiguousarray(data['s']);shat=np.ascontiguousarray(data['shat'])
   case=ip.stem.replace('_input','')
   for h in range(312):
    x=np.ascontiguousarray(data['x'][h*128:(h+1)*128]);u=np.ascontiguousarray(data['uncontrolled'][h*128:(h+1)*128])
    outputs=[]
    for l,s in zip((old,new),states):
     rc=l.apcg_full_hop(s,x.ctypes.data_as(p),u.ctypes.data_as(p),path.ctypes.data_as(p),len(path),shat.ctypes.data_as(p),len(shat));assert rc==0,(case,h,rc)
     w=np.ctypeslib.as_array(l.apcg_full_weights(s),shape=(512,)).copy()
     e=np.ctypeslib.as_array(l.apcg_full_signal(s,1),shape=(128,)).copy()
     assert np.isfinite(w).all() and np.isfinite(e).all()
     events=[(int(l.apcg_full_event_stop(s,i)),int(l.apcg_full_event_tau(s,i))) for i in range(l.apcg_full_events(s))]
     outputs.append((w.tobytes(),e.tobytes(),events))
    assert outputs[0]==outputs[1],('closed-loop mismatch',case,h+1)
    rows.append(dict(case=case,hop=h+1,coefficients_bit_equal=True,error_bit_equal=True,detection_history_equal=True,
       coefficient_sha256=hashlib.sha256(outputs[0][0]).hexdigest(),error_sha256=hashlib.sha256(outputs[0][1]).hexdigest(),events=outputs[0][2]))
   cases.append(dict(case=case,hops=312,events=outputs[0][2],input_sha256=hashlib.sha256(ip.read_bytes()).hexdigest()))
   print('bit-identical',case,312,flush=True)
  (out/'bit_replay.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows))
  result=dict(baseline=BASE,compiler=subprocess.check_output(['gcc','--version'],text=True).splitlines()[0],hops=1248,matching=1248,mismatching=0,
   coefficient_values_compared=1248*512,error_samples_compared=1248*128,fft_checks=fft_checks,cases=cases,
   scope='Every hop: all 512 coefficients and 128 errors compared as raw float64 bytes, complete detected stop/tau history compared exactly. No tolerance.',
   tables='Per-stage prefix banks, not decimated 8192 roots; both directions retain original expression and signed zeros.',
   baseline_archive_sha256=hashlib.sha256(archive).hexdigest(),source_sha256={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [*[ROOT/'src'/s for s in SOURCES],ROOT/'include/apcg_fft.h']})
  (out/'bit_replay.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()
