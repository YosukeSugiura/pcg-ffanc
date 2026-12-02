"""Variance estimate in use at reconvergence (Section 4.2 of manuscript v4). Read-only; no simulation is run.

Runs: the 13 conditions of Table 4 in Room A (E-A: 10 and 30 cm source moves with both noises and the path replacement;
E-SW: 2, 5, 20 and 60 cm source moves with both noises), seeds 1000-1039 (520 runs).
T_r with the common target as in experiments/revision17_summary.py (recovery, time_records): the target is the higher
pre-change attenuation of the restart baselines that did not fail; the restart baselines are read from the Rule 17d
records (results/r17d/eval), the proposed method from the Rule 17 shards (results/r17/shards), as in make_tables.py.
For each run that reconverged, n = end of the first frame of the ten-frame interval minus the change point of the last
detection (with a detection frame ending after the change sample 8000) that ended at or before this frame.
Regime of eq. (7): n <= M + H (sigma_pre^2), M + H < n < 2M (separate full-order solve), n >= 2M (highest order).
Checks: the median over the 13 conditions of the condition-wise median T_r is 0.08 s and 6 runs do not reconverge (Table 4).
Usage: python paper/v4/checks/variance_regime.py   (writes variance_regime.json next to this script)
"""
import glob, json, pathlib, statistics
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent / 'results'
CHANGE, HOP, H, M, CHANGE_SAMPLE = 63, .016, 128, 512, 8000
L2 = ['RLS + det', 'SFTF-H + det']
EA = [('A', n, s) for s in ('S1 src 10cm', 'S2 src 30cm') for n in ('ar1', 'harmonic')] + [('A', 'ar1', 'S7 rd abrupt')]


def nr_trace(row):
    tp, up = np.asarray(row['tp'], float), np.asarray(row['up'], float)
    nr = np.full(len(tp), np.nan)
    w = np.lib.stride_tricks.sliding_window_view
    with np.errstate(divide='ignore', invalid='ignore'):
        nr[3:] = 10 * np.log10(w(up, 4).sum(1) / w(tp, 4).sum(1))
    return nr, float(np.median(nr[CHANGE - 16:CHANGE]))


def start_frame(nr, level, failed, margin=3., length=10):
    streak = 0
    if not failed:
        for h in range(CHANGE, len(nr)):
            streak = streak + 1 if nr[h] >= level - margin else 0
            if streak == length:
                return h - length + 1
    return None


def wanted(name, cell):
    return len(cell) == 3 and ((name == 'E-A' and cell in EA) or (name == 'E-SW' and cell[0] == 'A'))


runs = {}
for name in ('E-A', 'E-SW'):
    for path in sorted(glob.glob(str(ROOT / 'r17' / 'shards' / name / 'part-*-of-8.jsonl'))):
        for line in open(path):
            e = json.loads(line); cell = tuple(e['cell'])
            if wanted(name, cell):
                for r in e['records']:
                    if r['method'] == 'proposed':
                        runs.setdefault((name, cell, e['seed']), {})['proposed'] = r
    for path in sorted(glob.glob(str(ROOT / 'r17d' / 'eval' / name / 'part*.jsonl'))):
        for line in open(path):
            e = json.loads(line); cell = tuple(e['cell'])
            if wanted(name, cell):
                for r in e['records']:
                    if r['method'] in L2:
                        runs[(name, cell, e['seed'])][r['method']] = r
assert len(runs) == 520 and all(set(v) == {'proposed', *L2} for v in runs.values())
counts = {'n<=M+H': 0, 'M+H<n<2M': 0, 'n>=2M': 0, 'reconverged without a prior detection': 0, 'not reconverged': 0}
tr = {}
for key, rows in runs.items():
    levels = [nr_trace(rows[m])[1] for m in L2 if not rows[m]['fail']]
    assert levels   # no run of these conditions has both restart baselines failed
    p = rows['proposed']; nr, _ = nr_trace(p)
    h = start_frame(nr, max(levels), p['fail'])
    tr.setdefault(key[:2], []).append(max(0, (len(nr) - 1 if h is None else h) - CHANGE) * HOP)
    if h is None:
        counts['not reconverged'] += 1; continue
    end = (h + 1) * H
    dets = [(stop, tau) for stop, tau in p['detections'] if CHANGE_SAMPLE < stop <= end]
    if not dets:
        counts['reconverged without a prior detection'] += 1; continue
    n = end - dets[-1][1]
    counts['n<=M+H' if n <= M + H else 'M+H<n<2M' if n < 2 * M else 'n>=2M'] += 1
med = statistics.median(statistics.median(v) for v in tr.values())
assert len(tr) == 13 and abs(med - .08) < 1e-9 and counts['not reconverged'] == 6
out = dict(runs=len(runs), conditions=len(tr), median_Tr_s=med, counts=counts)
(HERE / 'variance_regime.json').write_text(json.dumps(out, indent=1) + '\n')
print(json.dumps(out, indent=1))
