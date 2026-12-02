"""Tables of the laboratory-measured paths (Rule 17f, E-LAB).
Sources: checks/lab_summary.json (copy of results/r17f/summary.json, branch r17f/lab, commit 1c01816b),
checks/lab_paths.json (copy of results/r17f/paths.json, same commit).
Writes tables/tab_lab.tex (main text), tables/tab_lab_noninf.tex (Supplement) and checks/lab_values.json.
Run after make_tables.py, which rewrites the tables directory."""
import json, pathlib, statistics as st
D = pathlib.Path(__file__).resolve().parent
T = D / 'tables'
S = json.load(open(D / 'checks/lab_summary.json'))
P = json.load(open(D / 'checks/lab_paths.json'))
assert S['runs'] == 9360
med = {(x['cell'][1], x['cell'][2], x['method']): x for x in S['medians']}
cmp_ = {(x['cell'][1], x['cell'][2], x['method'], x['metric']): x for x in S['comparisons']}
det = {(x['cell'][1], x['cell'][2]): x['detected'] for x in S['rule17']['detections']}
NOISES = [('ar1', 'AR(1) noise'), ('harmonic', 'Harmonic noise')]
MAIN = [('S8 stationary', 'None'), ('LAB R02_f', 'S 2'), ('LAB R05_f', 'S 5'),
        ('LAB R10_f', 'S 10'), ('LAB R20_f', 'S 20'),
        ('LAB R10_t', 'T 10'), ('LAB R20_t', 'T 20')]
SUPP = [('LAB R02_t', 'T 2'), ('LAB R05_t', 'T 5')]
REF = [('RLS + det', 'RLS+det'), ('SFTF-H + det', 'SFTF-H+det')]
num = lambda v, d=1: ('%.*f' % (d, v)).replace('-', '$-$')

# --- main-text table: medians of the proposed method, RLS+det and FD-FxNLMS
L = ['\\begin{tabular}{@{}lccccccccc@{}}', '\\hline',
     ' & & \\multicolumn{3}{c}{$\\Ae$ [dB]} & \\multicolumn{3}{c}{$\\Al$ [dB]} & \\multicolumn{2}{c}{$T_{\\rm r}$ [s]}\\\\',
     'Move & Det. & Prop. & RLS+det & FD & Prop. & RLS+det & FD & Prop. & RLS+det\\\\', '\\hline']
for n, nl in NOISES:
    L.append('\\multicolumn{10}{@{}l}{\\emph{%s}}\\\\' % nl)
    for c, cl in MAIN:
        a = [num(med[n, c, m]['A_early']) for m in ('proposed', 'RLS + det', 'FD-FxNLMS')]
        b = [num(med[n, c, m]['A_late']) for m in ('proposed', 'RLS + det', 'FD-FxNLMS')]
        t = ['--' if med[n, c, m]['T_r'] is None else '%.2f' % med[n, c, m]['T_r'] for m in ('proposed', 'RLS + det')]
        L.append(' & '.join([cl, '--' if c.startswith('S8') else str(det[n, c])] + a + b + t) + '\\\\')
L += ['\\hline', '\\end{tabular}']
(T / 'tab_lab.tex').write_text('\n'.join(L) + '\n')

# --- Supplement table: HL estimates and lower limits against the restart baselines
mark = lambda x: '' if x['noninferior'] else '$^\\ast$'
L = ['\\begin{tabular}{@{}llcccc@{}}', '\\hline',
     ' & & \\multicolumn{2}{c}{$\\Ae$ [dB]} & \\multicolumn{2}{c}{$\\Al$ [dB]}\\\\',
     'Move & Noise & RLS+det & SFTF-H+det & RLS+det & SFTF-H+det\\\\', '\\hline']
for rows in (MAIN, SUPP):
    for c, cl in rows:
        for n, nl in NOISES:
            z = []
            for met in ('A_early', 'A_late'):
                for m, _ in REF:
                    x = cmp_[n, c, m, met]
                    z.append('%s (%s)%s' % (num(x['hl'], 2), num(x['ci95'][0], 2), mark(x)))
            L.append(' & '.join([cl, 'AR(1)' if n == 'ar1' else 'harm.'] + z) + '\\\\')
    L.append('\\hline')
L += ['\\end{tabular}']
(T / 'tab_lab_noninf.tex').write_text('\n'.join(L) + '\n')

# --- values quoted in the text
chg = [(n, c) for n, _ in NOISES for c, _ in MAIN[1:]]
FD6 = ['FD-FxNLMS', 'MFBLMS', 'convex FD-FxNLMS', 'FDKF', 'D1 FD-FxNLMS + det', 'D2 switching FD-FxNLMS + det']
RLS3 = ['RLS', 'VFF-RLS', 'RLS + CUSUM']
def labels(ms, met):
    out = {}
    for n, c in chg:
        for m in ms:
            k = cmp_[n, c, m, met]['label']; out[k] = out.get(k, 0) + 1
    return out
hl = lambda cells, met: [cmp_[n, c, m, met]['hl'] for n, c in cells for m, _ in REF]
V = dict(
    counts=S['counts'],
    Tr_median_of_medians={m: st.median(med[n, c, m]['T_r'] for n, c in chg) for m in ('proposed', 'RLS + det', 'SFTF-H + det', 'RLS', 'FD-FxNLMS')},
    labels_FD6={met: labels(FD6, met) for met in ('A_early', 'A_late', 'T_r')},
    labels_RLS3={met: labels(RLS3, met) for met in ('A_early', 'A_late', 'T_r')},
    hl_early_range=[min(hl(chg, 'A_early')), max(hl(chg, 'A_early'))],
    hl_late_to_source_2_10=[min(hl([(n, c) for n, c in chg if c[-1] == 'f' and 'R20' not in c], 'A_late')), max(hl([(n, c) for n, c in chg if c[-1] == 'f' and 'R20' not in c], 'A_late'))],
    hl_late_to_source_20=hl([(n, 'LAB R20_f') for n, _ in NOISES], 'A_late'),
    hl_late_sideways=[min(hl([(n, c) for n, c in chg if c[-1] == 't'], 'A_late')), max(hl([(n, c) for n, c in chg if c[-1] == 't'], 'A_late'))],
    hl_late_stationary=hl([(n, 'S8 stationary') for n, _ in NOISES], 'A_late'),
    detections={'%s|%s' % k: v for k, v in det.items()},
    causality_margin_m=[min(v['causality_margin_m'] for v in P['takes'].values() if 'causality_margin_m' in v),
                        max(v['causality_margin_m'] for v in P['takes'].values() if 'causality_margin_m' in v)],
    latency_samples_48k=P['latency_samples_48k'],
    shifts_48k={k: v['shift_samples_48k'] for k, v in P['takes'].items() if 'shift_samples_48k' in v},
)
V['causality_margin_ms'] = [1e3 * m / P['sound_speed_m_per_s'] for m in V['causality_margin_m']]
(D / 'checks/lab_values.json').write_text(json.dumps(V, indent=1) + '\n')
print(json.dumps({k: V[k] for k in V if k not in ('counts', 'detections', 'shifts_48k')}, indent=1))
