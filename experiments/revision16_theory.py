"""Rule 16 theory checks. V5 uses synthetic RNGs only, never evaluation seeds."""
import argparse
from pathlib import Path
import numpy as np
from scipy.linalg import qr, solve_triangular
from scipy.signal import lfilter

ROOT = Path(__file__).resolve().parents[1]
M = 512
ORDERS = (64, 128, 256, 512)
BLOCKS = ((0, 64), (64, 128), (128, 256), (256, 512))


def synthetic_v5(n, scenario, number, trials=5000):
    # The AR process starts at x[-1] = 0; the first 500 samples are discarded.
    innovations = np.random.default_rng(1).standard_normal(n + M - 1 + 500)
    x = lfilter([1.], [1., -.9], innovations)[500:]
    X = np.lib.stride_tricks.sliding_window_view(x, M)[:, ::-1].copy()
    wb = np.random.default_rng(2).standard_normal(M) * np.exp(-np.arange(M) / 160.)
    scale = np.sqrt(10 / np.mean((X @ wb)**2)); wb *= scale
    rng = np.random.default_rng(3)
    independent = rng.standard_normal(M) * np.exp(-np.arange(M) / 160.) * scale
    delta = np.zeros(M); delta[:128] = rng.standard_normal(128) * .3 * np.sqrt(np.mean(wb[:128]**2))
    w0 = {'near': wb + delta, 'indep': independent,
          'tailkeep': np.r_[independent[:256], wb[256:]],
          'tailhalf': np.r_[independent[:256], .5*wb[256:]]}[scenario]
    Q, R = qr(X, mode='economic', check_finite=False)
    mu = X @ (w0 - wb); theta = Q.T @ mu
    powers = np.array([theta[a:b] @ theta[a:b] for a,b in BLOCKS]); dims = np.array([64,64,128,256])
    oracle = float(np.sum(powers * dims / (powers + dims)))
    bound = oracle + 4*len(BLOCKS) + 2*M/(n-M-2)
    rng = np.random.default_rng(1000+number); losses=[]; discrepancies=[]
    for i in range(0,trials,100):
        count = min(100,trials-i)
        eps = rng.standard_normal((count,n)).T
        residual = mu[:,None] + eps
        z = Q.T @ residual
        rss = np.maximum(np.sum(residual*residual,axis=0)-np.sum(z*z,axis=0),0.)
        s2 = rss/(n-M); total=np.zeros(count); fit=np.zeros_like(z)
        for (a,b),dim in zip(BLOCKS,dims):
            power=np.sum(z[a:b]**2,axis=0)
            lam=np.maximum(0.,1.-dim*s2/np.maximum(power,1e-300))
            fit[a:b] = lam*z[a:b]
            total += np.sum((theta[a:b,None]-fit[a:b])**2,axis=0)
        if i==0:
            direct = X @ ((w0-wb)[:,None] - solve_triangular(R,fit[:,:20],lower=False))
            direct_loss=np.sum(direct*direct,axis=0)
            discrepancies = np.abs(direct_loss-total[:20])/np.maximum(direct_loss,1e-300)
            if np.max(discrepancies)>1e-8: raise RuntimeError('V5 decomposition mismatch')
        losses.extend(total.tolist())
    losses=np.asarray(losses); mean=float(losses.mean()); se=float(losses.std(ddof=1)/np.sqrt(trials))
    return dict(n=n,scenario=scenario,mean=mean,se=se,oracle=oracle,bound=bound,
                ratio=(mean-oracle)/(bound-oracle),violation=bool(mean>bound+3*se),
                decomposition_max=float(np.max(discrepancies)))


def v5():
    rows=[]
    for n in (1024,1536,2048):
        for scenario in ('near','indep','tailkeep','tailhalf'):
            rows.append(synthetic_v5(n,scenario,len(rows)+1))
            print(n,scenario,rows[-1],flush=True)
    return rows


