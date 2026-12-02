"""Compare two replays of the ABS MCU firmware (abs_mcu_replay) frame by frame.

Inputs per run: the log of abs_mcu_replay (.log or .gz, one JSON line per frame) and the coefficient dump written
on the host with APCG_DUMP_W (512 float64 per frame, same frame order as the log). The recorded open-loop inputs
(results/c_abs/firmware/inputs/<case>.bin.gz: uint32 hop count, then per hop 128 xf and 128 dhat float64, as in
tools/mcu/export_abs_firmware.py) give the noise reduction: for frame h (1-based) with coefficients w_h, the residual
of the next hop is e = dhat + X w_h with y[t] = sum_{k=0}^{511} w[k] xf[t-k] (xf before the start is zero).
NR_dB = 10 log10(sum dhat^2 / sum e^2) over hops 2..312 (1-based), and over hops 64..112.
Output: markdown on stdout (and --md), data in --json. Requires numpy.

usage: compare_abs_runs.py --ref-log REF.jsonl --ref-w REF_w.bin --new-log NEW.jsonl --new-w NEW_w.bin
       [--inputs-dir results/c_abs/firmware/inputs] [--md OUT.md] [--json OUT.json] [--label TEXT]
The logs must have the same (case, frame) keys in the same order; exit with a message otherwise.
"""
import argparse
import gzip
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
M, H = 512, 128
FLAG_FIELDS = ['branch', 'detected', 'screened', 'tau', 'iterations']


def read_log(path):
    op = gzip.open if str(path).endswith('.gz') else open
    frames = []
    with op(path, 'rt') as f:
        for line in f:
            line = line.strip()
            if line.startswith('{'):
                d = json.loads(line)
                if d.get('kind') == 'frame':
                    frames.append(d)
    return frames


def read_w(path, n):
    w = np.fromfile(path, dtype='<f8')
    if w.size != n * M:
        raise SystemExit(f'{path}: {w.size} doubles, expected {n * M} ({n} frames x {M})')
    return w.reshape(n, M)


def read_input(path):
    data = gzip.decompress(path.read_bytes()) if path.name.endswith('.gz') else path.read_bytes()
    hops = int(np.frombuffer(data[:4], dtype='<u4')[0])
    raw = np.frombuffer(data[4:], dtype='<f8').reshape(hops, 2 * H)
    return raw[:, :H].reshape(-1), raw[:, H:].reshape(-1), hops


def next_hop_residual(xf, dhat, w, hop):
    """Residual energy sum(e^2) and sum(dhat^2) of 0-based hop 'hop' under coefficients w (applied after hop-1)."""
    t0 = hop * H
    xpad = np.concatenate([np.zeros(M - 1), xf[:t0 + H]])
    # row i: xf[t-511 .. t] for t = t0 + i, so that row @ w[::-1] = sum_k w[k] xf[t-k]
    rows = np.lib.stride_tricks.sliding_window_view(xpad, M)[t0:t0 + H]
    y = rows @ w[::-1]
    e = dhat[t0:t0 + H] + y
    return float(np.sum(e * e)), float(np.sum(dhat[t0:t0 + H] ** 2))


def noise_reduction(xf, dhat, hops, ws, lo, hi):
    """NR in dB over 1-based hops lo..hi; frame h (1-based) gives w for hop h+1 (1-based)."""
    se = sd = 0.0
    for hop1 in range(lo, hi + 1):
        if hop1 > hops or hop1 < 2:
            continue
        e2, d2 = next_hop_residual(xf, dhat, ws[hop1 - 2], hop1 - 1)
        se += e2
        sd += d2
    return 10 * math.log10(sd / se) if se > 0 else float('inf')


