"""Rule 16a draft geometry and controller-free MeshRIR verification."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path
import numpy as np
from scipy.signal import lfilter, resample_poly

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'experiments')]
import measured_paths as MP
from benchmark_transient_oracles import _make_signals
from ffanc_norm.simulation import secondary_noise_for_snr

D0=5434
DIRECTIONS=((1,0),(-1,0),(0,1),(0,-1))


def grid(reflect_y=True):
    original,src=MP.coordinates()
    if reflect_y:
        from r16_emm_map import mappings
        mic=original[mappings(original)['reflect_y']]
    else:mic=original
    xs=np.unique(np.round(mic[:,0],9));ys=np.unique(np.round(mic[:,1],9));zs=np.unique(np.round(mic[:,2],9))
    if len(xs)!=21 or len(ys)!=21 or len(zs)!=1 or len(mic)!=441 or not np.allclose(np.diff(xs),.05,atol=1e-9) or not np.allclose(np.diff(ys),.05,atol=1e-9):raise ValueError('MeshRIR is not a 21×21 5 cm square grid')
    lookup={tuple(np.round(q,8)):i for i,q in enumerate(mic)}
    if len(lookup)!=441:raise ValueError('duplicate grid coordinates')
    return mic,src,lookup


def allocation_geometric(seed):
    if seed!=300 and seed not in range(900,940):raise ValueError('forbidden seed')
    mic,src,lookup=grid(reflect_y=False);g=np.random.Generator(np.random.PCG64(seed+41337));eligible_by_dir=[]
    for dx,dy in DIRECTIONS:
        candidates=[]
        for i,q in enumerate(mic):
            path=[lookup.get(tuple(np.round(q+np.array([dx*k*.05,dy*k*.05,0]),8))) for k in range(7)]
            if all(j is not None for j in path):candidates.append((i,path))
        eligible_by_dir.append(candidates)
    for trial in range(1,1001):
        speaker=int(g.integers(32));direction=int(g.integers(4));starts=eligible_by_dir[direction]
        start,path=starts[int(g.integers(len(starts)))]; distances=np.linalg.norm(mic-src[speaker],axis=1)
        mask=np.ones(441,bool);mask[path]=False
        mask &= np.all(distances[np.asarray(path),None]-distances[None,:]>=.343,axis=0)
        candidates=np.flatnonzero(mask)
        if len(candidates):
            gs=int(candidates[int(g.integers(len(candidates)))])
            return {'seed':seed,'speaker':speaker,'direction':DIRECTIONS[direction],'g0':start,'path':path,'gs':gs,'attempt':trial,
                    'geometric_margin_m':float(np.min(distances[path]-distances[gs]))}
    raise ValueError(f'allocation exhausted for seed {seed}')



def build_peaks():
    """Precompute the exact post-preprocessing P and S peak indices for every path."""
    grid();p_peak=np.empty((441,32),dtype=np.int32);s_peak=np.empty((441,32),dtype=np.int32)
    archive=MP.DATA/'S32-M441_npy.zip'
    with zipfile.ZipFile(archive) as z:
        for index in range(441):
            name=f'S32-M441_npy/ir_{index}.npy';target=MP.DATA/name;created=not target.exists()
            try:
                if created:z.extract(name,MP.DATA)
                ir=np.load(target,mmap_mode='r',allow_pickle=False)
                if ir.shape!=(32,32768) or not np.isfinite(ir).all():raise ValueError(f'invalid ir_{index}')
                converted=resample_poly(np.asarray(ir[:,D0:],dtype=np.float64),up=1,down=6,axis=1,window=('kaiser',5.0),padtype='constant',cval=0.0)
                if not np.isfinite(converted).all() or np.any(np.max(np.abs(converted[:,:512]),axis=1)<=0):raise ValueError(f'invalid preprocessed ir_{index}')
                p_peak[index]=np.argmax(np.abs(converted[:,:1200]),axis=1)
                s_peak[index]=np.argmax(np.abs(converted[:,:512]),axis=1)
                # Independently compare an existing reader path against the vectorized implementation.
                if index in (0,220,440):
                    for speaker in (0,15,31):
                        for length in (512,1200):
                            direct=MP._raw_path(speaker,index,length,D0)
                            if not np.array_equal(direct,converted[speaker,:length]):raise RuntimeError('vectorized preprocessing differs from existing reader')
                if (index+1)%50==0:print('precomputed',index+1,'/ 441 grid points',flush=True)
            finally:
                if created:target.unlink(missing_ok=True)
    return p_peak,s_peak


def allocation(seed,peaks):
    if seed!=300 and seed not in range(900,940):raise ValueError('forbidden seed')
    mic,src,lookup=grid();p_peak,s_peak=peaks
    g=np.random.Generator(np.random.PCG64(seed+41337));eligible_by_dir=[]
    for dx,dy in DIRECTIONS:
        candidates=[]
        for i,q in enumerate(mic):
            path=[lookup.get(tuple(np.round(q+np.array([dx*k*.05,dy*k*.05,0]),8))) for k in range(7)]
            if all(j is not None for j in path):candidates.append((i,path))
        eligible_by_dir.append(candidates)
    for trial in range(1,1001):
        speaker=int(g.integers(32));direction=int(g.integers(4));starts=eligible_by_dir[direction]
        start,path=starts[int(g.integers(len(starts)))];mask=np.ones(441,bool);mask[path]=False
        mask &= np.all(p_peak[np.asarray(path),speaker,None]-s_peak[None,:,speaker]>=8,axis=0)
        candidates=np.flatnonzero(mask)
        if len(candidates):
            gs=int(candidates[int(g.integers(len(candidates)))])
            distances=np.linalg.norm(mic-src[speaker],axis=1)
            return {'seed':seed,'speaker':speaker,'direction':DIRECTIONS[direction],'g0':start,'path':path,'gs':gs,'attempt':trial,
                    'peak_margin_samples':int(np.min(p_peak[path,speaker]-s_peak[gs,speaker])),
                    'geometric_margin_m':float(np.min(distances[path]-distances[gs]))}
    raise ValueError(f'allocation exhausted for seed {seed}')

def paths(info):
    speaker=info['speaker'];idxs=info['path']+[info['gs']];pp=[];energy=[]
    for j,index in enumerate(idxs):
        length=1200 if j<7 else 512
        truncated=MP._raw_path(speaker,index,length,D0)
        ir=np.load(MP.DATA/f'S32-M441_npy/ir_{index}.npy',mmap_mode='r',allow_pickle=False)
        h=np.asarray(ir[speaker,D0:],float)
        full=resample_poly(h,up=1,down=6,window=('kaiser',5.0),padtype='constant',cval=0.0)
        den=float(full@full);norm=float(truncated@truncated)
        if not np.isfinite(full).all() or not np.isfinite(truncated).all() or den<=0 or norm<=0:raise ValueError(f'invalid path {info["seed"]}/{index}')
        pp.append(truncated);energy.append(norm/den)
    pn=np.linalg.norm(pp[0]);sn=np.linalg.norm(pp[7]);return [p/pn for p in pp[:7]],pp[7]/sn,energy


def onset(h):
    return int(np.flatnonzero(np.abs(h)>.5*np.max(np.abs(h)))[0])


def uncontrolled(paths0,noise):
    cfg=json.loads((ROOT/'configs/ism_cabin.json').read_text());cfg.update(controller_length=512,fft_length=1024)
    seed=300;fs=8000;H=128;x,_,_,_,_,ne=_make_signals(cfg,seed,1,5.0);n=len(x)
    if noise=='harmonic':
        rng=np.random.default_rng(seed+777001);tt=np.arange(n)/fs;f0=40.;ph=rng.uniform(0,2*np.pi,40)
        xh=sum(np.cos(2*np.pi*f0*(k+1)*tt+ph[k])/np.sqrt(k+1) for k in range(int(min(40,(fs/2-100)//f0))))
        xb=lfilter([1.],[1.,-.9],rng.standard_normal(n));x=xh/np.std(xh)+10**(-.5)*xb/np.std(xb);x=x/np.std(x[:ne])
    ds=[np.convolve(x,h,mode='full')[:n] for h in paths0];rng=np.random.default_rng(seed+1000003)
    v0=secondary_noise_for_snr(ds[0][:ne],cfg['secondary_noise_snr_db'],rng)
    pv=float(np.mean(ds[0][:ne]**2))/10**(cfg['secondary_noise_snr_db']/10);v=np.concatenate([v0,rng.standard_normal(n-ne)*np.sqrt(pv)])
    out={}
    for name,steps in {'MM-5':[(1.,1)],'MM-10':[(1.,2)],'MM-30':[(1.,6)],'MM-stair':[(1.+.1*k,k+1) for k in range(6)]}.items():
        d=ds[0].copy()
        for ts,index in steps:
            at=int(round(ts*fs));d[at:]=ds[index][at:]
        up=np.asarray([np.mean((d[b*H:(b+1)*H]+v[b*H:(b+1)*H])**2) for b in range(ne//H)])
        out[name]={'finite':bool(np.isfinite(up).all()),'positive':bool((up>0).all()),'hops':len(up)}
    return out


def verify():
    out=ROOT/'results/r16_run/emm_check';out.mkdir(parents=True,exist_ok=True)
    archive=MP.DATA/'S32-M441_npy.zip';h=hashlib.md5()
    with archive.open('rb') as f:
        for chunk in iter(lambda:f.read(8*1024*1024),b''):h.update(chunk)
    if h.hexdigest()!=MP.ARCHIVE_MD5:raise RuntimeError('MeshRIR archive MD5 mismatch')
    grid();peaks=build_peaks();allocations=[];failures=[]
    for seed in [300,*range(900,940)]:
        try:allocations.append(allocation(seed,peaks))
        except ValueError as ex:failures.append(str(ex))
    onsets=[];energies=[];diffs=[[] for _ in range(7)];badpaths=[];same_s=[];up={};processed=0
    with zipfile.ZipFile(archive) as z:
        for a in allocations:
            added=[]
            try:
                for index in set(a['path']+[a['gs']]):
                    name=f'S32-M441_npy/ir_{index}.npy';target=MP.DATA/name
                    if not target.exists():z.extract(name,MP.DATA);added.append(target)
                p,s,e=paths(a); s2=MP._raw_path(a['speaker'],a['gs'],512,D0);s2=s2/np.linalg.norm(s2)
                same_s.append(np.array_equal(s,s2));base=int(np.argmax(np.abs(s)))
                for k,v in enumerate(p):
                    onsets.append({'seed':a['seed'],'k':k,'difference_samples':int(np.argmax(np.abs(v)))-base, 'geometric_difference_m':float(np.linalg.norm(grid()[0][a['path'][k]]-MP.coordinates()[1][a['speaker']])-np.linalg.norm(grid()[0][a['gs']]-MP.coordinates()[1][a['speaker']]))})
                    diffs[k].append(float(np.linalg.norm(v-p[0])**2))
                energies.extend(e);processed+=1
                if a['seed']==300:up={noise:uncontrolled(p,noise) for noise in ('ar1','harmonic')}
            except Exception as ex:badpaths.append({'seed':a['seed'],'error':str(ex)})
            finally:
                for f in added:f.unlink(missing_ok=True)
            print('seed',a['seed'],'processed',processed,'errors',len(badpaths),flush=True)
    delay_bad=[x for x in onsets if x['difference_samples']<8];pass_all=(not failures and not badpaths and len(allocations)==41 and processed==41 and all(same_s) and not delay_bad)
    def stats(x):
        v=np.asarray(x,float);return {'n':len(v),'min':float(v.min()),'median':float(np.median(v)),'max':float(v.max())} if len(v) else None
    report={'pass':pass_all,'archive_md5':h.hexdigest(),'grid':'21×21, 5 cm','allocations':allocations,'allocation_failures':failures,'path_failures':badpaths,
            'S_identical':all(same_s) and len(same_s)==41,'peak_margin_violation_count':len(delay_bad),'delay_violations':delay_bad,
            'arrival_differences':onsets,'arrival_difference_samples':stats([x['difference_samples'] for x in onsets]),'energy_retained_fraction':stats(energies),
            'relative_path_change_by_k':{str(k):stats(v) for k,v in enumerate(diffs)},'uncontrolled_seed300':up}
    (out/'validation3.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    lines=['# Rule 16a reflect_y 対応の実測移動の検証','',f"- 判定: {'合格' if pass_all else '不合格'}",f'- アーカイブ MD5: `{h.hexdigest()}`',f'- 格子: 21×21、5 cm。割り当て成功: {len(allocations)}/41。',f'- 経路検証成功: {processed}/41。S の前後一致: {report["S_identical"]}。',f'- 最大値の到達差が8標本未満の経路: {len(delay_bad)} / {len(onsets)}。',f'- 到達差（8 kHz 標本）: {report["arrival_difference_samples"]}。', f'- 幾何距離差（m）: {stats([x["geometric_difference_m"] for x in onsets])}。', f'- 到達差と幾何距離差の相関係数: {float(np.corrcoef([x["difference_samples"] for x in onsets],[x["geometric_difference_m"] for x in onsets])[0,1]) if len(onsets)>1 else None}。',f'- 打ち切り後に残るエネルギー割合: {report["energy_retained_fraction"]}。','', '| k | ‖P_k−P_0‖²/‖P_0‖²: n, min, median, max |','|---:|---|']
    for k in range(7):lines.append(f"| {k} | {report['relative_path_change_by_k'][str(k)]} |")
    lines += ['',f'- seed 300 の無制御パワー: {up}。',f'- 割り当て失敗: {failures}。',f'- 経路失敗: {badpaths}。',f'- 到達差・幾何距離差の詳細は `validation3.json`。','- 制御器・適応アルゴリズムは実行していない。']
    (out/'CHECK3.md').write_text('\n'.join(lines)+'\n')
    mic,src,_=grid();pp,ss=peaks
    legacy=['# 既存実測セットの reflect_y 座標による余裕','','M-S は M-P before と同じ P・S を使う。到達差は 8 kHz、最大絶対値の標本。','','| seed | スピーカ P0 | スピーカ P1 | スピーカ S | 格子点 | M-S / M-P before 距離差 m | M-S / M-P before 到達差 | M-P after 距離差 m | M-P after 到達差 |','|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for seed in [300,*range(900,940)]:
        old=MP.allocation(seed);m=old['m0'];j=old['j'];i0=old['i0'];i1=old['i1']
        ds=np.linalg.norm(mic[m]-src[j]);d0=np.linalg.norm(mic[m]-src[i0])-ds;d1=np.linalg.norm(mic[m]-src[i1])-ds
        t0=int(pp[m,i0]-ss[m,j]);t1=int(pp[m,i1]-ss[m,j])
        legacy.append(f'| {seed} | {i0} | {i1} | {j} | {m} | {d0:.9f} | {t0} | {d1:.9f} | {t1} |')
    legacy+=['','既存の割り当てと記録は変更していない。制御器・適応アルゴリズムは実行していない。']
    (out/'EXISTING_MEAS.md').write_text('\n'.join(legacy)+'\n')
    return pass_all

if __name__=='__main__':verify()

# Frozen, previously verified Rule 16a allocations; no controller is invoked here.
from functools import lru_cache
import tempfile
import os

@lru_cache(maxsize=64)
def evaluation_paths(seed):
    if seed!=300 and seed not in range(900,940):raise ValueError('forbidden seed')
    path=ROOT/'results/r16_run/emm_check/validation3.json'
    if hashlib.sha256(path.read_bytes()).hexdigest()!='2d0a80dd4964f0a1a57d8ca8b4e644fa1b3787e9216b8b6002e9e899faa30109':raise ValueError('fixed allocation record differs')
    record=json.loads(path.read_text());matches=[a for a in record['allocations'] if a['seed']==seed]
    if not record['pass'] or len(matches)!=1:raise ValueError('missing verified allocation')
    a=matches[0];original=MP.DATA
    with tempfile.TemporaryDirectory(prefix='r16-mm-') as tmp:
        root=Path(tmp);(root/'S32-M441_npy').mkdir()
        with zipfile.ZipFile(original/'S32-M441_npy.zip') as z:
            for index in set(a['path']+[a['gs']]):
                name=f'S32-M441_npy/ir_{index}.npy';source=original/name;dest=root/name
                if source.exists():os.symlink(source,dest)
                else:z.extract(name,root)
        try:
            MP.DATA=root;pp,ss,_=paths(a)
        finally:MP.DATA=original
    if any(int(np.argmax(np.abs(x)))-int(np.argmax(np.abs(ss)))<8 for x in pp):raise ValueError('measured arrival margin below 8')
    return tuple(pp),ss,a


def simulator_paths(cfg,seed,extra):
    pp,ss,a=evaluation_paths(seed);name=cfg['meshrir_move']
    targets={'MM-5':1,'MM-10':2,'MM-30':6}
    if name not in (*targets,'MM-stair'):raise ValueError('unknown measured movement')
    extra['meshrir']={'allocation':a,'scenario':name,'rule':'16a'}
    return pp[0].copy(),ss.copy(),([x.copy() for x in pp] if name=='MM-stair' else pp[targets[name]].copy()),None
