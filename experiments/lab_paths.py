"""Load and verify the sealed Rule 17f measured paths."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

RAW = Path(__file__).resolve().parents[1] / 'data/lab_ir/raw'
BASE_F = 'R00_1'
BASE_T = 'R00_2_retry'
POSITIONS = (
    ('steady', BASE_F, BASE_F),
    *(('f', BASE_F, f'R{i:02d}_f') for i in (2, 5, 10, 20)),
    *(('t', BASE_T, f'R{i:02d}_t') for i in (10, 20)),
    *(('supplement', BASE_T, f'R{i:02d}_t') for i in (2, 5)),
)


def peak(h):
    """Direct-sound peak using the measurement QA parabolic interpolation."""
    mag = np.abs(h)
    i = int(np.argmax(mag))
    if not 0 < i < len(h) - 1:
        raise ValueError('peak at the boundary')
    a, b, c = mag[i-1:i+2]
    return float(i + .5*(a-c)/(a-2*b+c))


def resample(h, offset, length):
    h = resample_poly(h[offset:], 1, 6, window=('kaiser', 5.0))
    if len(h) < length:
        raise ValueError('short laboratory path')
    return h[:length]


@lru_cache(maxsize=1)
def load():
    metadata, ir = {}, {}
    for path in sorted(RAW.glob('*.json')):
        take = path.stem
        meta = json.loads(path.read_text())
        archive = RAW / f'{take}.npz'
        with archive.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
        if meta['file'] != archive.name or meta['sha256'] != digest or meta['sweep']['fs'] != 48000:
            raise ValueError(f'input metadata mismatch: {take}')
        metadata[take] = dict(sha256=digest, out_channel=meta['out_channel'])
        with np.load(archive, allow_pickle=False) as data:
            ir[take] = np.asarray(data['ir'], dtype=np.float64)
        if ir[take].ndim != 2 or ir[take].shape[0] != 2 or not np.isfinite(ir[take]).all():
            raise ValueError(f'invalid IR: {take}')

    lb = {k: peak(ir[k][0]) for k in ('LB_start', 'LB_end')}
    latency = round(np.mean(list(lb.values())))
    if latency != 2559:
        raise ValueError(f'loopback delay differs from sealed rule: {latency}')
    if any(metadata[k]['out_channel'] != 0 for k in (*lb, 'S_start', 'S_end')):
        raise ValueError('unexpected loopback or secondary-path output')
    s = resample(ir['S_start'][0], latency, 512)
    secondary_peak = peak(s)
    primary = {}
    p_base = peak(ir[BASE_F][0])
    for name in sorted({take for _, a, b in POSITIONS for take in (a, b)}):
        if metadata[name]['out_channel'] != 1:
            raise ValueError(f'unexpected primary-path output: {name}')
        shift = round(peak(ir[name][0])-p_base)
        p, r = (resample(h, latency+shift, 1200) for h in ir[name])
        primary[name] = (r, p)
        p_peak, r_peak = peak(p), peak(r)
        margin = (p_peak-r_peak-secondary_peak)*343/8000
        metadata[name].update(shift_samples_48k=shift, p_peak_8k=p_peak,
                              r_peak_8k=r_peak, causality_margin_m=margin)
        if margin < .343:
            raise ValueError(f'causality margin below 0.343 m: {name}: {margin}')
    gains = {base: [float(1/np.linalg.norm(h)) for h in (*primary[base], s)]
             for base in (BASE_F, BASE_T)}
    if not np.isfinite(list(gains.values())).all():
        raise ValueError('zero or non-finite initial path norm')
    conditions = {end: dict(group=group, initial=start,
                            initial_margin_m=metadata[start]['causality_margin_m'],
                            final_margin_m=metadata[end]['causality_margin_m'])
                  for group, start, end in POSITIONS}
    meta = dict(takes=metadata, input_hz=48000, output_hz=8000, latency_samples_48k=latency,
                loopback_peaks_48k=lb, window=['kaiser', 5.0], lengths=dict(r=1200, p=1200, s=512),
                gains=gains, secondary_peak_8k=secondary_peak,
                secondary_end_minus_start_peak_48k=peak(ir['S_end'][0])-peak(ir['S_start'][0]),
                conditions=conditions, sound_speed_m_per_s=343.0)
    return primary, s, gains, meta


def provenance():
    return load()[3]


def lab_paths(cfg, extra=None):
    """Return initial r, p, s and the changed r, p with shared gains."""
    start, end = cfg['lab_start'], cfg['lab_end']
    primary, s, gains, meta = load()
    if start != end and (meta['conditions'][end]['initial'] != start):
        raise ValueError(f'invalid laboratory transition: {start} -> {end}')
    gr, gp, gs = gains[start]
    r, p = primary[start]
    r2, p2 = primary[end]
    if cfg.get('lab_reference_impulse', False):
        r = r2 = np.array([1.])
        gr = 1.
    if extra is not None:
        extra['lab'] = dict(start=start, end=end)
    return r*gr, p*gp, s*gs, r2*gr, p2*gp
