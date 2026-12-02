"""Rule 16 evaluation, guards, paired analysis, and seed-300 smoke."""
import argparse, hashlib, json, os, platform, sys, time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'experiments')]
import revision11_methods as R
import revision13_gate as G
import revision16_scenarios as S
from revision11_summary import hl_ci
from ffanc_norm import cost

RULE=ROOT/'docs/current/REVISION_RULE_16.md'
RULE_HASH='a5a4a8aa4259885d8341a810f2a78c45362c34e17a03b5503de6ba7d97e7b86b'
GATE=ROOT/'results/r15_gate/gate.json'
GATE_HASH='57d0d5d1123e96d50fd70701350cd5132b726200e6ebffa3999cd98e29c97112'
OUT=ROOT/'results/r16_run'
RULE16A=ROOT/'docs/current/REVISION_RULE_16a.md'
RULE16A_HASH='1dbcc67e1f5b813f53cf27e36b842c9245dc0ee47d95475f80b8eb9fe5a22f91'
L1=('FD-FxNLMS','MFBLMS','convex FD-FxNLMS','FDKF','RLS','VFF-RLS','RLS + CUSUM')
L2=('RLS + det','SFTF-H + det')
ABL=('no_late_shrink','tail_zero','shrink_from_start','shrink_from_start_tailgain','restart','no_detector','exact_solver')

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def guard(seed,rule=RULE,gate=GATE):
    if seed==300:return
    if seed not in range(900,940):raise ValueError('forbidden seed')
    digest=(ROOT/'docs/current/REVISION_RULE_16.sha256').read_text().split()[0]
    if sha(rule)!=RULE_HASH or digest!=RULE_HASH:raise ValueError('Rule 16 hash mismatch')
    if sha(gate)!=GATE_HASH:raise ValueError('Rule 15 gate hash mismatch')
    data=json.loads(Path(gate).read_text())
    if data.get('adopted')!='v2TN' or not data['versions']['v2TN']['pass']:raise ValueError('Rule 15 gate not passed')

def check_rule16a():
    digest=(ROOT/'docs/current/REVISION_RULE_16a.sha256').read_text().split()[0]
    if digest!=RULE16A_HASH or sha(RULE16A)!=RULE16A_HASH:raise ValueError('Rule 16a hash mismatch')

def flags():
    base=json.loads((ROOT/'results/final/final_config.json').read_text())['flags'];a=json.loads((ROOT/'results/final/ablation_configs.json').read_text());out={'A-PCG':('E-PCG-F',base)}
    for name in ABL:
        f=base.copy()
        for key in a[name]['unset']:f.pop(key,None)
        f.update(a[name]['set']);out[name]=('E-PCG-F',f)
    old=R.BASE13;new=R.selected_new()
    for name in L1+L2:out[name]=(new if name in new else old)[name]
    return out

def cells():
    for name,cfg in S.DISTANCE.items():R.ev.D.SCEN[name]=cfg
    for name,cfg in S.SPEED.items():R.ev.D.SCEN[name]=cfg
    out={'E-SW':[('A',nz,sc) for nz in ('ar1','harmonic') for sc in S.DISTANCE],
         'E-SP':[('A',nz,sc) for nz in ('ar1','harmonic') for sc in S.SPEED],
         'E-A':[('A',nz,sc) for nz,sc in R.ev.COMBOS15]}
    for room in ('B','C'):
        out['E-'+room]=[(room,nz,sc) for nz in ('ar1','harmonic') for sc in ('S8 stationary','S2 src 30cm','S5 src 30cm cont','R2 rig 30cm')]
    out['E-SNR10']=[('A_snr10',nz,sc) for nz in ('ar1','harmonic') for sc in ('S8 stationary','S2 src 30cm')]
    out['E-MFIX']=[(room,nz,sc) for room,sc in (('M_S','S8 stationary'),('M_8a','S2 src 30cm')) for nz in ('ar1','harmonic')]
    R.ev.ROOMS['M_MM']={'len_p':1200,'len_s':512}
    for name in ('MM-5','MM-10','MM-30','MM-stair'):
        R.ev.D.SCEN[name]=dict(R.ev.D.cab,path_source='meshrir_move',meshrir_move=name)
    out['E-MM']=[('M_MM',nz,sc) for nz in ('ar1','harmonic') for sc in ('MM-5','MM-10','MM-30','MM-stair')]
    return out

