"""Declared real-add/multiply + FFT operation ledger; never executes a controller.

Subtractions count as additions. Divisions, transcendental functions, comparisons,
integer indexing, memory and simulation/diagnostic work are excluded and documented.
BLAS kernels use their algebraic dot/outer-product counts (not CPU instructions).
"""
import numpy as np
from ffanc_norm.epcg import fft_flops

CONVENTION='r16b-real-add-mul-fft-v1'


def convolution(a,b):
    """Full direct convolution: ab multiplies, ab-(a+b-1) additions."""
    if min(a,b)<=0:raise ValueError('positive lengths required')
    return 2*a*b-(a+b-1)


def fir_hop(taps,hop,b):
    return convolution(min(b*hop,taps-1)+hop,taps)


def common(m,h,nfft,ls,nh):
    bins=nfft//2+1
    # The simulator precomputes xf offline. Charge the same online-equivalent
    # direct filtered-reference FIR to every row; never charge signal generation.
    streaming=h*(2*ls-1)
    return np.array([fir_hop(m,h,b)+fir_hop(ls,h,b)+h+streaming+
                     fft_flops(nfft)+3*bins+(3*bins+6 if b else 0)
                     for b in range(nh)],float)


def fd(m,h,nfft,modified=False):
    bins=nfft//2+1
    # Gradient recomputes Xf, so its three transforms are additional to common Xf.
    # Denominator: mean, loading and vector addition; complex-by-real division excluded.
    return (5 if modified else 3)*fft_flops(nfft)+6*bins+(2*bins+2)+2*m


def rls_sample(m,fast=True):
    # eps (2m), matvec (2m²-m), denominator (2m), weights (2m),
    # outer-product subtraction (2m²), and fast-path scaling (m²).
    return (5 if fast else 4)*m*m+5*m


def event_map(events,nh,h):
    out={}
    for st,tau in events:
        st,tau=int(st),int(tau)
        if st<=0 or st%h or not 0<=tau<=st:raise ValueError('invalid saved event')
        if st>nh*h:continue
        if st in out:raise ValueError('duplicate saved detection hop')
        out[st]=tau
    return out


def sftf_schedule(nh,h,events,hybrid):
    """Recover exact loop lengths of the selected hybrid from event stop/tau."""
    ev=event_map(events,nh,h);until=None;parts=[]
    for b in range(nh):
        start,stop=b*h,(b+1)*h;begin=start;init=(1 if b==0 else 0);resets=0
        if stop in ev:begin=ev[stop];until=begin+hybrid;resets=1
        nr=0;npred=h;njoint=h
        if until is not None:
            nr=max(0,min(stop,until)-begin)
            if stop<until:npred=njoint=0
            else:
                npred=max(0,stop-(until-hybrid));njoint=max(0,stop-until)
                init+=1;until=None
        parts.append((nr,npred,njoint,init,resets))
    return parts


