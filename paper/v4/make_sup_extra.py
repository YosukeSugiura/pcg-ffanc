"""Supplement extras: detector timing table, true-change-time table, microcontroller breakdown table and figure.
Sources: checks/detector_timing.json (copy of results/r17_extra/detector_timing.json, r17d/eval-results),
../../results/r17d/oracle/summary.json, checks/mcu/*.log.gz.
Run after make_tables.py, which rewrites the tables directory."""
import gzip, json, pathlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D = pathlib.Path(__file__).resolve().parent
T = D / 'tables'
vals = {}

# --- detector timing
g = {x['group']: x for x in json.load(open(D / 'checks/detector_timing.json'))['groups'] if x['kind'] == 'abrupt'}
rows = [('Room~A', 'A'), ('Room~B', 'B'), ('Room~C', 'C'), ('Measured paths', 'M'), ('$\\hat s$ error', 'E-SE (secondary, room A)')]
L = ['\\begin{tabular}{lccccc}', '\\hline',
     'Set & Runs & Detected & Delay [ms] & Error of $\\hat\\tau$ [ms] & $|$Error$|$ [ms] \\\\', '\\hline']
f = lambda s: ('%g (%g to %g)' % (s['median'], s['q25'], s['q75'])).replace('-', '$-$')
for lab, k in rows:
    x = g[k]
    L.append('%s & %d & %d & %s & %s & %s \\\\' % (lab, x['runs'], x['detected_runs'], f(x['delay_ms']), f(x['change_point_error_ms']), f(x['abs_change_point_error_ms'])))
L += ['\\hline', '\\end{tabular}']
(T / 'tab_dettime.tex').write_text('\n'.join(L) + '\n')

# --- true change time
cells = json.load(open(D / '../../results/r17d/oracle/summary.json'))['cells']
M = [('proposed', 'Proposed'), ('RLS + det', 'RLS+det'), ('SFTF-H + det', 'SFTF-H+det'), ('D1 FD-FxNLMS + det', 'FD+det'), ('D2 switching FD-FxNLMS + det', 'S-FD+det')]
get = {(tuple(c['cell']), c['method'], c['metric']): c for c in cells}
order = [(r, n, s) for s in ('S2 src 30cm', 'R2 rig 30cm') for r in 'ABC' for n in ('ar1', 'harmonic') if ((r, n, s), 'proposed', 'NR_early') in get]
L = ['\\begin{tabular}{l' + 'c' * (len(M) + 2) + '}', '\\hline',
     'Condition & ' + ' & '.join(m[1] for m in M) + ' & $T_{\\rm r}$ Prop. & $T_{\\rm r}$ RLS+det \\\\', '\\hline']
for c in order:
    lab = '%s, %s, %s' % (c[0], 'AR(1)' if c[1] == 'ar1' else 'harm.', 'source' if c[2].startswith('S2') else 'unit')
    z = lambda v: ('%.1f' % (-v)).replace('-0.0', '0.0')
    a = ['%s / %s' % (z(get[c, m, 'NR_early']['own_detection']['median']), z(get[c, m, 'NR_early']['oracle']['median'])) for m, _ in M]
    t = ['%.2f / %.2f' % (get[c, m, 'Tr_common']['own_detection']['median'], get[c, m, 'Tr_common']['oracle']['median']) for m in ('proposed', 'RLS + det')]
    L.append(lab + ' & ' + ' & '.join(a + t) + ' \\\\')
L += ['\\hline', '\\end{tabular}']
(T / 'tab_oracle.tex').write_text('\n'.join(L) + '\n')
vals['oracle_conditions'] = len(order)

# --- microcontroller
def load(name):
    rows, hz = [], None
    for l in gzip.open(D / 'checks/mcu' / name, 'rt'):
        try: d = json.loads(l)
        except ValueError: continue
        if d['kind'] == 'header': hz = d['core_clock_hz']
        if d['kind'] == 'frame': rows.append(d)
    for r in rows: r['ms'] = r['cycles'] / hz * 1e3
    return rows
p = load('proposed_opt3_board.log.gz'); fd = load('fd_fxnlms_board.log.gz')
def cat(r):
    if r['detected']: return 'Detection frame'
    if r['branch'] == 'recovery': return 'Recovery phase, other frames'
    if r['screened']: return 'Stage-2 test without detection'
    it = r['iterations']
    return 'No stage-2 test, %s PCG iteration%s' % (('%d' % it, '' if it == 1 else 's') if it < 3 else ('3 or more', 's'))
groups = {}
for r in p: groups.setdefault(cat(r), []).append(r['ms'])
keys = sorted([k for k in groups if k.startswith('No stage-2')]) + ['Stage-2 test without detection', 'Detection frame', 'Recovery phase, other frames']
L = ['\\begin{tabular}{lrccc}', '\\hline', 'Frames & $N$ & Median & Max. & Above [\\%] \\\\', '\\hline']
fmt = lambda v: ('%.1f' % v) if v < 100 else ('%.0f' % v)
for k in keys:
    t = np.array(groups[k]); vals[k] = dict(n=int(t.size), median=float(np.median(t)), max=float(t.max()), above=float(100 * np.mean(t > 16)))
    L.append('%s & %d & %s & %s & %.1f \\\\' % (k, t.size, fmt(np.median(t)), fmt(t.max()), 100 * np.mean(t > 16)))
L += ['\\hline', '\\end{tabular}']
(T / 'tab_mcu_breakdown.tex').write_text('\n'.join(L) + '\n')
assert sum(len(v) for v in groups.values()) == len(p)

plt.rcParams.update({'font.family': 'serif', 'font.size': 8, 'axes.linewidth': .6})
case = 'A_harmonic_S2_seed300'
fig, ax = plt.subplots(figsize=(5.0, 2.3))
x = [r for r in p if r['case'] == case]; y = [r for r in fd if r['case'] == case]
ax.plot([r['frame'] * 0.016 for r in x], [r['ms'] for r in x], color='#1f4e9c', lw=.9, label='Proposed')
ax.plot([r['frame'] * 0.016 for r in y], [r['ms'] for r in y], color='#c04040', lw=1.1, ls=(0, (6, 1.5, 1, 1.5)), label='FD-FxNLMS')
ax.axhline(16, color='black', lw=1.2, ls=(0, (4, 2)), zorder=5)
ax.text(4.97, 19, 'Frame period, 16 ms', ha='right', va='bottom', fontsize=8, bbox=dict(fc='white', ec='none', pad=.8), zorder=6)
ax.set_yscale('log'); ax.set_ylim(1, 2000); ax.set_xlim(0, 5)
ax.set_xlabel('Time [s]', labelpad=1); ax.set_ylabel('Execution time [ms]', labelpad=2)
ax.legend(loc='upper right', frameon=False, ncol=2, handlelength=3.0, columnspacing=1.2)
fig.tight_layout(pad=.3)
fig.savefig(D / 'figs/fig_mcu_time.pdf', bbox_inches='tight', pad_inches=.04, metadata={'CreationDate': None})
json.dump(vals, open(D / 'checks/sup_extra_values.json', 'w'), indent=1)
for k in keys: print(k, vals[k])
