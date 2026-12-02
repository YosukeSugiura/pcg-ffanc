"""Execution times on the MIMXRT1170-EVKB (Cortex-M7) from the UART logs in checks/mcu/.
Unparsable lines (UART loss) are skipped and counted. Frame period: 128 samples at 8 kHz = 16 ms."""
import gzip, json, os, numpy as np
D = os.path.dirname(os.path.abspath(__file__))
PERIOD = 16.0
def load(name):
    rows, bad, hdr = [], 0, None
    for l in gzip.open(os.path.join(D, 'mcu', name), 'rt'):
        if not l.strip(): continue
        try: d = json.loads(l)
        except ValueError: bad += 1; continue
        if d['kind'] == 'header': hdr = d
        if d['kind'] == 'frame': rows.append(d)
    hz = hdr['core_clock_hz']
    for r in rows: r['ms'] = r['cycles'] / hz * 1e3
    return rows, bad, hdr
def stats(t):
    t = np.asarray(t)
    return dict(n=int(t.size), median=float(np.median(t)), p99=float(np.percentile(t, 99)), max=float(t.max()),
                mean=float(t.mean()), above_pct=float(100 * np.mean(t > PERIOD)))
p, pbad, ph = load('proposed_opt3_board.log.gz')
f, fbad, fh = load('fd_fxnlms_board.log.gz')
out = dict(period_ms=PERIOD, proposed_header=ph, fd_header=fh, unparsable_lines=dict(proposed=pbad, fd=fbad),
           frames_per_case={c: sum(r['case'] == c for r in p) for c in sorted({r['case'] for r in p})},
           fd=stats([r['ms'] for r in f]),
           proposed_all=stats([r['ms'] for r in p]),
           proposed_normal=stats([r['ms'] for r in p if r['branch'] == 'normal']),
           proposed_recovery=stats([r['ms'] for r in p if r['branch'] == 'recovery']))
fdmean = out['fd']['mean']; fdmax = out['fd']['max']
out['ratio_mean_all'] = out['proposed_all']['mean'] / fdmean
out['ratio_max'] = out['proposed_all']['max'] / fdmax
out['ratio_mean_per_case'] = {c: float(np.mean([r['ms'] for r in p if r['case'] == c])) / fdmean for c in out['frames_per_case']}
json.dump(out, open(os.path.join(D, 'mcu_timing.json'), 'w'), indent=1)
for k in ('fd', 'proposed_all', 'proposed_normal', 'proposed_recovery'): print(k, {a: round(b, 2) for a, b in out[k].items()})
print('ratios', round(out['ratio_mean_all'], 2), round(out['ratio_max'], 1), {k: round(v, 2) for k, v in out['ratio_mean_per_case'].items()})
print(out['frames_per_case'], out['unparsable_lines'])

# Operation counts of the update on the same six runs (Python reference, counter of the proposed method per frame;
# checks/mcu/opcount_six_runs.json) against FD-FxNLMS (adaptation count per frame, tables/values.json).
ops = json.load(open(os.path.join(D, 'mcu', 'opcount_six_runs.json')))
fd_ops = json.load(open(os.path.join(D, '..', 'tables', 'values.json')))['costs']['A|FD-FxNLMS']['adaptation_mean']
out['ops_fd_per_frame'] = fd_ops
out['ops_ratio_mean_per_case'] = {c: float(np.mean(v['flops'])) / fd_ops for c, v in ops.items()}
out['ops_ratio_max'] = max(max(v['flops']) for v in ops.values()) / fd_ops
out['mean_ms_per_case'] = {c: float(np.mean([r['ms'] for r in p if r['case'] == c])) for c in out['frames_per_case']}
out['time_over_ops_ratio'] = {c: out['ratio_mean_per_case'][c] / out['ops_ratio_mean_per_case'][c] for c in out['frames_per_case']} | {'max': out['ratio_max'] / out['ops_ratio_max']}
json.dump(out, open(os.path.join(D, 'mcu_timing.json'), 'w'), indent=1)
print('ops ratios', {k: round(v, 1) for k, v in out['ops_ratio_mean_per_case'].items()}, round(out['ops_ratio_max'], 0), {k: round(v, 2) for k, v in out['time_over_ops_ratio'].items()}, {k: round(v, 1) for k, v in out['mean_ms_per_case'].items()})