def with_flops(name,cell,callback):
    """Attach measured hop counts, or the pre-existing analytic baseline model."""
    raw=[];original=R.ev.D.P.run
    def capture(*args,**kwargs):
        value=original(*args,**kwargs);raw.append(value);return value
    R.ev.D.P.run=capture
    try:result=callback()
    finally:R.ev.D.P.run=original
    if len(raw)!=1:raise RuntimeError('expected one simulator return')
    rec=result[0];hist=np.asarray(raw[0].get('flop_hist',[]),float)
    if hist.size:
        if not np.isfinite(hist).all():raise RuntimeError('non-finite flop count')
        rec.update(flops_max=float(hist.max()),flops_mean=float(hist.mean()),flops_source='instrumented')
    else:
        room,nz,sc=cell;cfg=R.cfg_for(room,nz,sc);m=int(cfg['controller_length']);h=int(cfg['hop_length']);n=len(rec['up'])
        if n<=0:raise RuntimeError('cannot model flops without hops')
        models={'FD-FxNLMS':cost.fd_fxnlms,'MFBLMS':cost.fd_fxnlms,
                'convex FD-FxNLMS':cost.convex_fd_fxnlms,'FDKF':cost.fdkf,
                'RLS':cost.rls,'VFF-RLS':cost.vff_rls,'RLS + CUSUM':cost.rls,
                'RLS + det':cost.rls,'SFTF-H + det':cost.sftf}
        if name not in models:raise RuntimeError('no analytic flop model: '+name)
        base=float(models[name](m,h));maximum=mean=base
        detail='closed form per hop; common filtering excluded'
        if name in ('RLS + CUSUM','RLS + det'):detail+='; detector excluded'
        if name=='MFBLMS':detail+='; generic FD-FxNLMS approximation'
        if name=='SFTF-H + det':
            # Rule 6 corrected two-term model: steady SFTF + RLS and FTF replay per detection.
            th=int(rec['prm']['hybrid']);count=int(rec['n_events_given'])
            event=th*(cost.rls(m,h)/h+16.0*m)
            maximum=base+event if count else base;mean=base+count*event/n
            detail='analytic upper bound: SFTF steady + full per-detection cost in one hop; detector excluded'
        rec.update(flops_max=maximum,flops_mean=mean,flops_source='analytic',flops_model=detail)
    return result

def one(name,cell,seed,events=None):
    guard(seed);room,nz,sc=cell;kind,prm=flags()[name]
    return with_flops(name,cell,lambda:R.run_record(name,kind,prm,room,nz,sc,seed,events=events))

def uncontrolled(cell,seed):
    guard(seed);room,nz,sc=cell
    cfg=R.cfg_for(room,nz,sc)
    r=R.ev.D.P.run(cfg,seed,'fixed_binwise',{'mu':0.0},R.TT,None if sc.startswith('S8') else R.ev.D.CH)
    up=np.asarray(r['uncontrolled_power'],float);nh=int(R.TT*8000)//R.H
    if not r['stable'] or len(up)!=nh or not np.isfinite(up).all():raise RuntimeError('no-control trace invalid')
    return up.tolist()

