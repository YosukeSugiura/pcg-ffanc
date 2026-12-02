"""Quality check of the measured takes of 2026-12-02 (band SNR 0.1-3.8 kHz, timing jitter between takes,
repeatability and size of the path changes at 8 kHz). Run from the repository root."""
import sys, json, glob, numpy as np
sys.path.insert(0,'tools/measure'); import ir_measure as M
from scipy.signal import resample_poly, butter, sosfiltfilt
FS=M.FS; period=int(round((M.T_SWEEP+M.T_TAIL)*FS))
names=['S_start','R00_1','R02_f','R05_f','R10_f','R20_f','R00_2','R00_2_retry','R02_t','R05_t','R10_t','R20_t','S_end']
D={n:np.load(f'data/lab_ir/raw/{n}.npz') for n in names}
sos=butter(6,[100,3800],'band',fs=FS,output='sos')
def bsnr(rec,noise):
    r=sosfiltfilt(sos,rec[:period*3].astype(float)); n=sosfiltfilt(sos,noise.astype(float))
    r=r.reshape(3,period).mean(0)
    return 10*np.log10(np.mean(r[:int(M.T_SWEEP*FS)]**2)/np.mean(n[2000:]**2)/ (1/3))  # 3 averages reduce noise by 3
def to8k(h,lat=0): return resample_poly(np.asarray(h,float)[lat:],1,6,window=('kaiser',5.0))
def frac_peak(h):
    k=int(np.argmax(np.abs(h))); y0,y1,y2=np.abs(h[k-1:k+2]); return k+0.5*(y0-y2)/(y0-2*y1+y2)
print('take          band-SNR(0.1-3.8k) err / ref   peak48k err ref   ref-err[48k samp]')
pk={}
for n in names:
    d=D[n]; ir=d['ir']
    s=[bsnr(d['rec'][:,c],d['noise'][:,c]) for c in range(2)]
    pk[n]=[frac_peak(ir[0]),frac_peak(ir[1])]
    print(f'{n:13s} {s[0]:6.1f} / {s[1]:6.1f}     {pk[n][0]:8.2f} {pk[n][1]:8.2f}   {pk[n][1]-pk[n][0]:7.2f}')
# repeatability of p (error mic, noise speaker fixed) across R takes after aligning on p's own cross-correlation
R=[n for n in names if n.startswith('R')]
L=1200
def nmis(a,b): return 10*np.log10(np.sum((a-b)**2)/np.sum(b**2))
def align(h,ref):
    # integer+fractional alignment by FFT cross-correlation at 48 kHz, returns shifted h
    n=len(h); H=np.fft.rfft(h,2*n); R_=np.fft.rfft(ref,2*n); c=np.fft.irfft(H*np.conj(R_),2*n)
    k=int(np.argmax(c)); k=k if k<n else k-2*n; return np.roll(h,-k),k
ref_p=D['R00_1']['ir'][0][:24000]
print('\np (noise->error) vs R00_1, 8 kHz, 1200 taps:  raw  | after aligning p')
shift={}
for n in R:
    p=D[n]['ir'][0][:24000]; pa,k=align(p,ref_p); shift[n]=k
    print(f'{n:13s} {nmis(to8k(p)[:L],to8k(ref_p)[:L]):6.1f} dB | {nmis(to8k(pa)[:L],to8k(ref_p)[:L]):6.1f} dB  (shift {k} samples at 48k)')
print('\nr (noise->ref) repeatability at R0, after applying the p-based shift:')
r1=np.roll(D['R00_1']['ir'][1][:24000],-shift['R00_1'])
for n in ['R00_2','R00_2_retry']:
    r=np.roll(D[n]['ir'][1][:24000],-shift[n]); print(f'{n:13s} {nmis(to8k(r)[:L],to8k(r1)[:L]):6.1f} dB (raw {nmis(to8k(D[n]["ir"][1][:24000])[:L],to8k(D["R00_1"]["ir"][1][:24000])[:L]):6.1f})')
print('\nr change vs R00_1 (after alignment), i.e. size of the path change:')
for n in R:
    r=np.roll(D[n]['ir'][1][:24000],-shift[n]); print(f'{n:13s} {nmis(to8k(r)[:L],to8k(r1)[:L]):6.1f} dB')
print('\ns repeatability S_end vs S_start (error mic):', round(nmis(to8k(D['S_end']['ir'][0][:24000])[:512],to8k(D['S_start']['ir'][0][:24000])[:512]),1),'dB')
sa,k=align(D['S_end']['ir'][0][:24000],D['S_start']['ir'][0][:24000]); print('  after align', round(nmis(to8k(sa)[:512],to8k(D['S_start']['ir'][0][:24000])[:512]),1),'dB shift',k)
print('\nroom metrics (error mic): p of R00_1, s of S_start')
for n,c in [('R00_1',0),('R00_1',1),('S_start',0)]:
    m=M.room_metrics(D[n]['ir'][c]); print(n,c,{k:round(v,3) for k,v in m.items()})