def pct(a, q):
    return float(np.percentile(a, q)) if len(a) else float('nan')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ref-log', type=Path, required=True)
    ap.add_argument('--ref-w', type=Path, required=True)
    ap.add_argument('--new-log', type=Path, required=True)
    ap.add_argument('--new-w', type=Path, required=True)
    ap.add_argument('--inputs-dir', type=Path, default=ROOT / 'results/c_abs/firmware/inputs')
    ap.add_argument('--md', type=Path)
    ap.add_argument('--json', type=Path)
    ap.add_argument('--label', default='new vs ref')
    a = ap.parse_args()

    rf, nf = read_log(a.ref_log), read_log(a.new_log)
    if len(rf) != len(nf):
        raise SystemExit(f'frame count differs: ref {len(rf)}, new {len(nf)}')
    if any((r['case'], r['frame']) != (n['case'], n['frame']) for r, n in zip(rf, nf)):
        raise SystemExit('frame keys (case, frame) differ between the logs')
    wr, wn = read_w(a.ref_w, len(rf)), read_w(a.new_w, len(nf))

    # per-frame relative coefficient error
    rel = np.linalg.norm(wn - wr, axis=1) / np.maximum(np.linalg.norm(wr, axis=1), 1e-300)
    hashes_equal = [r['hash'] == n['hash'] for r, n in zip(rf, nf)]
    diffs = {k: [] for k in FLAG_FIELDS}
    for r, n in zip(rf, nf):
        for k in FLAG_FIELDS:
            if r[k] != n[k]:
                diffs[k].append((r['case'], r['frame']))

    cases = []
    for r in rf:
        if r['case'] not in cases:
            cases.append(r['case'])

    def summarize(idx):
        idx = np.asarray(idx, dtype=int)
        out = dict(frames=int(len(idx)), hash_equal=int(sum(hashes_equal[i] for i in idx)),
                   hash_different=int(sum(not hashes_equal[i] for i in idx)))
        for k in FLAG_FIELDS:
            out[f'{k}_differ'] = [(c, f) for c, f in diffs[k] if any((rf[i]['case'], rf[i]['frame']) == (c, f) for i in idx)]
        e = rel[idx]
        out['rel_err_median'] = float(np.median(e)) if len(e) else float('nan')
        out['rel_err_p99'] = pct(e, 99)
        if len(e):
            j = int(np.argmax(e))
            out['rel_err_max'] = float(e[j]); out['rel_err_max_at'] = (rf[idx[j]]['case'], rf[idx[j]]['frame'])
        early = [i for i in idx if rf[i]['frame'] <= 8]
        out['rel_err_max_frames_1_8'] = float(max((rel[i] for i in early), default=float('nan')))
        return out

    pooled_idx = list(range(len(rf)))
    res = dict(label=a.label, pooled=summarize(pooled_idx), cases={}, noise_reduction={})
    for c in cases:
        res['cases'][c] = summarize([i for i, r in enumerate(rf) if r['case'] == c])

    # noise reduction per case, from the recorded inputs
    for c in cases:
        idx = [i for i, r in enumerate(rf) if r['case'] == c]
        frames_c = [rf[i]['frame'] for i in idx]
        ws_r = wr[idx]; ws_n = wn[idx]
        xf, dh, hops = read_input(a.inputs_dir / f'{c}.bin.gz')
        if hops != len(idx):
            raise SystemExit(f'{c}: input has {hops} hops, log has {len(idx)} frames')
        if frames_c != list(range(1, hops + 1)):
            raise SystemExit(f'{c}: frames are not 1..{hops}')
        nr = {}
        for name, (lo, hi) in {'all_2_312': (2, 312), 'hops_64_112': (64, 112)}.items():
            r_ref = noise_reduction(xf, dh, hops, ws_r, lo, hi)
            r_new = noise_reduction(xf, dh, hops, ws_n, lo, hi)
            nr[name] = dict(ref_db=r_ref, new_db=r_new, diff_db=r_new - r_ref)
        res['noise_reduction'][c] = nr

    # pooled NR (energy sums over all cases)
    pooled_nr = {}
    for name, (lo, hi) in {'all_2_312': (2, 312), 'hops_64_112': (64, 112)}.items():
        sums = {'ref': [0.0, 0.0], 'new': [0.0, 0.0]}
        for c in cases:
            idx = [i for i, r in enumerate(rf) if r['case'] == c]
            xf, dh, hops = read_input(a.inputs_dir / f'{c}.bin.gz')
            for tag, ws in (('ref', wr[idx]), ('new', wn[idx])):
                for hop1 in range(lo, min(hi, hops) + 1):
                    if hop1 < 2:
                        continue
                    e2, d2 = next_hop_residual(xf, dh, ws[hop1 - 2], hop1 - 1)
                    sums[tag][0] += e2; sums[tag][1] += d2
        pooled_nr[name] = dict(ref_db=10 * math.log10(sums['ref'][1] / sums['ref'][0]),
                               new_db=10 * math.log10(sums['new'][1] / sums['new'][0]))
        pooled_nr[name]['diff_db'] = pooled_nr[name]['new_db'] - pooled_nr[name]['ref_db']
    res['noise_reduction']['pooled'] = pooled_nr

    L = [f"# ABS MCU replay comparison: {a.label}", '',
         f"Reference: `{a.ref_log.name}` / `{a.ref_w.name}`; new: `{a.new_log.name}` / `{a.new_w.name}`.", '',
         f"Frames compared: {len(rf)}. Equal hashes: {res['pooled']['hash_equal']}, different: {res['pooled']['hash_different']}.", '']
    L += ['## Discrete fields', '', '| case | frames | hash equal | hash differ | ' + ' | '.join(f'{k} differ' for k in FLAG_FIELDS) + ' |',
          '|---|---:|---:|---:|' + '---:|' * len(FLAG_FIELDS)]
    for c, s in list(res['cases'].items()) + [('pooled', res['pooled'])]:
        L.append(f"| {c} | {s['frames']} | {s['hash_equal']} | {s['hash_different']} | "
                 + ' | '.join(str(len(s[f'{k}_differ'])) for k in FLAG_FIELDS) + ' |')
    L += ['']
    for k in FLAG_FIELDS:
        L.append(f"- {k} differs at: " + (', '.join(f'{c} frame {f}' for c, f in res['pooled'][f'{k}_differ']) or 'none'))
    L += ['', '## Relative coefficient error ||w_new - w_ref|| / max(||w_ref||, 1e-300)', '',
          '| case | median | 99th pct | max | max at | max over frames 1..8 |', '|---|---:|---:|---:|---|---:|']
    for c, s in list(res['cases'].items()) + [('pooled', res['pooled'])]:
        at = f"{s['rel_err_max_at'][0]} frame {s['rel_err_max_at'][1]}" if 'rel_err_max_at' in s else '-'
        L.append(f"| {c} | {s['rel_err_median']:.3e} | {s['rel_err_p99']:.3e} | {s.get('rel_err_max', float('nan')):.3e} | {at} | {s['rel_err_max_frames_1_8']:.3e} |")
    L += ['', '## Noise reduction [dB] (hops 2..312 and 64..112, 1-based)', '',
          '| case | ref 2..312 | new 2..312 | diff | ref 64..112 | new 64..112 | diff |', '|---|---:|---:|---:|---:|---:|---:|']
    for c, nr in res['noise_reduction'].items():
        if c == 'pooled':
            continue
        a1, b1 = nr['all_2_312'], nr['hops_64_112']
        L.append(f"| {c} | {a1['ref_db']:.6f} | {a1['new_db']:.6f} | {a1['diff_db']:.3e} | {b1['ref_db']:.6f} | {b1['new_db']:.6f} | {b1['diff_db']:.3e} |")
    p = res['noise_reduction']['pooled']
    L.append(f"| pooled | {p['all_2_312']['ref_db']:.6f} | {p['all_2_312']['new_db']:.6f} | {p['all_2_312']['diff_db']:.3e} | "
             f"{p['hops_64_112']['ref_db']:.6f} | {p['hops_64_112']['new_db']:.6f} | {p['hops_64_112']['diff_db']:.3e} |")
    text = '\n'.join(L) + '\n'
    print(text, end='')
    if a.md:
        a.md.write_text(text)
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, default=str) + '\n')


if __name__ == '__main__':
    main()