def run_cell(cell,seed,ablation=True,instrument=False):
    up=uncontrolled(cell,seed)
    if instrument:
        from revision16_theory import instrumented_record
        proposal,events,theory=with_flops('A-PCG',cell,lambda:instrumented_record(cell,seed))
        proposal['theory']=theory
    else:proposal,events=one('A-PCG',cell,seed)
    proposal['up_full']=up;records=[proposal]
    for name in L1+L2+(ABL if ablation else ()):
        r,_=one(name,cell,seed,events if name in L2 else None);records.append(r)
    for r in records:
        if not np.isfinite(r['tp']).all() or not np.isfinite(r['up']).all():raise RuntimeError('non-finite power')
        u=np.asarray(r['up'],float)
        if len(u)>len(up) or u.tobytes()!=np.asarray(up[:len(u)],float).tobytes():raise RuntimeError('uncontrolled power differs '+str((r['method'],cell,seed)))
    return records

def measure(r,up_full):
    rec=dict(r);nh=int(R.TT*8000)//R.H;rec['_up_full']=up_full
    result,tp,up=R.ev.FE.metrics(rec,nh)
    if result['fail']:return {'fail':1,'A1':0.,'A2':0.}
    sc=r['scen']; end=94 if sc=='MM-stair' else S.END_HOP.get(sc,100 if sc in ('S5 src 30cm cont','R3 rig 30cm cont') else 95)
    start=0 if sc.startswith('S8') else 63
    if sc.startswith('S8'):return {k:result[k] for k in ('fail','A1','A2')}
    return {'fail':0,'A1':float(10*np.log10(np.sum(tp[start:end])/np.sum(up[start:end]))),'A2':float(10*np.log10(np.sum(tp[end:])/np.sum(up[end:])))}

def analyse(records):
    grouped={}
    for r in records:grouped.setdefault((r['room'],r['noise'],r['scen'],r['seed']),{})[r['method']]=r
    pvalues=[];tests=[];paired=[]
    cells0=sorted({k[:3] for k in grouped})
    for cell in cells0:
        gs=[v for k,v in grouped.items() if k[:3]==cell]
        for method in L1+L2+ABL:
            if not all(method in g and 'A-PCG' in g for g in gs):continue
            for metric in ('A1','A2'):
                d=[]
                for g in gs:
                    up=g['A-PCG']['up_full']
                    d.append(measure(g['A-PCG'],up)[metric]-measure(g[method],up)[metric])
                row={'cell':cell,'method':method,'metric':metric,'n':len(d),'median':float(np.median(d))}
                if len(d)>1:
                    h,lo,hi=hl_ci(d);row.update(hl=h,ci=[lo,hi])
                    if method in L1:
                        pv=R.ev.FE.pval(np.asarray(d,float));pvalues.append(pv);tests.append(row)
                    elif method in L2:row['noninferior']=hi < (1. if metric=='A1' else .5)
                paired.append(row)
    for row,p in zip(tests,R.ev.FE.holm(pvalues)):row['holm_p']=float(p)
    return paired

def smoke():
    R.check_env('C');cell=cells()['E-SW'][0];OUT.mkdir(parents=True,exist_ok=True);records=run_cell(cell,300)
    if len(records)!=17:raise RuntimeError('wrong smoke row count')
    data={'cell':cell,'records':records,'summary':analyse(records),'rule_sha256':sha(RULE),'gate_sha256':sha(GATE),'python':platform.python_version(),'threads':{k:os.environ.get(k) for k in ('PRA_NUM_THREADS','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','RLS_FAST')}}
    path=OUT/'pipeline_smoke.json'
    if path.exists():raise FileExistsError(path)
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    print('smoke complete:',len(records),'rows; output',path)


def bootstrap_ci(d,alpha=.05):
    d=np.asarray(d,float);n=len(d);i,j=np.triu_indices(n);rng=np.random.default_rng(0);out=[]
    for _ in range(100):
        x=d[rng.integers(0,n,(100,n))];out.extend(np.median((x[:,i]+x[:,j])/2,axis=1))
    return [float(z) for z in np.quantile(out,[alpha/2,1-alpha/2])]


