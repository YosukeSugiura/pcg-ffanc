"""Rule 16b fixed-rule plumbing; smoke and tuning authorization are separate."""
import argparse
import hashlib
import json
import platform
import os
import subprocess
import sys
from pathlib import Path
import numpy as np
import revision16_pipeline as P
from revision16b_meter import DetectorMeter
ROOT = Path(__file__).resolve().parents[1]
DROWS = ('D1 FD-FxNLMS + det', 'D2 switching FD-FxNLMS + det', 'D3 FDKF + det', 'D4 FD-FxNLMS + CUSUM')
RULE_SHA256 = 'b92381bf35e66d588321bf8110b7eab021aebf264c795731922d2cd999f49896'


def guard(seed, phase='smoke'):
    rule = ROOT/'docs/current/REVISION_RULE_16b.md'
    digest = rule.with_suffix('.sha256')
    if not rule.exists() or not digest.exists():
        raise ValueError('Rule 16b is not fixed')
    if (hashlib.sha256(rule.read_bytes()).hexdigest() != RULE_SHA256
            or digest.read_text().split()[0] != RULE_SHA256):
        raise ValueError('Rule 16b fixed hash mismatch')
    if phase == 'smoke' and seed == 300:
        return
    if phase == 'tune' and seed in range(600,620):
        return
    raise ValueError('only smoke 300 or explicitly authorized tuning 600–619 permitted')


def definitions(multiplier, k):
    if multiplier not in (2,4,8,16) or k not in (8,16,32,64):
        raise ValueError('parameters must be in Rule 16b grid')
    base=P.flags(); fd=dict(base['FD-FxNLMS'][1]); kf=dict(base['FDKF'][1]); out={}
    for i,name in enumerate(DROWS,1):
        prm=dict(kf if i==3 else fd, r16b_d=i)
        if i!=3:prm.update(mu_hi=fd['mu']*multiplier, K=k)
        if i==4:
            selected=json.loads((ROOT/'results/protocol_v2_sel_cusum/selected.json').read_text())
            if selected['selected']!=3:raise ValueError('expected frozen CUSUM index 3')
            prm.update(cusum_h=selected['params']['cusum_h'],cusum_k=selected['params']['cusum_k'])
        out[name]=('C-FDKF' if i==3 else 'fixed_binwise',prm)
    return out


def record(name, kind, params, cell, seed, epsilon=None, events=None, meter=False, phase='smoke'):
    guard(seed,phase);room,nz,sc=cell
    cfg=P.R.cfg_for(room,nz,sc)
    if epsilon is not None:cfg=dict(cfg,r16b_shat_epsilon=float(epsilon))
    prm=dict(params)
    if name in P.L2 or name in DROWS[:3]:
        if events is None:raise ValueError('same-run proposal events required')
        prm['det_events']=events
    if meter:
        with DetectorMeter() as m:r=P.R.ev.D.P.run(cfg,seed,kind,prm,P.R.TT,None if sc.startswith('S8') else P.R.ev.D.CH)
    else:r=P.R.ev.D.P.run(cfg,seed,kind,prm,P.R.TT,None if sc.startswith('S8') else P.R.ev.D.CH)
    rec={'method':name,'room':room,'noise':nz,'scen':sc,'seed':seed,'prm':params,
         'flag_stable':bool(r['stable']),'tp':r['total_power'],'up':r['uncontrolled_power'], 'hops_full':len(r['uncontrolled_power'])}
    if epsilon is not None:
        rec['secondary_model_error']={'epsilon':float(epsilon),'noise_seed':seed+52711,'rng':'PCG64'}
    if meter:rec['detector_flops']=m.rows
    own=P.R.epcg_events(r) if kind=='E-PCG-F' else None
    if own is not None:rec['detections']=own
    if 'r16b_d_log' in r:rec['d_log']=r['r16b_d_log']
    return rec,own,r


def secondary_cells():
    return [('A', nz, sc, eps) for nz in ('ar1','harmonic')
            for sc in ('S8 stationary','S2 src 30cm','S5 src 30cm cont')
            for eps in (.1,10**(-10/20))]


def run_cell(cell,seed=300,epsilon=None,multiplier=2,k=8,include_ablation=False):
    guard(seed);base=P.flags();names=('A-PCG',)+P.L1+P.L2+(P.ABL if include_ablation else ())
    proposal,events,_=record('A-PCG',*base['A-PCG'],cell,seed,epsilon,meter=True)
    rows=[proposal]
    for name in names[1:]:rows.append(record(name,*base[name],cell,seed,epsilon,events)[0])
    for name,(kind,prm) in definitions(multiplier,k).items():
        row,_,_=record(name,kind,prm,cell,seed,epsilon,events)
        if name in DROWS[:3]:
            row['borrowed_detector_flops']=proposal['detector_flops'][:len(row['tp'])]
            values=[x['total'] for x in row['borrowed_detector_flops']]
            row['detector_flops_max']=max(values,default=0.)
            row['detector_flops_mean']=float(np.mean(values)) if values else 0.
            row['detector_flops_source']='proposal FFTCounter; disjoint window/stage1/stage2/localization'
        else:
            row['cusum_source']='protocol_v2_sel_cusum/selected.json index 3; own physical error power'
        rows.append(row)
    up=np.asarray(P.uncontrolled(cell,seed),float)
    proposal['up_full']=up.tolist()
    for r in rows:
        if not np.isfinite(r['tp']).all() or not np.isfinite(r['up']).all():raise ValueError('non-finite output')
        if np.asarray(r['up'],float).tobytes()!=up[:len(r['up'])].tobytes():raise ValueError('up mismatch')
    return rows


def smoke(destination,multiplier,k):
    P.R.check_env('C');P.cells()
    out=Path(destination);out.mkdir(parents=True,exist_ok=True)
    for name,cells in P.cells().items():
        if name in ('E-MFIX','E-SNR10'):continue
        rows=run_cell(cells[0],multiplier=multiplier,k=k,include_ablation=name in ('E-SW','E-A','E-B','E-C'))
        (out/(name+'.json')).write_text(json.dumps(rows,allow_nan=False)+'\n')
    for eps in (.1,10**(-10/20)):
        rows=run_cell(('A','ar1','S2 src 30cm'),epsilon=eps,multiplier=multiplier,k=k)
        (out/f'E-SE-{eps:.8g}.json').write_text(json.dumps(rows,allow_nan=False)+'\n')
    provenance={'python':platform.python_version(),'versions':P.R.installed_versions(['numpy','scipy','pyroomacoustics']),
                'rule16b_sha256':RULE_SHA256,'seed':300,'multiplier':multiplier,'K':k,'selection':False,
                'base_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                'threads':{name:os.environ.get(name) for name in ('PRA_NUM_THREADS','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','RLS_FAST')},
                'sha256':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in (
                    'experiments/prototype_new_algorithms.py','src/ffanc_norm/epcg.py',
                    'experiments/revision16b_pipeline.py','experiments/revision16b_methods.py','experiments/revision16b_meter.py',
                    'results/final/final_config.json','results/final/ablation_configs.json','docs/current/REVISION_RULE_16b.md',
                    'docs/current/REVISION_RULE_16.md','docs/current/REVISION_RULE_16_THEORY.md','docs/current/REVISION_RULE_16a.md')}}
    (out/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True);a.add_argument('--multiplier',type=int,required=True);a.add_argument('--K',type=int,required=True)
    args=a.parse_args();smoke(args.output,args.multiplier,args.K)
