"""Check PC/MCU replay JSON against the locked PC C run; never retunes limits."""
import argparse,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'experiments')]
import revision13_gate as gate
p=argparse.ArgumentParser(description=__doc__);p.add_argument('log',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
rows=[json.loads(l) for l in a.log.read_text().splitlines() if l.startswith('{')]
assert sum(r.get('kind')=='header' for r in rows)==1
assert rows[-1]=={'kind':'complete','cases':4}
assert not any(r.get('kind')=='error' for r in rows)
results=[]
for ip in sorted((ROOT/'results/r16b/mcu/continuation').glob('*_expected_c.npz')):
 name=ip.stem.replace('_expected_c','');expected=np.load(ip)
 hops=[r for r in rows if r.get('kind')=='hop' and r['case']==name]
 assert [r['hop'] for r in hops]==list(range(1,313))
 assert all(np.isfinite([r['tp'],r['up'],r['objective'],r['coefficient_norm']]).all() for r in hops)
 ref=[json.loads(l) for l in ip.with_name(name+'_hops.jsonl').read_text().splitlines()]
 det=[[r['hop']*128,r['tau']] for r in hops if r['detected']]
 old=json.loads(ip.with_name(name+'_comparison.json').read_text())
 det_ok=len(det)==len(old['candidate_events']) and all(abs(x[0]-y[0])<=128 and x[1]==y[1] for x,y in zip(det,old['candidate_events']))
 branch_ok=True
 def compress(v):return [x for i,x in enumerate(v) if not i or v[i-1]!=x]
 if len(det)!=len(old['candidate_events']):branch_ok=False
 for j,(current,expected_event) in enumerate(zip(det,old['candidate_events'])):
  end_current=det[j+1][0]//128-1 if j+1<len(det) else 312
  end_expected=old['candidate_events'][j+1][0]//128-1 if j+1<len(det) else 312
  left=[r['branch'] for r in hops[current[0]//128-1:end_current] if r['branch']!=0]
  right=[('steady','weighted','nested').index(r['branch']) for r in ref[expected_event[0]//128-1:end_expected] if r['branch']!='steady']
  branch_ok=branch_ok and compress(left)==compress(right)
 if not det:branch_ok=branch_ok and all(r['branch']==0 for r in hops)
 def metrics(tp,up):return gate.R.metrics_of(dict(method='A-PCG-C',noise=name.split('_')[1],scen='S8 stationary' if '_S8_' in name else 'S2 src 30cm',seed=300,flag_stable=True,tp=tp,up=up,hops_full=312))
 assert max(r['coefficient_norm'] for r in hops)<=1000
 new=metrics([r['tp'] for r in hops],[r['up'] for r in hops]);oldm=metrics(expected['tp'].tolist(),expected['up'].tolist())
 delta={k:new[k]-oldm[k] for k in ('A1','A2')}
 weight=np.asarray(hops[-1]['weights']);base=expected['weights'];assert len(weight)==512
 error=float(np.linalg.norm(weight-base)/max(float(np.linalg.norm(base)),1e-300))
 data=np.load(ip.with_name(name+'_input.npz'))
 cfg=gate.R.cfg_for('A',name.split('_')[1],'S8 stationary' if '_S8_' in name else 'S2 src 30cm')
 primary,_,primary2,secondary2=gate.D.P.ism_paths(cfg,300,{})
 assert secondary2 is None
 direct=np.convolve(data['x'],primary)[:len(data['x'])]
 if '_S2_' in name:direct[8000:]=np.convolve(data['x'],primary2)[:len(direct)][8000:]
 from ffanc_norm.benchmark_metrics import classify_diagnostic_run
 stable,reason=classify_diagnostic_run([r['tp'] for r in hops],[r['up'] for r in hops],max_weight_norm=max(r['coefficient_norm'] for r in hops),max_abs_error=max(r['max_abs_error'] for r in hops),disturbance_rms=float(np.sqrt(np.mean(direct**2))))
 passed=stable and branch_ok and all(abs(v)<=.01 for v in delta.values()) and det_ok and new['fail']==oldm['fail']
 results.append(dict(case=name,difference_vs_PC_C_db=delta,events=det,detection_ok=det_ok,branches_equal=branch_ok,stable=stable,stability_reason=reason,final_weights_bit_equal=weight.astype('<f8').tobytes()==base.astype('<f8').tobytes(),final_coefficient_relative_error=error,passed=passed))
assert len([r for r in rows if r.get('kind')=='hop'])==1248
out=dict(clock=next(r['clock'] for r in rows if r['kind']=='header'),rows=1248,cases=results,passed=all(r['passed'] for r in results),scope='This comparison is vs locked PC C, not a replacement for the C-vs-Python results or its known S8 AR1 exceedance.')
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2)+'\n')
if not out['passed']:raise SystemExit(1)
print(json.dumps(out))
