#!/usr/bin/env python3
"""Open-loop replay of plain FD-FxNLMS (src/ffanc_norm/fd_fxnlms.py, FDFxNLMS, mode 'binwise') on the six recorded
cases of the proposed-method firmware inputs (results/c_abs/firmware/inputs/*.bin.gz, seed 300, Room A).

Settings (evaluation path experiments/prototype_new_algorithms.py run(), method 'fixed_binwise', mu = 0.3 as in
paper/v4/tables/tab_settings.tex and results/protocol_v2_sel/selected_e.json index 5):
  N = fft_length = 2M = 1024, H = hop_length = 128, M = controller_length = 512, mu = 0.3,
  power smoothing = 0.8, regularization_ratio = 0.001, normalisation 'binwise', no switching, no restart,
  no power warm-up, plain gradient (fd_block_gradient, not the 'mod' variant).

Error convention (same as the proposed-method replay, src/apcg_abs.c predicted_residual): within hop h the controller
w is frozen, and for t in the hop
    e[t] = dhat[t] + sum_{k=0}^{M-1} w[k] * xf[t-k],   xf[t<0] = 0,
i.e. e = d + S y with y = w * x and xf = S_hat * x. The update uses filtered_reference_history = the last N samples of xf
ending at the hop end (zero padded at the start) and new_error = e of the hop, then w <- w - mu * gradient.

Outputs (OUTDIR given by --outdir):
  <case>_w.bin  float64 little-endian, 512 coefficients per frame, the coefficients applied after each frame's update
  --log         JSON lines: {"kind":"frame","case","frame","norm","hash"} (hash: FNV-1a 64 over the 4096 bytes of w)
                and {"kind":"case_end",...} per case.

usage: python3 tools/mcu/fd_reference_replay.py --outdir DIR --log FILE [--inputs-dir results/c_abs/firmware/inputs]
"""
import argparse
import gzip
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from ffanc_norm.fd_fxnlms import FDFxNLMS  # noqa: E402

N, H, M = 1024, 128, 512
MU, SMOOTHING, REG = 0.3, 0.8, 1e-3
CASE_ORDER = ['A_ar1_S8_seed300', 'A_ar1_S2_seed300', 'A_ar1_R2_seed300',
              'A_harmonic_S8_seed300', 'A_harmonic_S2_seed300', 'A_harmonic_R2_seed300']


def fnv1a(data: bytes) -> int:
    h = 1469598103934665603
    for b in data:
        h ^= b
        h = (h * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h


def load_case(path: Path):
    data = gzip.decompress(path.read_bytes()) if path.name.endswith('.gz') else path.read_bytes()
    hops = int(np.frombuffer(data[:4], dtype='<u4')[0])
    raw = np.frombuffer(data[4:], dtype='<f8').reshape(hops, 2 * H)
    xf = np.ascontiguousarray(raw[:, :H]).reshape(-1)
    dh = np.ascontiguousarray(raw[:, H:]).reshape(-1)
    return path.name.split('.')[0], xf, dh, hops


def run_case(name, xf_all, dh_all, hops, outdir, log):
    alg = FDFxNLMS(fft_length=N, hop_length=H, controller_length=M, mu=MU, smoothing=SMOOTHING,
                   regularization_ratio=REG, mode='binwise')
    coeffs = np.zeros((hops, M), dtype='<f8')
    k_idx = np.arange(M)
    for h in range(hops):
        start, stop = h * H, (h + 1) * H
        t = np.arange(start, stop)
        idx = t[:, None] - k_idx[None, :]
        X = np.where(idx >= 0, xf_all[np.clip(idx, 0, None)], 0.0)
        e = dh_all[start:stop] + X @ alg.w                      # residual with the coefficients frozen in the hop
        hist = np.zeros(N)                                       # last N xf samples ending at the hop end
        lo = max(0, stop - N)
        hist[N - (stop - lo):] = xf_all[lo:stop]
        alg.update(hist, e)
        coeffs[h] = alg.w
        wb = np.ascontiguousarray(alg.w, dtype='<f8').tobytes()
        log.write(json.dumps({'kind': 'frame', 'case': name, 'frame': h + 1,
                              'norm': float(np.sqrt(np.sum(alg.w ** 2))),
                              'hash': f'{fnv1a(wb):016x}'}) + '\n')
    (outdir / f'{name}_w.bin').write_bytes(coeffs.tobytes())
    log.write(json.dumps({'kind': 'case_end', 'case': name, 'frames': hops}) + '\n')
    return coeffs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--inputs-dir', type=Path, default=ROOT / 'results/c_abs/firmware/inputs')
    ap.add_argument('--outdir', type=Path, required=True)
    ap.add_argument('--log', type=Path, required=True)
    a = ap.parse_args()
    a.outdir.mkdir(parents=True, exist_ok=True)
    a.log.parent.mkdir(parents=True, exist_ok=True)
    files = {p.name.split('.')[0]: p for p in a.inputs_dir.glob('*.bin.gz')}
    names = [c for c in CASE_ORDER if c in files] + sorted(set(files) - set(CASE_ORDER))
    if len(names) != 6:
        raise SystemExit(f'expected six cases, found {len(names)}')
    with a.log.open('w') as log:
        for name in names:
            _, xf, dh, hops = load_case(files[name])
            run_case(name, xf, dh, hops, a.outdir, log)
            print(name, hops, flush=True)
        log.write(json.dumps({'kind': 'complete', 'cases': len(names)}) + '\n')


if __name__ == '__main__':
    main()
