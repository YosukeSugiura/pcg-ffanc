"""Export the four already-checked seed-300 closed-loop inputs as exact C doubles."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
lines=['#include "vectors.h"'];cases=[];manifest=[]
for idx,ip in enumerate(sorted((ROOT/'results/r16b/mcu/continuation').glob('*_input.npz'))):
 data=np.load(ip);name=ip.stem.replace('_input','');symbols=[]
 for key in ('x','uncontrolled','s','shat'):
  a=np.asarray(data[key],dtype='<f8');assert a.ndim==1 and np.isfinite(a).all()
  if key in ('x','uncontrolled'):a=a[:312*128]
  symbol=f'input_{idx}_{key}';symbols.append(symbol)
  lines.append(f'static const double {symbol}[{len(a)}] = {{')
  for j in range(0,len(a),8):lines.append(','.join(float(v).hex() for v in a[j:j+8])+',')
  lines.append('};')
 cases.append('{"'+name+'",'+','.join(symbols)+f',{len(data["s"])},{len(data["shat"])},312'+'}')
 comparison=json.loads(ip.with_name(name+'_comparison.json').read_text())
 manifest.append(dict(case=name,input_sha256=hashlib.sha256(ip.read_bytes()).hexdigest(),seed=300,hops=312,expected_detection_hops=comparison['detection_hops']['C'],expected_events=comparison['candidate_events'],worst_window_note='Run from hop 1; includes detection hop 63 and immediate post-detection hop 64 in S2. No injected/reset state.'))
lines+=['const apcg_input apcg_inputs[] = {'+','.join(cases)+'};',f'const size_t apcg_input_count={len(cases)};']
(args.output/'vectors.c').write_text('\n'.join(lines)+'\n')
manifest=dict(cases=manifest,vectors_c_sha256=hashlib.sha256((args.output/'vectors.c').read_bytes()).hexdigest(),binary_double_input_bytes=sum((min(len(np.load(p)[k]),312*128) if k in ('x','uncontrolled') else len(np.load(p)[k]))*8 for p in (ROOT/'results/r16b/mcu/continuation').glob('*_input.npz') for k in ('x','uncontrolled','s','shat')))
(args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(manifest['vectors_c_sha256'])