# Instrumentation is enabled only when these functions are called.
def v34_run(room, noise, seed):
    import json, sys
    from scipy.linalg import solve
    sys.path[:0] = [str(ROOT/'src'),str(ROOT/'experiments')]
    import revision11_methods as R
    from ffanc_norm.epcg import EPCG
    if seed not in range(300,305): raise ValueError('V3/V4 seed forbidden')
    flags=json.loads((ROOT/'results/final/final_config.json').read_text())['flags'];flags['solver']='exact'
    original=EPCG._weighted_solve; checks=[]
    def wrapped(self,ridge):
        result=original(self,ridge)
        ev=self.ev; M=self.cfg.M; nA=ev['tau']-self.t0; nB=self.stop-ev['tau']; alpha=ev['alpha']
        if not ev.get('ns_on') and self.wt_hist and self.wt_hist[-1][0]==self.stop:
            _,_,m,_,gam=self.wt_hist[-1]
            xp=np.pad(self.xf,(M-1,0));X=np.lib.stride_tricks.sliding_window_view(xp,M)[:,::-1]
            A=X[self.t0:ev['tau']];B=X[ev['tau']:self.stop]; da=self.dh[self.t0:ev['tau']];db=self.dh[ev['tau']:self.stop]
            G=alpha*(A.T@A)+B.T@B;p=alpha*(A.T@da)+B.T@db
            rw=ridge*(alpha*(self.r[0]-ev['rB'][0])+ev['rB'][0])/max(self.r[0],1e-300)+1e-30
            t=gam*ev['wA'].copy();t[:m]=0.;ref=t.copy();ref[:m]=solve(G[:m,:m]+rw*np.eye(m),-p[:m]-(G@t)[:m],assume_a='pos')
            v3=np.linalg.norm(result-ref)/max(np.linalg.norm(ref),1e-300)
            checks.append({'v3':float(v3)})
        if nB>M+self.cfg.H and nA>0 and ev.get('plug'):
            xp=np.pad(self.xf,(M-1,0));X=np.lib.stride_tricks.sliding_window_view(xp,M)[:,::-1];B=X[ev['tau']:self.stop];db=self.dh[ev['tau']:self.stop];dw=ev['wB']-ev['wA'];DJ=np.linalg.norm(B@dw)**2;res=db+B@ev['wB'];s2=max(float(res@res),1e-300)/(nB-M);nA0=ev['nA0'];D=max(0.,DJ/(nB*s2)-M*(1/max(nA0,1)+1/nB))
            if D>0 and DJ>0:
                gp=1/(1+nB/nA0+nB*D/M);ratio=M*s2/DJ;gam=alpha*nA/(alpha*nA+nB)
                checks.append({'v4':abs(gp-ratio)/gp,'gamma':abs(gam-gp)/gp})
        return result
    EPCG._weighted_solve=wrapped
    try: R.ev.D.P.run(R.cfg_for(room,noise,'S2 src 30cm'),seed,'E-PCG-F',flags,R.TT,R.ev.D.CH)
    finally: EPCG._weighted_solve=original
    return checks

def capture_seed300():
    import json, sys
    sys.path[:0]=[str(ROOT/'src'),str(ROOT/'experiments')]
    import revision11_methods as R
    from ffanc_norm.epcg import EPCG
    flags=json.loads((ROOT/'results/final/final_config.json').read_text())['flags']
    old_start=EPCG._start_event;old_update=EPCG.update;captures=[];instances=[]
    def start(self,tau,start,stop):
        old_start(self,tau,start,stop)
        if not captures: captures.append({'Td':int(stop),'w0':self.ev['wA'].copy(),'ep':self})
    def update(self,*args,**kw):
        if self not in instances: instances.append(self)
        return old_update(self,*args,**kw)
    EPCG._start_event=start;EPCG.update=update
    try:R.ev.D.P.run(R.cfg_for('A','ar1','S2 src 30cm'),300,'E-PCG-F',flags,R.TT,R.ev.D.CH)
    finally:EPCG._start_event=old_start;EPCG.update=old_update
    if not captures: return None
    e=captures[0];ep=e.pop('ep');e['xf']=ep.xf.copy();e['dh']=ep.dh.copy();e['cfg']=ep.cfg
    return e


