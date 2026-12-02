#!/usr/bin/env python3
"""Host check of the FD-FxNLMS C replay against the Python reference (tools/mcu/fd_reference_replay.py).

Per case and frame: relative coefficient error ||w_c - w_py|| / ||w_py|| (median, p99, max over frames), the number of
coefficients that differ bit for bit, and the hash agreement of the two JSONL logs. Reports only; a difference above
1e-9 is listed as an investigation item and is not a pass/fail criterion.

usage: python3 tools/mcu/fd_host_check.py --py-dir DIR --c-dir DIR --py-log FILE --c-log FILE --md OUT.md --json OUT.json
"""
import argparse
import json
from pathlib import Path

import numpy as np

CASES = ['A_ar1_S8_seed300', 'A_ar1_S2_seed300', 'A_ar1_R2_seed300',
         'A_harmonic_S8_seed300', 'A_harmonic_S2_seed300', 'A_harmonic_R2_seed300']
INVESTIGATE = 1e-9


def frames(path):
    out = {}
    for line in Path(path).read_text().splitlines():
        r = json.loads(line)
        if r.get('kind') == 'frame':
            out[(r['case'], r['frame'])] = r['hash']
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--py-dir', type=Path, required=True)
    ap.add_argument('--c-dir', type=Path, required=True)
    ap.add_argument('--py-log', type=Path, required=True)
    ap.add_argument('--c-log', type=Path, required=True)
    ap.add_argument('--md', type=Path, required=True)
    ap.add_argument('--json', type=Path, required=True)
    a = ap.parse_args()
    ph, ch = frames(a.py_log), frames(a.c_log)
    rows, summary = [], []
    for case in CASES:
        wp = np.fromfile(a.py_dir / f'{case}_w.bin', dtype='<f8').reshape(-1, 512)
        wc = np.fromfile(a.c_dir / f'{case}_w.bin', dtype='<f8').reshape(-1, 512)
        assert wp.shape == wc.shape, case
        rel = np.linalg.norm(wc - wp, axis=1) / np.maximum(np.linalg.norm(wp, axis=1), 1e-300)
        hash_eq = sum(ph.get((case, f + 1)) == ch.get((case, f + 1)) for f in range(len(wp)))
        rec = dict(case=case, frames=len(wp), median=float(np.median(rel)),
                   p99=float(np.percentile(rel, 99)), max=float(rel.max()),
                   worst_frame=int(np.argmax(rel)) + 1, differing_coefficients=int(np.sum(wp != wc)),
                   hash_equal_frames=int(hash_eq), investigate=bool(rel.max() > INVESTIGATE))
        summary.append(rec)
        rows.append(f"| {case} | {rec['frames']} | {rec['median']:.3e} | {rec['p99']:.3e} | {rec['max']:.3e} "
                    f"(frame {rec['worst_frame']}) | {rec['differing_coefficients']} | {hash_eq}/{rec['frames']} |")
    text = ['# FD-FxNLMS: host C replay vs Python reference', '',
            'Relative coefficient error ||w_c - w_py|| / ||w_py|| per frame (report only; investigate if > 1e-9).', '',
            '| case | frames | median | p99 | max | differing coefficients (bitwise) | hash equal |',
            '|---|---:|---:|---:|---:|---:|---:|'] + rows
    worst = max(r['max'] for r in summary)
    text += ['', f'Overall maximum: {worst:.3e}. Cases above 1e-9: {sum(r["investigate"] for r in summary)}.', '']
    a.md.write_text('\n'.join(text))
    a.json.write_text(json.dumps(dict(criterion='report; investigate if max > 1e-9', cases=summary), indent=1) + '\n')
    print('\n'.join(text))


if __name__ == '__main__':
    main()