def summary(setname):
    paths=sorted((OUT/setname).glob('runs_*.jsonl'))
    if not paths:raise FileNotFoundError('no recorded shards')
    records=[r for p in paths for line in p.read_text().splitlines() if line.strip() for r in json.loads(line)['records']]
    expected=set(cells()[setname]);got={tuple(r[k] for k in ('room','noise','scen')) for r in records}
    if got!=expected:raise ValueError('incomplete cell set')
    for cell in expected:
        group=[r for r in records if tuple(r[k] for k in ('room','noise','scen'))==cell]
        names=L1+L2+(ABL if setname in ('E-SW','E-A','E-B','E-C') else ())
        keys=[(r['seed'],r['method']) for r in group]
        if len(set(keys))!=len(keys) or set(keys)!={(seed,name) for seed in range(900,940) for name in ('A-PCG',)+names}:raise ValueError('incomplete or duplicate runs')
    rows=analyse(records); family=2*len(expected)*len(L1)
    # The sensitivity interval is seed-bootstrap with the set-level Bonferroni alpha.
    for row in rows:
        if row['method'] not in L2:continue
        cell=tuple(row['cell']);values=[]
        for seed in range(900,940):
            g={r['method']:r for r in records if (r['room'],r['noise'],r['scen'],r['seed'])==(*cell,seed)}
            up=g['A-PCG']['up_full']
            values.append(measure(g['A-PCG'],up)[row['metric']]-measure(g[row['method']],up)[row['metric']])
        row['bonferroni_ci']=bootstrap_ci(values,.05/(len(expected)*len(L2)*2))
    for row in rows:
        if row['method'] in L1:
            threshold=1. if row['metric']=='A1' else .5
            row['direction']='better' if row['holm_p']<.05 and row['median']<=-threshold else 'worse' if row['holm_p']<.05 and row['median']>=threshold else 'no decision'
    labels=[]
    for cell in expected:
        for method in L1:
            pair=[r for r in rows if tuple(r['cell'])==cell and r['method']==method]
            directions={r['direction'] for r in pair};label='mixed' if 'better' in directions and 'worse' in directions else 'better' if 'better' in directions else 'worse' if 'worse' in directions else 'no decision'
            labels.append({'cell':cell,'method':method,'label':label})
    counts={k:sum(r['label']==k for r in labels) for k in ('better','worse','mixed','no decision')}
    output={'set':setname,'family_size':family,'rows':rows,'labels':labels,'counts':counts}
    dest=OUT/setname/'summary.json'
    if dest.exists():raise FileExistsError(dest)
    dest.write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
    return output


def validate_preflight(path=None,require_meshrir=False,require_rule16a=False):
    path=Path(path or OUT/'preflight.json'); p=json.loads(path.read_text())
    if not all(p['checks'][key]['pass'] for key in ('regression','pytest','guard','seed_scan','smoke')):raise ValueError('preflight incomplete')
    if require_meshrir and not (p['checks']['meshrir']['pass'] and p['checks']['meshrir'].get('regression_pass')):raise ValueError('MeshRIR preflight incomplete')
    required={'src/ffanc_norm/epcg.py','experiments/revision16_pipeline.py','experiments/revision16_theory.py','docs/current/REVISION_RULE_16.md','docs/current/REVISION_RULE_16_THEORY.md','results/final/final_config.json','results/final/ablation_configs.json','results/r15_gate/gate.json'}
    if require_rule16a:
        check_rule16a()
        required |= {'docs/current/REVISION_RULE_16a.md','experiments/measured_move.py','experiments/prototype_new_algorithms.py','results/r16_run/emm_check/validation3.json'}
        threads={'PRA_NUM_THREADS':'2','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','RLS_FAST':'1'}
        if any(os.environ.get(k)!=v for k,v in threads.items()):raise ValueError('environment C thread settings mismatch')
    if not required.issubset(p['sha256']):raise ValueError('preflight required hashes missing')
    for filename,digest in p['sha256'].items():
        if sha(ROOT/filename)!=digest:raise ValueError('preflight hash mismatch: '+filename)
    if sha(ROOT/p['checks']['smoke']['data'])!=p['checks']['smoke']['sha256']:raise ValueError('preflight smoke hash mismatch')
    guard(900)