def baseline(record,cfg,proposal_events):
    """Known adaptation subtotal, exact under this declared operation model.

    None means unavailable, never zero. Borrowed detector cost needs its own
    compatible per-hop ledger; legacy total-counter means cannot substitute.
    """
    name=record['method'];prm=record['prm'];nh=len(record['tp'])
    m,h,N=int(cfg['controller_length']),int(cfg['hop_length']),int(cfg['fft_length'])
    b=N//2+1;n_eval=int(5*cfg['sample_rate']);den=2*b+2
    hist=np.zeros(nh);reason=None
    if name in ('FD-FxNLMS','MFBLMS') or name.startswith(('D1 ','D2 ','D3 ','D4 ')):
        if name.startswith('D2 '):
            hist[:]=2*(3*fft_flops(N)+6*b)+den+4*m
            hist+=np.array([2*(fir_hop(m,h,i)+h) for i in range(nh)])
        elif name.startswith('D3 '):
            hist,_=baseline(dict(record,method='FDKF'),cfg,proposal_events)
            reason='borrowed detector ledger missing'
        else:hist[:]=fd(m,h,N,prm.get('mod',False))
        if name.startswith(('D1 ','D2 ')):reason='borrowed detector ledger missing'
        if name.startswith('D4 '):
            if 'd_log' not in record:return None,'own CUSUM hop log missing'
            k=int(prm['cusum_k'])
            hist+=np.array([2*h-1+(k+2 if i>=k else 0) for i in range(nh)])
    elif name=='convex FD-FxNLMS':
        hist[:]=6*fft_flops(N)+12*b+den+7*m+8*h+11
        hist+=np.array([2*(fir_hop(m,h,i)+h) for i in range(nh)])
    elif name=='FDKF':
        hist[:]=3*fft_flops(N)+34*b+m+3+h
        if nh:hist[0]-=3*b
        hist+=np.array([fir_hop(m,h,i) for i in range(nh)])
    elif name in ('RLS','VFF-RLS','RLS + CUSUM','RLS + det'):
        if any(prm.get(k) for k in ('det_prewindow','det_preroll','det_cond_db','det_grow')) or prm.get('det_replay',True) is False:return None,'unsupported RLS restart profile'
        events=record.get('events') if name=='RLS + CUSUM' else (proposal_events if name=='RLS + det' else [])
        if events is None:return None,'CUSUM replay events missing'
        ev=event_map(events,nh,h);unit=rls_sample(m)
        for i in range(nh):
            stop=(i+1)*h;extra=stop-ev[stop] if stop in ev else 0
            samples=(h+extra if name=='RLS + CUSUM' else (extra if stop in ev else h))
            initializations=int(i==0 or stop in ev)
            if name=='RLS + CUSUM':initializations=int(i==0)+int(stop in ev)
            hist[i]=samples*unit+initializations*(2*n_eval+1)
            if name=='VFF-RLS':hist[i]+=h*(2*n_eval+2*m+3)
            if name=='RLS + CUSUM':hist[i]+=2*h+(int(prm['cusum_k'])+2 if i>=int(prm['cusum_k']) else 0)
        if name=='RLS + det':reason='borrowed detector ledger missing'
    elif name=='SFTF-H + det':
        if not prm.get('hybrid') or any(prm.get(k) for k in ('preroll','cov')):return None,'unsupported SFTF profile'
        for i,(nr,npred,njoint,init,resets) in enumerate(sftf_schedule(nh,h,proposal_events,int(prm['hybrid']))):
            hist[i]=nr*rls_sample(m,False)+npred*(12*m+30)+njoint*(4*m+1)+init*(2*n_eval+2)+resets*(2*n_eval+1)
        reason='borrowed detector ledger missing'
    else:return None,'legacy EPCG counter lacks operation/hop trace'
    if reason and 'detector_uniform_flops' in record:
        if record.get('cost_convention')!=CONVENTION:return hist,'incompatible detector convention'
        d=np.asarray(record['detector_uniform_flops'],float)
        if d.shape!=hist.shape or not np.isfinite(d).all() or np.any(d<0):raise ValueError('invalid uniform detector ledger')
        hist+=d;reason=None
    return hist,reason


def duration_from_trace(trace,dt=.016,change=1.0,steady=(32,62)):
    """Strict >2× median pre-change steady count; fractional change-hop overlap."""
    a=np.asarray(trace,float)
    if len(a)<steady[1]+1 or not np.isfinite(a).all() or np.any(a<0):raise ValueError('incomplete/invalid hop trace')
    ref=float(np.median(a[slice(*steady)]))
    if ref<=0:raise ValueError('nonpositive steady baseline')
    t=np.arange(len(a))*dt;overlap=np.maximum(0,t+dt-np.maximum(t,change))
    return {'steady':ref,'duration_s':float(np.sum(overlap[a>2*ref]))}
