#!/usr/bin/env python3
"""Compare the per-frame execution time of plain FD-FxNLMS with the proposed method (apcg_abs_update) on the board.

Input: the UART log of each replay (plain or .gz, JSON lines with header core_clock_hz and frame cycles) or the CSV of
tools/mcu/export_frame_times.py (case, frame, branch, detected, time_ms, cycles). Frame times are cycles / core_clock_hz.

Prints (and writes as markdown and JSON):
  - median, 99th percentile (numpy linear interpolation) and maximum per method [ms], pooled over the six cases,
  - ratio FD / proposed of the median and of the maximum (below 1: FD-FxNLMS is faster),
  - the operation-count ratio per hop from src/ffanc_norm/cost.py:
      FD-FxNLMS  = cost.fd_fxnlms(M, H)                      (N = 2M, 3 FFTs + bin normalization + 2M)
      proposed   = cost.epcg_model(M, H, kd, k_main, True)   (kd = flags['kd'], k_main = flags['k_steady'] of the
                   proposed configuration: results/final/final_config.json merged with rule17_configs.json 'proposed'
                   as in tools/export_abs_vectors.py proposed_flags()). epcg_model is the closed-form steady-state count;
                   the nested event solves are not included, so this ratio is a steady-state estimate.
Frame counts, the coverage of the six cases, and any missing frames are reported; nothing is filtered.

--paper-values <values.json>: the operation-count ratio is taken from the paper cost entries "A|FD-FxNLMS" and
"A|proposed" of paper/v4/tables/values.json (total_mean and total_max, ratio FD / proposed) instead of cost.py. The cost.py
line is then kept as a secondary note only. Results/c_fd/paper_costs.json is the copied costs section.

usage: python3 tools/mcu/compare_fd_abs.py --fd results/c_fd/mcu/fd_board_uart.log.gz \
           --abs results/c_abs/mcu/board_uart.log.gz --md results/c_fd/mcu/COMPARE.md --json results/c_fd/mcu/compare.json \
           [--paper-values results/c_fd/paper_costs.json]
"""
import argparse
import csv
import gzip
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from ffanc_norm import cost  # noqa: E402

M, H = 512, 128
CASES = ['A_ar1_S8_seed300', 'A_ar1_S2_seed300', 'A_ar1_R2_seed300',
         'A_harmonic_S8_seed300', 'A_harmonic_S2_seed300', 'A_harmonic_R2_seed300']


def read_frames(path):
    """Return {case: [(frame, time_ms, cycles, branch, detected)]} from a log or a CSV."""
    path = Path(path)
    if path.suffix == '.csv':
        out = {}
        with path.open(newline='') as f:
            for r in csv.DictReader(f):
                out.setdefault(r['case'], []).append((int(r['frame']), float(r['time_ms']), int(r['cycles']),
                                                      r['branch'], int(r['detected'])))
        return out
    data = gzip.decompress(path.read_bytes()) if path.name.endswith('.gz') else path.read_bytes()
    clock, out = None, {}
    for line in data.decode('utf-8', 'replace').splitlines():
        i = line.find('{')
        if i < 0:
            continue
        try:
            rec = json.loads(line[i:])
        except json.JSONDecodeError:
            continue
        if rec.get('kind') == 'header':
            clock = rec.get('core_clock_hz')
        elif rec.get('kind') == 'frame':
            if not clock:
                raise SystemExit(f'{path}: no core_clock_hz in the header (host log has nanoseconds)')
            out.setdefault(rec['case'], []).append((rec['frame'], rec['cycles'] / clock * 1e3, rec['cycles'],
                                                    rec['branch'], rec['detected']))
    return out


def stats(frames):
    t = np.array([f[1] for fr in frames.values() for f in fr])
    if t.size == 0:
        raise SystemExit('no frames')
    return dict(frames=int(t.size), median_ms=float(np.median(t)), p99_ms=float(np.percentile(t, 99)),
                max_ms=float(t.max()))