def run_set(setname,shard):
    if setname not in cells():raise ValueError('undefined set (E-MM requires Rule 16a)')
    if shard not in (0,1):raise ValueError('invalid shard')
    if setname=='E-MM':check_rule16a()
    validate_preflight(require_meshrir=setname in ('E-MFIX','E-MM'),require_rule16a=setname=='E-MM');R.check_env('C')
    dest=OUT/setname;dest.mkdir(parents=True,exist_ok=True)
    path=dest/f'runs_{shard}.jsonl';meta=dest/f'provenance_{shard}.json'
    expected={'set':setname,'shard':shard,'rule_sha256':sha(RULE),'gate_sha256':sha(GATE),'code_sha256':sha(__file__),'preflight_sha256':sha(OUT/'preflight.json'),
       'epcg_sha256':sha(ROOT/'src/ffanc_norm/epcg.py'),'config_sha256':{str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'results/final/final_config.json',ROOT/'results/final/ablation_configs.json')},
       'python':platform.python_version(),'versions':R.installed_versions(['numpy','scipy','pyroomacoustics']),
       'threads':{k:os.environ.get(k) for k in ('PRA_NUM_THREADS','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','RLS_FAST')}}
    if setname=='E-MM':expected['rule16a_sha256']=sha(RULE16A)
    if meta.exists():
        previous=json.loads(meta.read_text())
        if any(previous.get(k)!=v for k,v in expected.items()):raise ValueError('resume provenance mismatch')
    else:meta.write_text(json.dumps(dict(expected,started=time.time()),indent=2)+'\n')
    done=set()
    if path.exists():
        with path.open('rb+') as f:
            data=f.read();complete=data.rfind(b'\n')+1
            if complete<len(data):f.truncate(complete)
            for line in data[:complete].splitlines():
                obj=json.loads(line);key=tuple(obj['cell'])+(obj['seed'],)
                names=('A-PCG',)+L1+L2+(ABL if setname in ('E-SW','E-A','E-B','E-C') else ())
                if tuple(obj['cell']) not in cells()[setname] or obj['seed'] not in range(900+shard,940,2):raise ValueError('unexpected key in shard')
                if set(r['method'] for r in obj['records'])!=set(names) or len(obj['records'])!=len(names):raise ValueError('incomplete completed key')
                if key in done:raise ValueError('duplicate completed key')
                done.add(key)
    with path.open('a') as f:
        for cell in cells()[setname]:
            for seed in range(900+shard,940,2):
                if (*cell,seed) in done:continue
                runs=None
                if setname=='E-A' and cell[2] in ('S1 src 10cm','S2 src 30cm'):
                    src=OUT/'E-SW'/f'runs_{shard}.jsonl'
                    alias='E-SW 10cm' if cell[2].startswith('S1') else 'E-SW 30cm'
                    if src.exists():
                        matches=[json.loads(line) for line in src.read_text().splitlines() if line.strip()]
                        matches=[x for x in matches if tuple(x['cell'])==(cell[0],cell[1],alias) and x['seed']==seed]
                        if len(matches)>1:raise ValueError('duplicate shared E-SW key')
                        if matches:
                            runs=[dict(r,scen=cell[2]) for r in matches[0]['records']]
                            if len(runs)!=17:raise RuntimeError('incomplete shared E-SW key')
                if runs is None:runs=run_cell(cell,seed,setname in ('E-SW','E-A','E-B','E-C'),instrument=setname=='E-SW')
                obj={'cell':cell,'seed':seed,'records':runs}
                f.write(json.dumps(obj,allow_nan=False)+'\n');f.flush();os.fsync(f.fileno())
    previous=json.loads(meta.read_text());previous['ended']=time.time();meta.write_text(json.dumps(previous,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=('smoke','run','summary'));p.add_argument('--set',dest='setname');p.add_argument('--shard',type=int);args=p.parse_args()
    if args.action=='smoke':smoke()
    elif args.action=='run':run_set(args.setname,args.shard)
    else:summary(args.setname)
