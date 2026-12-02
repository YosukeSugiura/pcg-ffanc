"""Compare candidate MeshRIR file-to-coordinate mappings without controllers."""
import io,json,sys,zipfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'experiments'))
import measured_paths as MP
OUT=ROOT/'results/r16_run/emm_check'


def mappings(mic):
    # Each permutation maps an IR file number to a pos_mic row.
    lookup={tuple(np.round(q,8)):i for i,q in enumerate(mic)}
    def perm(f):return np.array([lookup[tuple(np.round(f(q),8))] for q in mic],dtype=int)
    return {'original':np.arange(len(mic)),
            'swap_xy':perm(lambda q:np.array([q[1],q[0],q[2]])),
            'reflect_x':perm(lambda q:np.array([-q[0],q[1],q[2]])),
            'reflect_y':perm(lambda q:np.array([q[0],-q[1],q[2]])),
            'row_major_y_x':np.lexsort((mic[:,0],mic[:,1])),
            'column_major_x_y':np.lexsort((mic[:,1],mic[:,0]))}


def summary(a):
    a=np.asarray(a,float)
    if not np.isfinite(a).all():raise ValueError('non-finite statistic')
    return {'min':float(a.min()),'median':float(np.median(a)),'max':float(a.max())}


def compute():
    mic,src=MP.coordinates();maps=mappings(mic);n=len(mic);peaks=np.empty((n,32),dtype=int)
    with zipfile.ZipFile(MP.DATA/'S32-M441_npy.zip') as z:
        for m in range(n):
            name=f'S32-M441_npy/ir_{m}.npy'
            with z.open(name) as f:ir=np.load(io.BytesIO(f.read()),allow_pickle=False)
            if ir.shape!=(32,32768) or not np.isfinite(ir).all():raise ValueError(f'invalid raw IR {m}')
            peaks[m]=np.argmax(np.abs(ir),axis=1)
            if (m+1)%50==0:print('raw IR',m+1,'/ 441',flush=True)
    allocations=[MP.allocation(seed) for seed in [300,*range(900,940)]]
    result={}
    for name,perm in maps.items():
        if sorted(perm.tolist())!=list(range(n)):raise ValueError('non-bijective mapping')
        per=[]
        for i in range(32):
            r=np.linalg.norm(mic[perm]-src[i],axis=1);a=peaks[:,i].astype(float)
            X=np.c_[np.ones(n),r];coef=np.linalg.lstsq(X,a,rcond=None)[0];resid=a-X@coef
            corr=float(np.corrcoef(r,a)[0,1])
            if not np.isfinite(corr):raise ValueError('non-finite correlation')
            per.append({'speaker':i,'correlation':corr,'intercept':float(coef[0]),'slope_samples_per_m':float(coef[1]),'residual_std_samples':float(np.std(resid,ddof=0))})
        adjacent=[]
        for q in allocations:
            d=float(np.linalg.norm(mic[perm[q['m0']]]-mic[perm[q['m1']]]))
            adjacent.append({'seed':q['seed'],'distance_m':d,'adjacent':bool(abs(d-.05)<=1e-9)})
        result[name]={'mapping':perm.tolist(),'per_speaker':per,
          'correlation':summary([x['correlation'] for x in per]),'slope':summary([x['slope_samples_per_m'] for x in per]),
          'residual_std':summary([x['residual_std_samples'] for x in per]),'adjacent_count':sum(x['adjacent'] for x in adjacent),'adjacent_total':len(adjacent),'adjacent_distances':adjacent}
    raw={'results':result,'peaks_samples':peaks.tolist(),'expected_slope_samples_per_m':48000/343.,'residual_ddof':0,'speaker_count':32,'grid_count':441}
    (OUT/'map_results.json').write_text(json.dumps(raw,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    L=['# MeshRIR 座標と IR の対応','','- 生 IR、48 kHz、各経路の絶対値最大の標本。回帰は切片ありの最小二乗、残差標準偏差は ddof=0。',
       '- 候補は IR 番号を座標行へ写像する。row-major は y 昇順の中で x 昇順、column-major は x 昇順の中で y 昇順。',
       f'- 期待傾き: {48000/343.:.6f} 標本/m。','','| 対応 | 相関中央値 | 相関最小 | 傾き中央値 [最小, 最大] | 残差標準偏差中央値 [最小, 最大] | 既存割当の5 cm隣接 |',
       '|---|---:|---:|---|---|---:|']
    for name,d in result.items():
        c=d['correlation'];q=d['slope'];z=d['residual_std']
        L.append(f"| {name} | {c['median']:.6f} | {c['min']:.6f} | {q['median']:.6f} [{q['min']:.6f}, {q['max']:.6f}] | {z['median']:.6f} [{z['min']:.6f}, {z['max']:.6f}] | {d['adjacent_count']} / {d['adjacent_total']} |")
    L+=['','## 付属資料の記述','','- ローカル README: “the other consists of IRs in a 2D square region from an array of 32 sources.”',
       '- [公式詳細](https://github.com/sh01k/MeshRIR/blob/ff6a145e3b2631e46e8cd4e47156ad33bff3acb8/docs/index.md): “Measurement region … 1.0 m × 1.0 m” と “Intervals of mics … 0.05 m”。',
       '- [公式表示例](https://github.com/sh01k/MeshRIR/blob/ff6a145e3b2631e46e8cd4e47156ad33bff3acb8/ir_view.m): `xlabel(\'x (m)\'); ylabel(\'y (m)\'); zlabel(\'z (m)\');`。原点の明示的な記述は README・詳細ページ・表示例に見当たらない。',
       '- [公式 loadIR](https://github.com/sh01k/MeshRIR/blob/ff6a145e3b2631e46e8cd4e47156ad33bff3acb8/irutilities.py): `irIndices.append(int(f.stem.split("_")[-1]))`、`fullIR[:, irIndices[i], :] = ir`。戻り値の形は `pos_mic: (numMic, 3)`、`pos_src: (numSrc, 3)`、`fullIR: (numSrc, numMic, irLen)`。',
       '', '- 既存割当の隣接確認は seed 300 と 900–939 の41組。各スピーカの数値・座標行の写像・距離は `map_results.json`。',
       '- 制御器・適応アルゴリズムは実行していない。']
    (OUT/'MAP.md').write_text('\n'.join(L)+'\n')

if __name__=='__main__':compute()