def proposed_flags():
    data = json.loads((ROOT / 'results/final/rule17_configs.json').read_text())['proposed']
    base = json.loads((ROOT / 'results/final/final_config.json').read_text())['flags']
    return {k: v for k, v in (base | data['set']).items() if k not in data['unset']}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--fd', type=Path, required=True)
    ap.add_argument('--abs', type=Path, required=True, dest='abs_')
    ap.add_argument('--md', type=Path, required=True)
    ap.add_argument('--json', type=Path, required=True)
    ap.add_argument('--paper-values', type=Path, default=None,
                    help='values.json (or results/c_fd/paper_costs.json) with the costs section')
    a = ap.parse_args()
    fd, ab = read_frames(a.fd), read_frames(a.abs_)
    s_fd, s_ab = stats(fd), stats(ab)
    flags = proposed_flags()
    kd, k_main = int(flags['kd']), int(flags['k_steady'])
    ops_fd = cost.fd_fxnlms(M, H)
    ops_ab = cost.epcg_model(M, H, kd, k_main, True)
    ratio = dict(median=s_fd['median_ms'] / s_ab['median_ms'], p99=s_fd['p99_ms'] / s_ab['p99_ms'],
                 max=s_fd['max_ms'] / s_ab['max_ms'], ops=ops_fd / ops_ab)
    cases = {c: dict(fd_frames=len(fd.get(c, [])), abs_frames=len(ab.get(c, []))) for c in CASES}
    paper = None
    if a.paper_values is not None:
        pv = json.loads(a.paper_values.read_text())
        costs = pv.get('costs', pv)
        fdc, pc = costs['A|FD-FxNLMS'], costs['A|proposed']
        paper = dict(source=pv.get('source'), total_mean=fdc['total_mean'] / pc['total_mean'],
                     total_max=fdc['total_max'] / pc['total_max'],
                     fd_total_mean=fdc['total_mean'], proposed_total_mean=pc['total_mean'],
                     fd_total_max=fdc['total_max'], proposed_total_max=pc['total_max'])
    text = ['# FD-FxNLMS vs proposed method: frame execution time (board)', '',
            'Ratios are FD-FxNLMS / proposed (below 1: FD-FxNLMS faster).', '',
            '| method | frames | median [ms] | p99 [ms] | max [ms] |', '|---|---:|---:|---:|---:|',
            f"| FD-FxNLMS | {s_fd['frames']} | {s_fd['median_ms']:.3f} | {s_fd['p99_ms']:.3f} | {s_fd['max_ms']:.3f} |",
            f"| proposed (apcg_abs_update) | {s_ab['frames']} | {s_ab['median_ms']:.3f} | {s_ab['p99_ms']:.3f} | {s_ab['max_ms']:.3f} |",
            '', f"Time ratio: median {ratio['median']:.4f}, p99 {ratio['p99']:.4f}, max {ratio['max']:.4f}.", '',
            ]
    if paper is not None:
        text += [f"Paper cost values (A, {paper['source']['commit'][:12] if paper['source'] and 'commit' in paper['source'] else 'values.json'}), "
                 f"FD / proposed: total_mean {paper['total_mean']:.4f} ({paper['fd_total_mean']:.6g} / {paper['proposed_total_mean']:.6g}), "
                 f"total_max {paper['total_max']:.4f} ({paper['fd_total_max']:.6g} / {paper['proposed_total_max']:.6g}).", '']
    text += [f"Secondary note (cost.py steady-state, not the paper values): FD-FxNLMS fd_fxnlms({M},{H}) = {ops_fd:.4g} flops; proposed "
            f"epcg_model({M},{H},kd={kd},k_main={k_main},detect=True) = {ops_ab:.4g} flops; ratio {ratio['ops']:.4f}. "
            'The proposed count is the steady-state closed form (nested event solves not included).', '',
            '| case | FD frames | proposed frames |', '|---|---:|---:|']
    text += [f"| {c} | {v['fd_frames']} | {v['abs_frames']} |" for c, v in cases.items()]
    a.md.parent.mkdir(parents=True, exist_ok=True)
    a.md.write_text('\n'.join(text) + '\n')
    a.json.write_text(json.dumps(dict(fd=s_fd, proposed=s_ab, ratio=ratio, paper_cost=paper,
                                  ops=dict(fd=ops_fd, proposed=ops_ab, kd=kd, k_main=k_main, M=M, H=H), cases=cases), indent=1) + '\n')
    print('\n'.join(text))


if __name__ == '__main__':
    main()