def check_v12(trace):
    from ffanc_norm.epcg import EPCG
    td=trace['Td'];w0=trace['w0'];x=trace['xf'];d=trace['dh'];cfg=trace['cfg']
    X=np.lib.stride_tricks.sliding_window_view(np.pad(x,(M-1,0)),M)[:,::-1]
    full=X[td:];df=d[td:]; wstar=np.linalg.lstsq(full,-df,rcond=None)[0]
    err=df+full@wstar;sigma=float(err@err)/(len(df)-M);rows=[]
    for k in range(4):
        n=1024+1024*k
        if td+n>len(d):continue
        B=X[td:td+n];y=d[td:td+n];r0=y+B@w0;bs=[]
        for m in ORDERS:
            v=np.zeros(M);v[:m]=np.linalg.lstsq(B[:,:m],-r0,rcond=None)[0];bs.append(v)
        residual=r0+B@bs[-1];s2=float(residual@residual)/(n-M);w=w0.copy();prev=np.zeros(M)
        for m,dim,b in zip(ORDERS,(64,64,128,256),bs):
            delta=b-prev;power=float(np.linalg.norm(B@delta)**2);lam=max(0.,1-dim*s2/power) if power>0 else 0.;w+=lam*delta;prev=b
        mu=B@(w0-wstar);Q,_=qr(B,mode='economic',check_finite=False);p=Q.T@mu;t=np.array([p[a:b]@p[a:b] for a,b in BLOCKS]);dims=np.array([64,64,128,256]);oracle=float(np.sum(t*dims*sigma/(t+dims*sigma)));bound=oracle+sigma*(16+2*M/(n-M-2));loss=float(np.linalg.norm(B@(w-wstar))**2)
        ep=EPCG(cfg);ep.xf=x[:td+n].copy();ep.dh=d[:td+n].copy();ep.stop=td+n
        _,r,p0,e=ep._segment_stats(td,td+n);ep.ev={'tauB':td,'w0':w0.copy(),'rB':r,'pB':p0,'eB':e,'b':{},'mtop_prev':None,'sA2':sigma,'wBf':None};wi=ep._nested_solve();li=float(np.linalg.norm(B@(wi-wstar))**2)
        rows.append(dict(k=k,n=n,L=loss,R_star=oracle,U=bound,sigma2=sigma,nu=n-M,L_impl=li,implementation_db=float(10*np.log10(li/loss))))
    return rows

def write_v345():
    checks={}
    for room,noise in (('A','ar1'),('B','harmonic')):
        for seed in range(300,305):
            checks[f'{room} {noise} S2 / {seed}']=v34_run(room,noise,seed)
    allrows=[r for group in checks.values() for r in group]
    def maxof(key):
        values=[r[key] for r in allrows if key in r]
        if not values: raise RuntimeError('no V3/V4 eligible hops: '+key)
        return max(values)
    vals=v5();lines=['# Rule 16 V3・V4・V5','',
        '解釈: AR(1) の初期値を 0 とし、乱数系列の先頭500点を捨てる。V3・V4 はイベント中の該当ホップをすべて使用する。','',
        f'- V3 相対誤差最大: {maxof("v3"):.12g}',
        f'- V4 γ′ と M sB²/DJ の相対誤差最大: {maxof("v4"):.12g}',
        f'- V4 γ と γ′ の相対差最大: {maxof("gamma"):.12g}',
        f'- V4 理論節に載せる条件（≤ 1e-8）: {"満たす" if maxof("v4") <= 1e-8 else "満たさない"}',
        '- 該当ホップなし: ' + (', '.join(k for k, v in checks.items() if not v) or 'なし'),
        '', '| n | scenario | 平均 L | SE | R* | U | (L−R*)/(U−R*) | 平均 L > U + 3 SE |',
        '|---:|---|---:|---:|---:|---:|---:|---|']
    for r in vals:
        lines.append(f"| {r['n']} | {r['scenario']} | {r['mean']:.8f} | {r['se']:.8f} | {r['oracle']:.8f} | {r['bound']:.8f} | {r['ratio']:.8f} | {r['violation']} |")
    lines += ['',f"V5 違反: {sum(r['violation'] for r in vals)} / 12。直接計算との相対差最大: {max(r['decomposition_max'] for r in vals):.3g}。"]
    out=ROOT/'results/r16_run/theory_v345.md';out.parent.mkdir(parents=True,exist_ok=True);out.write_text('\n'.join(lines)+'\n')
    return checks

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['v345','v5','v12-smoke']);args=parser.parse_args()
    if args.command=='v345':write_v345()
    elif args.command=='v5':v5()
    else:
        trace=capture_seed300();print('no detection' if trace is None else check_v12(trace))


def instrumented_record(cell, seed):
    """Return simulator record and scalar V1/V2 diagnostics; never persist input signals."""
    import sys
    sys.path[:0]=[str(ROOT/'src'),str(ROOT/'experiments')]
    import revision11_methods as R
    from ffanc_norm.epcg import EPCG
    from revision16_pipeline import flags
    captures=[];old=EPCG._start_event
    def capture(self,tau,start,stop):
        old(self,tau,start,stop)
        if not captures:captures.append((self,stop,self.ev['wA'].copy()))
    EPCG._start_event=capture
    try:
        kind,prm=flags()['A-PCG'];rec,events=R.run_record('A-PCG',kind,prm,*cell,seed)
    finally:EPCG._start_event=old
    if not captures:return rec,events,{'detected':False,'T_d':None,'intervals':[]}
    ep,td,w0=captures[0]
    trace={'Td':td,'w0':w0,'xf':ep.xf.copy(),'dh':ep.dh.copy(),'cfg':ep.cfg}
    return rec,events,{'detected':True,'T_d':td,'intervals':check_v12(trace)}
