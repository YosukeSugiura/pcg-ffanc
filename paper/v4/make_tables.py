"""Generate the LaTeX tables of manuscript v4 from the Rule 17 or Rule 17d results (seeds 1000-1039).

Usage: python paper/v4/make_tables.py   (from any directory)
Switch RESULTS below: 'r17d' (Rule 17d re-evaluation, the 8 retuned methods replaced) or 'r17' (Rule 17; reproduces
the committed tables exactly).
Sources (no simulation is run):
  results/r17d/eval/summary.json (RESULTS = 'r17d') or results/r17/summary.json (RESULTS = 'r17')
                                                 all evaluation numbers
  results/r17/costs_ablation_sets.json           operation counts of the ablation variants on matching hops
  results/r17/shards/*/part-*.jsonl              only the recorded parameters ("prm") of each method (settings table)
  results/r17d/eval/E-*/part*.jsonl              "prm" of the retuned methods (RESULTS = 'r17d' only; they replace the r17 records)
  results/r17d/tune/selected.json                list of the retuned methods (_changed_methods)
  results/r17/theory/*                           V1/V2 summary and per-run records
Sign convention of all differences: proposed minus comparison method (negative favors the proposed method).
Outputs: paper/v4/tables/*.tex and paper/v4/tables/values.json (numbers quoted in the text).
"""
import glob, json, pathlib, statistics, subprocess

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = HERE / 'tables'
RESULTS = 'r17d'   # 'r17d' or 'r17' (see the docstring)
SUMMARY = {'r17': ROOT / 'results' / 'r17' / 'summary.json',
           'r17d': ROOT / 'results' / 'r17d' / 'eval' / 'summary.json'}[RESULTS]
# Methods re-run in Rule 17d (their records in results/r17/shards are replaced); empty for 'r17'.
RETUNED = json.loads((ROOT / 'results/r17d/tune/selected.json').read_text())['_changed_methods'] if RESULTS == 'r17d' else []
S = json.loads(SUMMARY.read_text())

ROOMS = [('A', 'Room~A'), ('B', 'Room~B'), ('C', 'Room~C'), ('M_MM', 'Measured'), ('E-SE', '$\\hat s$ error')]
LAYERS = [('FD', 'FD'), ('RLS', 'RLS')]
SCOPES = [('at_least_20', 'detected'), ('under_20', 'missed'), ('stationary', 'stationary'), ('total', 'all')]
THEORY_COMMIT = 'd08518b'
SC = dict(SCOPES)
FD = ['FD-FxNLMS', 'MFBLMS', 'convex FD-FxNLMS', 'FDKF', 'D1 FD-FxNLMS + det', 'D2 switching FD-FxNLMS + det', 'D3 FDKF + det']
RLS = ['RLS', 'VFF-RLS', 'RLS + CUSUM']
L2 = ['RLS + det', 'SFTF-H + det']
ABL = ['abl_old_apcg', 'abl_tailgain', 'abl_restart', 'abl_no_detector']
NAME = {'proposed': 'Proposed', 'convex FD-FxNLMS': 'Convex FD-FxNLMS', 'D1 FD-FxNLMS + det': 'FD-FxNLMS+det',
        'D2 switching FD-FxNLMS + det': 'S-FD-FxNLMS+det', 'D3 FDKF + det': 'FDKF+det',
        'RLS + CUSUM': 'RLS+CUSUM', 'RLS + det': 'RLS+det', 'SFTF-H + det': 'SFTF-H+det',
        'abl_old_apcg': 'Earlier three-phase version', 'abl_tailgain': 'With a gain for the tail taps', 'abl_restart': 'Restart without anchor',
        'abl_no_detector': 'Without the detector'}
SET_ROOM = {'E-A': 'A', 'E-SW': 'A', 'E-SP': 'A', 'E-B': 'B', 'E-C': 'C', 'E-MM': 'M_MM', 'E-SE': 'E-SE'}
SCEN_ORDER = ['S8 stationary', 'S1 src 10cm', 'S2 src 30cm', 'S5 src 30cm cont', 'S7 rd abrupt', 'R1 rig 10cm', 'R2 rig 30cm',
              'R3 rig 30cm cont', 'E-SW 02cm', 'E-SW 05cm', 'E-SW 20cm', 'E-SW 60cm', 'E-SP 0.125mps', 'E-SP 0.25mps', 'E-SP 1mps',
              'MM-5', 'MM-10', 'MM-30', 'MM-stair']
SCEN_LABEL = {'S8 stationary': 'stationary', 'S1 src 10cm': 'source move, 10~cm', 'S2 src 30cm': 'source move, 30~cm',
              'S5 src 30cm cont': 'continuous source move, 30~cm', 'S7 rd abrupt': 'path replacement',
              'R1 rig 10cm': 'unit move, 10~cm', 'R2 rig 30cm': 'unit move, 30~cm',
              'R3 rig 30cm cont': 'continuous unit move, 30~cm', 'E-SW 02cm': 'source move, 2~cm', 'E-SW 05cm': 'source move, 5~cm',
              'E-SW 20cm': 'source move, 20~cm', 'E-SW 60cm': 'source move, 60~cm', 'E-SP 0.125mps': 'continuous source move at 0.125~m/s',
              'E-SP 0.25mps': 'continuous source move at 0.25~m/s', 'E-SP 1mps': 'continuous source move at 1.0~m/s',
              'MM-5': 'source move, 5~cm', 'MM-10': 'source move, 10~cm', 'MM-30': 'source move, 30~cm', 'MM-stair': 'six 5~cm steps'}
# Short scenario names for the condition column of the tables (no internal codes).
SCEN_SHORT = {'S8 stationary': 'stationary', 'S1 src 10cm': 'source 10~cm', 'S2 src 30cm': 'source 30~cm',
              'S5 src 30cm cont': 'source 30~cm, cont.', 'S7 rd abrupt': 'path replacement',
              'R1 rig 10cm': 'unit 10~cm', 'R2 rig 30cm': 'unit 30~cm', 'R3 rig 30cm cont': 'unit 30~cm, cont.',
              'MM-5': 'source 5~cm', 'MM-10': 'source 10~cm', 'MM-30': 'source 30~cm', 'MM-stair': 'six 5~cm steps'}
SET_LABEL = {'E-A': 'Room~A', 'E-SW': 'Room~A, displacement', 'E-SP': 'Room~A, speed', 'E-B': 'Room~B', 'E-C': 'Room~C',
             'E-MM': 'Measured paths', 'E-SE': 'Room~A, $\\hat s$ error'}
METRIC_LABEL = {'A1': '$\\Ae$', 'A2': '$\\Al$'}   # early and late attenuation A = -NR
NR_METRICS = ('A1', 'A2')   # metrics that are NR levels or NR differences (negated for the attenuation)
VALUES = {'sign_convention': 'A = -NR [dB], higher = better. Every difference of attenuation is proposed minus method '
                             '(positive favors the proposed method). Keys with att in the name are attenuation; the other NR '
                             'keys are kept with the NR sign (NR = 10 log10 residual/primary, negative).'}


def neg(v):
    """Attenuation of an NR level, or the attenuation difference of an NR difference (0.0 - v avoids -0.00)."""
    return 0.0 - v


def att_ci(ci):
    """Interval of an attenuation difference from the interval of the NR difference (the bounds swap)."""
    return [neg(ci[1]), neg(ci[0])]


def nm(m): return NAME.get(m, m)


def ck(c): return tuple(c)


def _two(x):
    """Two significant digits. Values of 1000 or more in scientific notation."""
    if x >= 1000:
        e = len(str(int(x))) - 1; m = x / 10 ** e
        return f'${m:.1f}\\times10^{{{e}}}$'
    return f'{x:#.2g}'.rstrip('.') if x < 10 else f'{x:.0f}'


def mops(x):
    """Operations in units of 10^6."""
    return _two(x / 1e6)


def rat(x):
    return _two(x)


def sci(x):
    e = int(f'{x:e}'.split('e')[1]); m = x / 10 ** e
    if round(m, 1) >= 10: m /= 10; e += 1
    return f'${m:.1f}\\times10^{{{e}}}$'


def se_level(c):
    return '' if len(c) < 4 else (' ($-20$~dB)' if abs(c[3] - 0.1) < 1e-9 else ' ($-10$~dB)')


def cell_label(c):
    return f"{c[0].replace('M_MM', 'M')}, {'AR(1)' if c[1] == 'ar1' else 'harm.'}, {SCEN_SHORT[c[2]]}{se_level(c)}"


def counts_index(key):
    """Counts per room, group, detection scope and metric. The scope 'total' is the sum over the scopes of summary.json."""
    ci = {(x['room'], x['layer'], x['scope'], x['metric']): x['counts'] for x in S[key]}
    tot = {}
    for (r, l, s, m), c in ci.items():
        t = tot.setdefault((r, l, 'total', m), {})
        for k, v in c.items(): t[k] = t.get(k, 0) + v
    return ci | tot


def fmt_counts(c, mixed):
    if c is None: return '--'
    if not mixed: assert c.get('mixed', 0) == 0
    ks = ['better', 'worse', 'mixed', 'no decision'] if mixed else ['better', 'worse', 'no decision']
    return '/'.join(str(c.get(k, 0)) for k in ks)


def _count_rows(cols):
    L = []
    for room, rl in ROOMS:
        first_room = True
        for layer, ll in LAYERS:
            first_layer = True
            written = 0
            for scope, sl in SCOPES:
                ent = [f(room, layer, scope) for f in cols]
                if all(e == '--' for e in ent): continue
                if scope == 'total' and written < 2: continue   # one scope only: the total repeats it
                written += 1
                L.append(f"{rl if first_room else ''} & {ll if first_layer else ''} & {sl} & " + ' & '.join(ent) + '\\\\')
                first_room = first_layer = False
        L.append('\\hline')
    return L


def table_counts():
    ci = counts_index('counts')
    g = lambda metric, mixed: (lambda r, l, s: fmt_counts(ci.get((r, l, s, metric)), mixed))
    L = ['\\begin{tabular}{lllccccc}', '\\hline',
         'Room & Group & Conditions & $\\Ae$, $\\Al$ & $\\Ae$ & $\\Al$ & $T_{\\rm r}$ common & $T_{\\rm r}$ own\\\\', '\\hline']
    L += _count_rows([g('A1+A2', True), g('A1', False), g('A2', False), g('Tr_common', False), g('Tr_own', False)])
    L.append('\\end{tabular}')
    (OUT / 'tab_counts.tex').write_text('\n'.join(L) + '\n')
    VALUES['counts'] = {'|'.join(k): c for k, c in ci.items()}


def table_counts_sensitivity():
    ci = counts_index('counts'); cf = counts_index('combined_family_counts'); ex = counts_index('excluding_all_failed_counts')
    VALUES['count_variants_differing'] = [
        {'key': '|'.join(k), 'variant': name, 'main': ci[k], 'variant_counts': other.get(k)}
        for k in ci if k[2] != 'total' for name, other in (('combined_family', cf), ('excluding_all_failed', ex)) if other.get(k) != ci[k]]
    L = ['\\begin{tabular}{lllccc}', '\\hline',
         'Room & Group & Conditions & $T_{\\rm r}$, 6~dB, 5 frames & attenuation, one Holm correction & attenuation, without all-failed condition\\\\', '\\hline']
    L += _count_rows([lambda r, l, s: fmt_counts(ci.get((r, l, s, 'Tr_sensitivity')), False),
                      lambda r, l, s: fmt_counts(cf.get((r, l, s, 'A1+A2')), True),
                      lambda r, l, s: fmt_counts(ex.get((r, l, s, 'A1+A2')), True)])
    L.append('\\end{tabular}')
    (OUT / 'tab_counts_sens.tex').write_text('\n'.join(L) + '\n')


def table_detections():
    det = {}
    for x in S['detections']:
        c = x['cell']; det.setdefault((x['set'], c[2], se_level(c)), {})[c[1]] = x
    L = ['\\begin{tabular}{llcc}', '\\hline', 'Conditions & Scenario & AR(1) & Harmonic\\\\', '\\hline']
    for s in ['E-A', 'E-SW', 'E-SP', 'E-B', 'E-C', 'E-MM', 'E-SE']:
        keys = sorted([k for k in det if k[0] == s], key=lambda k: (SCEN_ORDER.index(k[1]), k[2]))
        for i, k in enumerate(keys):
            v = det[k]
            f = lambda n: f"{v[n]['detected']} ({v[n]['alarms']})" if n in v else '--'
            L.append(f"{SET_LABEL[s] if i == 0 else ''} & {SCEN_LABEL[k[1]]}{k[2]} & {f('ar1')} & {f('harmonic')}\\\\")
        L.append('\\hline')
    L.append('\\end{tabular}')
    (OUT / 'tab_detections.tex').write_text('\n'.join(L) + '\n')
    VALUES['detections'] = [{k: x[k] for k in ('set', 'cell', 'detected', 'alarms', 'scope')} for x in S['detections']]


def is_unit(cell):
    """Unit moves (rig, scenario ids R1-R3). Table 4 keeps only the source moves and path replacements."""
    return str(cell[2]).startswith('R')


def table_recovery():
    table_recovery_variant(('Tr_common',), 'tab_recovery', unit=False)
    table_recovery_variant(('Tr_common', 'Tr_own'), 'tab_recovery_full', unit=False)
    table_recovery_variant(('Tr_common',), 'tab_recovery_unit', unit=True)
    # runs excluded per room (both restart baselines failed): one count per condition, identical for all methods
    ex = {}
    for x in S['recovery']:
        ex.setdefault((SET_ROOM[x['set']], ck(x['cell']), x['metric']), {})[x['method']] = x['excluded']
    for key, vals_by_method in ex.items():
        assert len(set(vals_by_method.values())) == 1, key
    for unit, name in ((False, 'recovery_excluded_source'), (True, 'recovery_excluded_unit')):
        per = {r: 0 for r, _ in ROOMS}
        for (r, c, metric), vals_by_method in ex.items():
            if metric == 'Tr_common' and is_unit(c) == unit:
                per[r] += next(iter(vals_by_method.values()))
        VALUES[name] = per


def table_recovery_variant(metrics, fname, unit):
    """Median over the abrupt-change cells of the cell-wise median T_r; in parentheses unrecovered runs.
    unit=False: source moves and path replacements (Table 4); unit=True: unit moves only (Supplement)."""
    rec = {}
    for x in S['recovery']:
        if is_unit(x['cell']) != unit: continue
        rec.setdefault((SET_ROOM[x['set']], x['method'], x['metric']), []).append(x)
    methods = ['proposed'] + FD + RLS + L2
    k = len(metrics)
    if k == 1:
        L = ['\\begin{tabular}{l' + 'c' * len(ROOMS) + '}', '\\hline', 'Method & ' + ' & '.join(rl for _, rl in ROOMS) + '\\\\', '\\hline']
    else:
        L = ['\\begin{tabular}{l' + 'cc' * len(ROOMS) + '}', '\\hline',
             ' & ' + ' & '.join(f'\\multicolumn{{2}}{{c}}{{{rl}}}' for _, rl in ROOMS) + '\\\\',
             'Method & ' + ' & '.join(['common & own'] * len(ROOMS)) + '\\\\', '\\hline']
    vals = {}
    if k == 1 and not unit:   # number of runs per column (conditions times 40 seeds)
        L += ['Runs & ' + ' & '.join(str(40 * len(rec.get((r, 'proposed', 'Tr_common'), []))) for r, _ in ROOMS) + '\\\\', '\\hline']
    for m in methods:
        row = [nm(m)]
        for r, _ in ROOMS:
            for metric in ('Tr_common', 'Tr_own'):   # all metrics are stored; the table prints the requested ones
                xs = rec.get((r, m, metric), [])
                if not xs: vals[f'{r}|{m}|{metric}'] = None; continue
                med = statistics.median(x['quantiles'][1] for x in xs)
                un = sum(x['unrecovered'] for x in xs)
                vals[f'{r}|{m}|{metric}'] = {'median_of_cell_medians': med, 'unrecovered': un,
                                             'evaluated': sum(x['n'] for x in xs), 'excluded': sum(x['excluded'] for x in xs),
                                             'cells': len(xs)}
            for metric in metrics:
                v = vals[f'{r}|{m}|{metric}']
                row.append('--' if v is None else f"{v['median_of_cell_medians']:.2f} ({v['unrecovered']})")
        L.append(' & '.join(row) + '\\\\')
        if m in ('proposed', FD[-1], RLS[-1]): L.append('\\hline')
    L += ['\\hline', '\\end{tabular}']
    (OUT / f'{fname}.tex').write_text('\n'.join(L) + '\n')
    VALUES['recovery_unit' if unit else 'recovery'] = vals
    if not unit:
        VALUES['recovery_cells'] = [{k: x[k] for k in ('set', 'cell', 'method', 'metric', 'n', 'excluded', 'unrecovered', 'quantiles')}
                                    for x in S['recovery'] if x['method'] in ['proposed'] + L2 + ['FD-FxNLMS', 'RLS']]


def table_noninf():
    mc = {(x['room'], x['layer'], x['scope'], x['metric']): x['counts'] for x in S['margin_counts']}
    L = ['\\begin{tabular}{lcccccc}', '\\hline',
         ' & \\multicolumn{4}{c}{Restart baselines: non-inferiority shown} & \\multicolumn{2}{c}{RLS group: lower limit above $-$margin}\\\\',
         ' & \\multicolumn{2}{c}{all conditions} & \\multicolumn{2}{c}{without all-failed condition} & & \\\\',
         'Room & $\\Ae$ & $\\Al$ & $\\Ae$ & $\\Al$ & $\\Ae$ & $\\Al$\\\\', '\\hline']
    tot = {}

    def f(r, layer, scope, metric):
        c = mc[(r, layer, scope, metric)]
        for k, v in c.items(): tot['|'.join((layer, scope, metric, k))] = tot.get('|'.join((layer, scope, metric, k)), 0) + v
        s = f"{c['within_margin']}/{c['n']}"
        return s + (f" ({c['bonferroni_within_margin']})" if 'bonferroni_within_margin' in c else '')
    for r, rl in ROOMS:
        L.append(f"{rl} & {f(r, 'L2', 'all', 'A1')} & {f(r, 'L2', 'all', 'A2')} & {f(r, 'L2', 'excluding_all_failed', 'A1')} & "
                 f"{f(r, 'L2', 'excluding_all_failed', 'A2')} & {f(r, 'RLS', 'all', 'A1')} & {f(r, 'RLS', 'all', 'A2')}\\\\")
    # (revision 2026-11-30) the conditions in which only the primary path changed (source moves and path replacement),
    # counted from the same comparisons with the same criterion; no condition of this kind has all runs failed
    margin = {'A1': 1.0, 'A2': 0.5}
    cmp_ = [x for x in S['comparisons'] if x['metric'] in margin]

    def g(xs, methods, metric, bonf):
        xs = [x for x in xs if x['method'] in methods and x['metric'] == metric]
        s = f"{sum(x['ci95'][1] < margin[metric] for x in xs)}/{len(xs)}"
        return s + (f" ({sum(x['bonferroni_ci'][1] < margin[metric] for x in xs)})" if bonf else '')
    for layer, ms, bonf in (('L2', L2, True), ('RLS', RLS, False)):   # same criterion as the room rows
        for metric in margin:
            c = tot[f'{layer}|all|{metric}|within_margin'], tot[f'{layer}|all|{metric}|n']
            assert g(cmp_, ms, metric, False) == f'{c[0]}/{c[1]}', (layer, metric)
    prim = [x for x in cmp_ if not str(x['cell'][2]).startswith('S8') and not is_unit(x['cell'])]
    pa, pb = g(prim, L2, 'A1', True), g(prim, L2, 'A2', True)
    L += ['\\hline', f"Primary path only & {pa} & {pb} & {pa} & {pb} & {g(prim, RLS, 'A1', False)} & {g(prim, RLS, 'A2', False)}\\\\"]
    VALUES['noninf_primary_only_table'] = {'conditions': len({(x['set'], ck(x['cell'])) for x in prim}),
                                           'L2': [pa, pb], 'RLS': [g(prim, RLS, 'A1', False), g(prim, RLS, 'A2', False)]}
    # (revision 2026-12-01) closest lower limit to the margin among the primary-path-only comparisons
    # (stored intervals are other minus proposed; lower limit of proposed minus other = -ci95[1])
    VALUES['noninf_primary_only_closest'] = {
        m: (lambda x: {'lower_limit': -x['ci95'][1], 'bonferroni_lower_limit': -max(y['bonferroni_ci'][1] for y in prim if y['method'] in L2 and y['metric'] == m),
                       'method': x['method'], 'cell': list(map(str, x['cell'])), 'set': x['set']})(
            max((y for y in prim if y['method'] in L2 and y['metric'] == m), key=lambda y: y['ci95'][1])) for m in margin}
    L += ['\\hline', '\\end{tabular}']
    (OUT / 'tab_noninf.tex').write_text('\n'.join(L) + '\n')
    VALUES['noninf_totals'] = tot
    # cases without non-inferiority
    L = ['\\begin{tabular}{lllcrcrc}', '\\hline',
         'Condition & Method & Metric & Detection & HL [dB] & 95\\% CI [dB] & HL$^{\\rm s}$ [dB] & $n^{\\rm s}$\\\\', '\\hline']
    for x in S['l2_unestablished']:   # NR differences (proposed minus method) are shown as attenuation differences
        sp = x['successful_pairs']; ci = att_ci(x['ci95'])
        L.append(f"{cell_label(x['cell'])} & {nm(x['method'])} & {METRIC_LABEL[x['metric']]} & {SC[x['scope']]} & ${neg(x['hl']):+.2f}$ & "
                 f"$[{ci[0]:+.2f},\\,{ci[1]:+.2f}]$ & ${neg(sp['hl']):+.2f}$ & {sp['n']}\\\\")
    L += ['\\hline', '\\end{tabular}']
    (OUT / 'tab_unestablished.tex').write_text('\n'.join(L) + '\n')
    VALUES['l2_unestablished'] = [dict(x, att_hl=neg(x['hl']), att_ci95=att_ci(x['ci95']),
                                       att_successful_pairs_hl=neg(x['successful_pairs']['hl']),
                                       att_successful_pairs_ci95=att_ci(x['successful_pairs']['ci95'])) for x in S['l2_unestablished']]


def table_worse():
    tests = {(x['set'], ck(x['cell']), x['method'], x['metric']): x for x in S['tests']}
    L = ['\\begin{tabular}{llclccc}', '\\hline', 'Condition & Method & Detection & Metric & Median & HL & 95\\% CI of HL\\\\', '\\hline']
    notes = []
    for x in S['worse']:
        c = x['cell']; unit = '~s' if x['metric'].startswith('Tr') else '~dB'
        met = {'Tr_common': '$T_{\\rm r}$ common', 'Tr_own': '$T_{\\rm r}$ own', 'Tr_sensitivity': '$T_{\\rm r}$ 6~dB'}.get(x['metric'], METRIC_LABEL.get(x['metric']))
        # attenuation metrics: the NR differences (proposed minus method) are negated; T_r rows are unchanged
        s = neg if x['metric'] in NR_METRICS else (lambda v: v)
        ci = att_ci(x['ci95']) if x['metric'] in NR_METRICS else x['ci95']
        if x['metric'] in ('A1', 'A2') and x['scope'] == 'stationary':
            o = tests[(x['set'], ck(c), x['method'], 'A2' if x['metric'] == 'A1' else 'A1')]
            met += f"$^{{\\ast}}$"; notes.append((x, o))
        L.append(f"{cell_label(c)} & {nm(x['method'])} & {SC[x['scope']]} & {met} & ${s(x['median']):+.2f}${unit} & ${s(x['hl']):+.2f}${unit} & "
                 f"$[{ci[0]:+.2f},\\,{ci[1]:+.2f}]$\\\\")
    L += ['\\hline', '\\end{tabular}']
    (OUT / 'tab_worse.tex').write_text('\n'.join(L) + '\n')
    VALUES['worse'] = [dict({k: x[k] for k in ('set', 'cell', 'method', 'scope', 'metric', 'median', 'hl', 'ci95', 'holm_p', 'label')},
                            att_median=neg(x['median']), att_hl=neg(x['hl']), att_ci95=att_ci(x['ci95']))
                       if x['metric'] in NR_METRICS else {k: x[k] for k in ('set', 'cell', 'method', 'scope', 'metric', 'median', 'hl', 'ci95', 'holm_p', 'label')}
                       for x in S['worse']]
    VALUES['worse_stationary_other_metric'] = [{'cell': x['cell'], 'method': x['method'], 'metric': o['metric'], 'median': o['median'],
                                                'att_median': neg(o['median']), 'label': o['label']} for x, o in notes]


def diff_block(items):
    """Summary of NR differences (proposed minus variant, as stored in summary.json and results/r17b, r17c).
    Returns the NR-sign fields and the attenuation fields (att_, proposed minus variant, positive favors proposed)."""
    h = [x['hl'] for x in items]; ci = [x['ci95'] for x in items]
    a = [neg(v) for v in h]; aci = [att_ci(c) for c in ci]
    return {'cells': len(h),
            'median_hl': statistics.median(h), 'min_hl': min(h), 'max_hl': max(h),
            'ci_below0': sum(c[1] < 0 for c in ci), 'ci_above0': sum(c[0] > 0 for c in ci),
            'att_median_hl': statistics.median(a), 'att_min_hl': min(a), 'att_max_hl': max(a),
            'att_ci_below0': sum(c[1] < 0 for c in aci), 'att_ci_above0': sum(c[0] > 0 for c in aci)}


def table_ablation():
    comp = [x for x in S['comparisons'] if x['method'] in ABL]
    L = ['\\begin{tabular}{llccccc}', '\\hline',
         ' & & & \\multicolumn{3}{c}{$\\Ae$} & $\\Al$\\\\',
         'Variant & Room & Cond. & Median [dB] & Range [dB] & CI $<0$ / $>0$ & Median [dB]\\\\', '\\hline']
    vals = {}
    for m in ABL:
        for i, (r, rl) in enumerate([('A', 'Room~A'), ('B', 'Room~B'), ('C', 'Room~C')]):
            a = {mt: [x for x in comp if x['method'] == m and SET_ROOM[x['set']] == r and x['metric'] == mt] for mt in NR_METRICS}
            v = {mt: diff_block(a[mt]) for mt in NR_METRICS}
            vals[f'{m}|{r}'] = {'A1': v['A1'], 'A2': v['A2'], **{f'{mt}_{k}': val for mt in NR_METRICS for k, val in v[mt].items()}}
            L.append(f"{nm(m) if i == 0 else ''} & {rl} & {v['A1']['cells']} & ${v['A1']['att_median_hl']:+.2f}$ & "
                     f"$[{v['A1']['att_min_hl']:+.2f},\\,{v['A1']['att_max_hl']:+.2f}]$ & "
                     f"{v['A1']['att_ci_below0']} / {v['A1']['att_ci_above0']} & ${v['A2']['att_median_hl']:+.2f}$\\\\")
        L.append('\\hline')
    # No shrinkage and a single block, rerun with the proposed method on one CPU (results/r17b/comparisons.json).
    extra = json.loads((ROOT / 'results/r17b/comparisons.json').read_text())['comparisons']
    for m, name in (('abl_no_shrink', 'Without the shrinkage ($\\lambda_j=1$)'), ('abl_single_block', 'Single block ($J=1$)')):
        v = {mt: diff_block([x for x in extra if x['method'] == m and x['metric'] == mt]) for mt in NR_METRICS}
        vals[f'{m}|A'] = {'A1': v['A1'], 'A2': v['A2'], **{f'{mt}_{k}': val for mt in NR_METRICS for k, val in v[mt].items()}}
        L.append(f"{name} & Room~A & {v['A1']['cells']} & ${v['A1']['att_median_hl']:+.2f}$ & "
                 f"$[{v['A1']['att_min_hl']:+.2f},\\,{v['A1']['att_max_hl']:+.2f}]$ & "
                 f"{v['A1']['att_ci_below0']} / {v['A1']['att_ci_above0']} & ${v['A2']['att_median_hl']:+.2f}$\\\\")
        L.append('\\hline')
    # Fixed ridge toward the anchor, rerun with the proposed method on one CPU (results/r17c/summary.json).
    pc = json.loads((ROOT / 'results/r17c/summary.json').read_text())['per_condition']
    v = {}
    for mt in NR_METRICS:
        items = [{'hl': x['metrics'][mt]['hl'], 'ci95': x['metrics'][mt]['ci95']} for x in pc]
        v[mt] = diff_block(items)
    vals['abl_anchor_ridge|A'] = {'A1': v['A1'], 'A2': v['A2'], **{f'{mt}_{k}': val for mt in NR_METRICS for k, val in v[mt].items()}}
    L.append(f"Fixed ridge, leading taps ($\\beta=0.01$) & Room~A & {len(pc)} & ${v['A1']['att_median_hl']:+.2f}$ & "
             f"$[{v['A1']['att_min_hl']:+.2f},\\,{v['A1']['att_max_hl']:+.2f}]$ & "
             f"{v['A1']['att_ci_below0']} / {v['A1']['att_ci_above0']} & ${v['A2']['att_median_hl']:+.2f}$\\\\")
    fr = json.loads((ROOT / 'results/r17d/full_ridge/hl_summary.json').read_text())
    L.append(f"Fixed ridge, all taps ($\\beta=0.03$) & Room~A & {fr['A1']['n']} & ${fr['A1']['median_hl']:+.2f}$ & "
             f"$[{fr['A1']['min_hl']:+.2f},\\,{fr['A1']['max_hl']:+.2f}]$ & {fr['A1']['ci_below0_att']} / {fr['A1']['ci_above0_att']} & ${fr['A2']['median_hl']:+.2f}$\\\\")
    ra = json.loads((ROOT / 'results/r17e/summary.json').read_text())   # Rule 17e, attenuation, proposed minus variant
    rc = {m: [c for c in ra['comparisons'] if c['metric'] == m] for m in ('A_early', 'A_late')}
    he = [c['hl'] for c in rc['A_early']]; ov = ra['overall']
    L.append(f"Running anchor & Room~A & {len(he)} & ${ov['A_early']['hl_median']:+.2f}$ & $[{min(he):+.2f},\\,{max(he):+.2f}]$ & "
             f"{ov['A_early']['ci_below_zero']} / {ov['A_early']['ci_above_zero']} & ${ov['A_late']['hl_median']:+.2f}$\\\\")
    L.append('\\hline')
    L.append('\\end{tabular}')
    (OUT / 'tab_ablation.tex').write_text('\n'.join(L) + '\n')
    VALUES['ablation'] = vals
    VALUES['ablation_cells'] = [dict({k: x[k] for k in ('set', 'cell', 'method', 'scope', 'metric', 'n', 'median', 'hl', 'ci95')},
                                     att_median=neg(x['median']), att_hl=neg(x['hl']), att_ci95=att_ci(x['ci95'])) for x in comp]


def table_cost():
    cs = {(x['room'], x['method']): x for x in S['costs']}
    # Ablations run only in E-A, E-SW, E-B, E-C. Their ratios use the proposed method on the same hops
    # (results/r17/costs_ablation_sets.json, computed from the shard records).
    ca = {(x['room'], x['method']): x for x in json.loads((ROOT / 'results/r17/costs_ablation_sets.json').read_text())['costs']}
    groups = [('Proposed', ['proposed']), ('Frequency domain', FD), ('RLS', RLS), ('Restart baseline', L2), ('Ablation', ABL)]
    L = ['\\begin{tabular}{llcccccccc}', '\\hline',
         ' & & \\multicolumn{4}{c}{Operations per frame [millions]} & \\multicolumn{4}{c}{Ratio to the proposed method}\\\\',
         ' & & \\multicolumn{2}{c}{adaptation} & \\multicolumn{2}{c}{total} & \\multicolumn{2}{c}{adaptation} & \\multicolumn{2}{c}{total}\\\\',
         'Group & Method & mean & max & mean & max & mean & max & mean & max\\\\', '\\hline']
    for g, ms in groups:
        for i, m in enumerate(ms):
            x = ca[('A', m)] if g == 'Ablation' else cs[('A', m)]
            L.append(f"{g if i == 0 else ''} & {nm(m)} & {mops(x['adaptation_mean'])} & {mops(x['adaptation_max'])} & {mops(x['total_mean'])} & "
                     f"{mops(x['total_max'])} & {rat(x['adaptation_mean_ratio'])} & {rat(x['adaptation_max_ratio'])} & "
                     f"{rat(x['total_mean_ratio'])} & {rat(x['total_max_ratio'])}\\\\")
        L.append('\\hline')
    L.append('\\end{tabular}')
    (OUT / 'tab_cost.tex').write_text('\n'.join(L) + '\n')
    # Main text: total operations (mean and maximum) of the proposed method and of the compared methods without
    # detection, and the two restart baselines; tab_cost.tex (Supplement) has all rows and the adaptation part.
    main_groups = [['proposed'], FD[:4], FD[4:6], RLS, L2]
    L = ['\\begin{tabular}{lcccc}', '\\hline',
         ' & \\multicolumn{2}{c}{Operations [millions]} & \\multicolumn{2}{c}{Ratio}\\\\',
         'Method & mean & max & mean & max\\\\', '\\hline']
    for ms in main_groups:
        for m in ms:
            x = cs[('A', m)]
            L.append(f"{nm(m)} & {mops(x['total_mean'])} & {mops(x['total_max'])} & {rat(x['total_mean_ratio'])} & {rat(x['total_max_ratio'])}\\\\")
        L.append('\\hline')
    L.append('\\end{tabular}')
    (OUT / 'tab_cost_main.tex').write_text('\n'.join(L) + '\n')
    L = ['\\begin{tabular}{l' + 'c' * len(ROOMS) + '}', '\\hline', ' & ' + ' & '.join(rl for _, rl in ROOMS) + '\\\\', '\\hline']
    for key, lab in (('total_mean', 'Proposed, total, mean'), ('total_max', 'Proposed, total, max')):
        L.append(lab + ' & ' + ' & '.join(sci(cs[(r, 'proposed')][key]) for r, _ in ROOMS) + '\\\\')
    L.append('\\hline')
    for g, ms in groups[1:4]:
        for m in ms:
            L.append(nm(m) + ' & ' + ' & '.join(
                (f"{cs[(r, m)]['total_mean_ratio']:.2f} / {cs[(r, m)]['total_max_ratio']:.2f}" if (r, m) in cs else '--') for r, _ in ROOMS) + '\\\\')
        L.append('\\hline')
    L.append('\\end{tabular}')
    (OUT / 'tab_cost_rooms.tex').write_text('\n'.join(L) + '\n')
    VALUES['costs'] = {f"{x['room']}|{x['method']}": {k: v for k, v in x.items() if k not in ('room', 'method')} for x in S['costs']}


def table_a2_continuous():
    mm = {(x['set'], ck(x['cell']), x['method']): x for x in S['method_metrics']}
    methods = ['proposed', 'FD-FxNLMS', 'FDKF', 'RLS', 'RLS + det', 'abl_old_apcg']
    cells = sorted({(s, c) for (s, c, m) in mm if m == 'proposed' and mm[(s, c, m)]['A2_continuous'] and s in ('E-A', 'E-B', 'E-C')},
                   key=lambda k: (k[1][0], SCEN_ORDER.index(k[1][2]), k[1][1]))
    L = ['\\begin{tabular}{llccccc}', '\\hline', 'Condition & Method & 25\\% & median & 75\\% & lowest & failed runs\\\\', '\\hline']
    vals = {}
    for s, c in cells:
        for i, m in enumerate(methods):
            x = mm.get((s, c, m))
            if x is None: continue
            # attenuation A2 = -NR2: the quartiles swap, the lowest attenuation is the negated highest NR2 of the runs
            q = x['quantiles']['A2']; seeds = x['A2_continuous']
            worst = max(z['A2'] for z in seeds); nf = sum(z['fail'] for z in seeds)
            att = {'q25': neg(q[2]), 'median': neg(q[1]), 'q75': neg(q[0]), 'lowest': neg(worst)}
            vals[f"{s}|{'/'.join(c)}|{m}"] = {'att_q25': att['q25'], 'att_median': att['median'], 'att_q75': att['q75'],
                                              'att_lowest': att['lowest'], 'failed': nf,
                                              'q25': q[0], 'median': q[1], 'q75': q[2], 'highest': worst}
            L.append(f"{cell_label(c) if i == 0 else ''} & {nm(m).replace('three-phase ', '')} & ${att['q25']:.1f}$ & ${att['median']:.1f}$ & "
                     f"${att['q75']:.1f}$ & ${att['lowest']:.1f}$ & {nf}\\\\")
        L.append('\\hline')
    L.append('\\end{tabular}')
    (OUT / 'tab_a2_cont.tex').write_text('\n'.join(L) + '\n')
    VALUES['a2_continuous'] = vals


def table_room_a():
    mm = {(x['set'], ck(x['cell']), x['method']): x for x in S['method_metrics']}
    methods = ['proposed'] + FD + RLS + L2
    short = {'proposed': 'Prop.', 'FD-FxNLMS': 'FD', 'MFBLMS': 'MFB', 'convex FD-FxNLMS': 'Cvx', 'FDKF': 'FDKF',
             'D1 FD-FxNLMS + det': 'FD+d', 'D2 switching FD-FxNLMS + det': 'SFD+d', 'D3 FDKF + det': 'KF+d', 'RLS': 'RLS',
             'VFF-RLS': 'VFF', 'RLS + CUSUM': 'CUS', 'RLS + det': 'R+d', 'SFTF-H + det': 'FTF+d'}
    cells = sorted({c for (s, c, m) in mm if s == 'E-A' and m == 'proposed'}, key=lambda c: (SCEN_ORDER.index(c[2]), c[1]))
    VALUES['roomA'] = {}
    VALUES['roomA_att'] = {}
    main5 = ['proposed', 'FD-FxNLMS', 'RLS', 'RLS + CUSUM', 'RLS + det']
    long5 = {'proposed': 'Proposed', 'FD-FxNLMS': 'FD-FxNLMS', 'RLS': 'RLS', 'RLS + CUSUM': 'RLS+CUSUM', 'RLS + det': 'RLS+det'}
    for metric in ('A1', 'A2'):
        for suffix, ms, head in (('_full', methods, short), ('', main5, long5)):
            if metric == 'A2' and suffix == '':
                continue
            L = ['\\begin{tabular}{l' + 'r' * len(ms) + '}', '\\hline', 'Condition & ' + ' & '.join(head[m] for m in ms) + '\\\\', '\\hline']
            for c in cells:
                med = [mm[('E-A', c, m)]['quantiles'][metric][1] for m in ms]   # NR levels (median over the runs)
                att = [neg(v) for v in med]                                     # printed as attenuation
                if suffix == '_full':
                    VALUES['roomA'][f"{metric}|{'/'.join(c)}"] = dict(zip(ms, med))
                    VALUES['roomA_att'][f"{metric}|{'/'.join(c)}"] = dict(zip(ms, att))
                L.append(f"{SCEN_SHORT[c[2]].capitalize()}, {'AR(1)' if c[1] == 'ar1' else 'harm.'} & " + ' & '.join(f'${v:.1f}$' for v in att) + '\\\\')
            L += ['\\hline', '\\end{tabular}']
            name = f'tab_roomA_{metric}{suffix}' if metric == 'A1' else f'tab_roomA_{metric}'
            (OUT / f'{name}.tex').write_text('\n'.join(L) + '\n')


def extra_values():
    """Numbers quoted in the text that are not in a table."""
    # label counts per row over all sets (family A1+A2): better / worse / mixed / no decision per cell
    lab = {}
    for x in S['tests']:
        if x['family'][2] == 'A1+A2':
            lab.setdefault((x['set'], ck(x['cell']), x['method']), {})[x['metric']] = x['label']
    per = {}
    for (s, c, m), v in lab.items():
        b, w = 'better' in v.values(), 'worse' in v.values()
        L = 'mixed' if b and w else 'better' if b else 'worse' if w else 'no decision'
        per.setdefault(m, {'better': 0, 'worse': 0, 'mixed': 0, 'no decision': 0})[L] += 1
    VALUES['labels_per_row'] = per
    # E-SE minus E-A: difference of the cell medians of the proposed method (not paired)
    mm = {(x['set'], ck(x['cell']), x['method']): x for x in S['method_metrics']}
    VALUES['se_minus_ea_median'] = {
        '/'.join(map(str, c)): {mt: mm[(s, c, m)]['quantiles'][mt][1] - mm[('E-A', c[:3], m)]['quantiles'][mt][1] for mt in ('A1', 'A2')}
        for (s, c, m) in mm if s == 'E-SE' and m == 'proposed'}
    # attenuation: the difference of the medians of the attenuation (E-SE minus E-A), i.e. the negated NR difference
    VALUES['se_minus_ea_median_att'] = {k: {mt: neg(v) for mt, v in d.items()} for k, d in VALUES['se_minus_ea_median'].items()}


def table_settings():
    """Settings of the comparison methods as recorded with every run (field "prm" of the shard records)."""
    seen = {}
    files = sorted(glob.glob(str(ROOT / 'results/r17/shards/*/part-*.jsonl')))
    if RESULTS == 'r17d':   # the retuned methods are taken from the Rule 17d records (skipped in the r17 shards above)
        files += sorted(glob.glob(str(ROOT / 'results/r17d/eval/E-*/part*.jsonl')))
    for f in files:
        with open(f) as h:
            for line in h:
                for rec in json.loads(line)['records']:
                    if '/results/r17/shards/' in f and rec['method'] in RETUNED: continue
                    seen.setdefault(rec['method'], set()).add(json.dumps(rec['prm'], sort_keys=True))
    for m, v in seen.items(): assert len(v) == 1, f'{m}: settings differ between runs'
    P = {m: json.loads(next(iter(v))) for m, v in seen.items()}
    g = lambda x: f'{x:g}'
    d1, d2, d3 = (P[m] for m in FD[4:])
    assert d1['mu'] == d2['mu'] == P['FD-FxNLMS']['mu'] and {k: d3[k] for k in ('A', 'P0', 'gain_scale')} == P['FDKF']
    assert all(P[m]['det_reset_w'] is False for m in L2) and P['MFBLMS']['mod'] is True
    k = P['FDKF']; v = P['VFF-RLS']; c = P['RLS + CUSUM']
    rows = [('FD-FxNLMS', f"$\\mu={g(P['FD-FxNLMS']['mu'])}$"),
            ('MFBLMS$^{\\rm a}$', f"$\\mu={g(P['MFBLMS']['mu'])}$"),
            ('Convex FD-FxNLMS', f"$\\mu={g(P['convex FD-FxNLMS']['mu_fast'])}$ and ${g(P['convex FD-FxNLMS']['mu_slow'])}$, "
                                 f"step size of the mixing parameter ${g(P['convex FD-FxNLMS']['mu_a'])}$"),
            ('FDKF', f"$A={g(k['A'])}$, $P_0={g(k['P0'])}$, gain factor ${g(k['gain_scale'])}$"),
            (nm(FD[4]), f"$\\mu={g(d1['mu'])}$, $\\mu_{{\\rm hi}}={g(d1['mu_hi'])}$ for $K={d1['K']}$ frames after a detection"),
            (nm(FD[5]), f"two filters with $\\mu={g(d2['mu'])}$ and $\\mu_{{\\rm hi}}={g(d2['mu_hi'])}$, output of the second for $K={d2['K']}$ frames after a detection"),
            (nm(FD[6]), "as FDKF, error covariance reset to $P_0$ at a detection"),
            ('RLS', f"$\\lambda={g(P['RLS']['lam'])}$, $\\delta={g(P['RLS']['delta'])}$"),
            ('VFF-RLS', f"$\\lambda_{{\\min}}={g(v['lam_min'])}$, $N_0={g(v['N0'])}$, $\\delta={g(v['delta'])}$"),
            ('RLS+CUSUM', f"$\\lambda={g(c['lam'])}$, $\\delta={g(c['delta'])}$, CUSUM threshold ${g(c['cusum_h'])}$, reference of {c['cusum_k']} frames"),
            ('RLS+det', f"$\\lambda={g(P['RLS + det']['lam'])}$, $\\delta={g(P['RLS + det']['delta'])}$, coefficients kept at a restart"),
            ('SFTF-H+det', f"$\\lambda={g(P['SFTF-H + det']['lam'])}$, $\\delta={g(P['SFTF-H + det']['delta'])}$, "
                           f"$T_{{\\rm h}}={P['SFTF-H + det']['hybrid']}$ samples, coefficients kept at a restart")]
    L = ['\\begin{tabular}{ll}', '\\hline', 'Method & Settings\\\\', '\\hline']
    for i, (a, b) in enumerate(rows):
        L.append(f'{a} & {b}\\\\')
        if i in (6, 9): L.append('\\hline')
    L += ['\\hline', '\\end{tabular}']
    (OUT / 'tab_settings.tex').write_text('\n'.join(L) + '\n')
    VALUES['settings'] = {m: P[m] for m in FD + RLS + L2}
    VALUES['settings_proposed'] = P['proposed']


def theory_values():
    """V1/V2 (Rule 17 section 5)."""
    show = lambda name: (ROOT / 'results/r17/theory' / name).read_text()
    T = json.loads(show('summary.json'))
    runs = [json.loads(l) for f in ('v12_a.jsonl', 'v12_b.jsonl') for l in show(f).splitlines() if l.strip()]
    dev = sorted(r['trace_max_abs_db_vs_main'] for r in runs)
    assert len(runs) == T['runs'] and abs(dev[-1] - T['trace_max_abs_db_vs_main']) < 1e-12
    pct = lambda q: (lambda h: dev[int(h)] + (h - int(h)) * (dev[min(int(h) + 1, len(dev) - 1)] - dev[int(h)]))(q * (len(dev) - 1))
    tb = T['table']
    v2 = {nz: [min(t['v2_median_db'] for t in tb if t['cell'][1] == nz), max(t['v2_median_db'] for t in tb if t['cell'][1] == nz)]
          for nz in ('ar1', 'harmonic')}
    below = [t for t in tb if t['mean_L'] < t['mean_R_star']]
    # per-combination table of V1 and V2 for the Supplement
    lab = lambda c: ('AR(1)' if c[1] == 'ar1' else 'harm.') + ', ' + {'S1 src 10cm': '10', 'S2 src 30cm': '30'}.get(c[2], c[2].replace('E-SW ', '').replace('cm', '').lstrip('0')) + '~cm'
    cm = lambda c: int({'S1 src 10cm': '10', 'S2 src 30cm': '30'}.get(c[2], c[2].replace('E-SW ', '').replace('cm', '')))
    L = ['\\begin{tabular}{lrrrrrrr}', '\\hline',
         'Condition & $n$ & runs & mean $\\mathcal L$ & mean $R^\\star$ & mean bound & excess [SE] & loss ratio [dB]\\\\', '\\hline']
    prev = None
    for t in sorted(tb, key=lambda t: (t['cell'][1], cm(t['cell']), t['k'])):
        key = (t['cell'][1], cm(t['cell']))
        if prev is not None and key != prev and key[0] != prev[0]: L.append('\\hline')
        L.append(f"{lab(t['cell']) if key != prev else ''} & {1024 * (t['k'] + 1)} & {t['n_runs']} & ${t['mean_L']:.3g}$ & ${t['mean_R_star']:.3g}$ & "
                 f"${t['mean_U']:.3g}$ & ${t['mean_L_minus_U'] / t['se_L_minus_U']:+.1f}$ & ${t['v2_median_db']:.2f}$\\\\")
        prev = key
    L += ['\\hline', '\\end{tabular}']
    (OUT / 'tab_theory.tex').write_text('\n'.join(L) + '\n')
    VALUES['theory'] = {
        'source': f'{THEORY_COMMIT}:results/r17/theory/', 'runs': T['runs'], 'detected': T['detected'],
        'first_detection_same_as_main': T['first_detection_same_as_main'], 'main_detected': T['main_detected'],
        'counts': T['counts'], 'v2_median_db_range': v2,
        'max_excess_in_se': max(t['mean_L_minus_U'] / t['se_L_minus_U'] for t in tb if t['mean_positive']),
        'mean_positive_noises': sorted({t['cell'][1] for t in tb if t['mean_positive']}),
        'mean_L_below_mean_R_star': {'combinations': len(below), 'harmonic': sum(t['cell'][1] == 'harmonic' for t in below),
                                     'ar1': sum(t['cell'][1] == 'ar1' for t in below)},
        'combinations_per_noise': {nz: sum(t['cell'][1] == nz for t in tb) for nz in ('ar1', 'harmonic')},
        'runs_per_combination': [min(t['n_runs'] for t in tb), max(t['n_runs'] for t in tb)],
        'trace_dev_db_per_run_max': {'median': pct(.5), 'p99': pct(.99), 'max': dev[-1], 'runs_above_1dB': sum(d > 1 for d in dev)}}


def review_values():
    """Numbers added in the revision of 2026-11-26 (all from summary.json)."""
    margin = {'A1': 1.0, 'A2': 0.5}
    # non-inferiority to the reference methods by detection scope of the condition (upper CI limit below the margin)
    ni = {}
    for x in S['comparisons']:
        if x['method'] in L2 and x['metric'] in margin:
            t = ni.setdefault(x['scope'], {}).setdefault(x['metric'], {'within_margin': 0, 'n': 0})
            t['within_margin'] += x['ci95'][1] < margin[x['metric']]; t['n'] += 1
    for s in ni.values(): s['A1+A2'] = {k: s['A1'][k] + s['A2'][k] for k in ('within_margin', 'n')}
    tot = VALUES['noninf_totals']
    assert sum(s['A1+A2']['within_margin'] for s in ni.values()) == tot['L2|all|A1|within_margin'] + tot['L2|all|A2|within_margin']
    VALUES['noninf_by_scope'] = ni
    # (revision 2026-11-30) non-inferiority to the restart baselines by kind of condition, and restricted to the seeds in
    # which neither method failed (successful pairs; selected by outcome, descriptive only)
    kind = lambda c: 'stationary' if c[2].startswith('S8') else ('unit' if is_unit(c) else 'primary_only')
    nk = {}
    for x in S['comparisons']:
        if x['method'] in L2 and x['metric'] in margin:
            t = nk.setdefault(kind(x['cell']), {'within_margin': 0, 'n': 0, 'bonferroni_within_margin': 0, 'conditions': set()})
            t['within_margin'] += x['ci95'][1] < margin[x['metric']]; t['n'] += 1
            t['bonferroni_within_margin'] += x['bonferroni_ci'][1] < margin[x['metric']]
            t['conditions'].add((x['set'], ck(x['cell'])))
    for t in nk.values(): t['conditions'] = len(t['conditions'])
    VALUES['noninf_by_kind'] = nk
    sp = [x for x in S['comparisons'] if x['method'] in L2 and x['metric'] in margin]
    with_pairs = [x for x in sp if x['successful_pairs']['ci95'] is not None]
    VALUES['noninf_successful_pairs'] = {
        'comparisons': len(sp), 'with_successful_pairs': len(with_pairs),
        'within_margin': sum(x['successful_pairs']['ci95'][1] < margin[x['metric']] for x in with_pairs),
        'without_successful_pairs': sorted({'/'.join(map(str, x['cell'])) for x in sp if x['successful_pairs']['ci95'] is None})}
    fl = {}
    for x in S['failures']:
        for m in ('proposed', *L2):
            if x['counts'].get(m, 0):
                fl.setdefault(m, {})['/'.join(map(str, x['cell']))] = x['counts'][m]
    VALUES['failed_runs_proposed_and_restart_baselines'] = {m: {'total': sum(v.values()), 'conditions': v} for m, v in fl.items()}
    # cost ratios quoted in the abstract (Room A, total operations per hop)
    cs = {(x['room'], x['method']): x for x in S['costs']}
    rng = lambda ms, key, inv=False: (lambda v: [min(v), max(v)])([(1 / cs[('A', m)][key] if inv else cs[('A', m)][key]) for m in ms])
    VALUES['cost_text_roomA'] = {
        'mean_ratio_RLS_VFF_CUSUM_RLSdet': rng(RLS + L2[:1], 'total_mean_ratio'),
        'mean_ratio_SFTF-H+det': cs[('A', L2[1])]['total_mean_ratio'], 'max_ratio_SFTF-H+det': cs[('A', L2[1])]['total_max_ratio'],
        'max_ratio_RLS_VFF_RLSdet': rng(['RLS', 'VFF-RLS', 'RLS + det'], 'total_max_ratio'),
        'max_ratio_RLS+CUSUM': cs[('A', 'RLS + CUSUM')]['total_max_ratio'],
        'proposed_over_FD_without_detection_mean': rng(FD[:4], 'total_mean_ratio', True),
        'proposed_over_FD_without_detection_max': rng(FD[:4], 'total_max_ratio', True),
        'proposed_max_over_mean_by_room': {r: cs[(r, 'proposed')]['total_max'] / cs[(r, 'proposed')]['total_mean'] for r, _ in ROOMS}}
    # methods with a lower median A1 than the proposed method at 0.125 m/s
    mm = {(x['set'], ck(x['cell']), x['method']): x for x in S['method_metrics']}
    low = {}
    for (s, c, m), x in mm.items():
        if c[2] == 'E-SP 0.125mps' and m in FD + RLS + L2:
            p = mm[(s, c, 'proposed')]['quantiles']['A1'][1]
            if x['quantiles']['A1'][1] < p: low.setdefault(c[1], {'proposed': p})[m] = x['quantiles']['A1'][1]
    VALUES['speed_0125_lower_median_A1'] = low
    # the same methods in attenuation: the methods with a higher median A1 (= lower NR) than the proposed method
    VALUES['speed_0125_higher_median_att_A1'] = {c: {m: neg(v) for m, v in d.items()} for c, d in low.items()}
    # continuous moves in Room A: difference of the median A2 (proposed minus method)
    VALUES['continuous_A2_median_diff_roomA'] = {
        '/'.join(c): {m: mm[(s, c, 'proposed')]['quantiles']['A2'][1] - mm[(s, c, m)]['quantiles']['A2'][1]
                      for m in ('RLS + det', 'SFTF-H + det', 'abl_old_apcg')}
        for (s, c, m0) in mm if s == 'E-A' and m0 == 'proposed' and mm[(s, c, m0)]['A2_continuous']}
    # attenuation difference (proposed minus method) = negated NR difference
    VALUES['continuous_A2_median_diff_roomA_att'] = {k: {m: neg(v) for m, v in d.items()}
                                                     for k, d in VALUES['continuous_A2_median_diff_roomA'].items()}
    # breakdown of the comparisons with the label worse
    by = {}
    for x in S['worse']: by.setdefault((x['set'], ck(x['cell']), x['method']), set()).add(x['metric'])
    own_only = [k for k, v in by.items() if v == {'Tr_own'}]
    VALUES['worse_breakdown'] = {
        'entries': len(S['worse']), 'entries_per_metric': {mt: sum(x['metric'] == mt for x in S['worse']) for mt in sorted({x['metric'] for x in S['worse']})},
        'Tr_own_and_Tr_common': sorted(f'{k[1][0]}/{k[1][1]}/{k[1][2]}|{k[2]}' for k, v in by.items() if {'Tr_own', 'Tr_common'} <= v),
        'Tr_own_only': len(own_only),
        'Tr_own_only_R2_rooms_BC': sum(k[1][2].startswith('R2') and k[1][0] in 'BC' for k in own_only),
        'Tr_own_only_measured': sum(k[0] == 'E-MM' for k in own_only),
        'Tr_own_only_MM-stair': sum(k[1][2] == 'MM-stair' for k in own_only),
        'Tr_own_only_other': sorted(f'{k[1][0]}/{k[1][1]}/{k[1][2]}|{k[2]}' for k in own_only
                                    if k[0] != 'E-MM' and not (k[1][2].startswith('R2') and k[1][0] in 'BC'))}
    # Room A, frequency-domain group without FDKF+det (six methods): counts of the labels per detection scope
    lab = {}
    for x in S['tests']:
        if SET_ROOM[x['set']] == 'A' and x['method'] in FD[:6] and x['family'][2] == 'A1+A2':
            lab.setdefault((x['scope'], x['set'], ck(x['cell']), x['method']), {})[x['metric']] = x['label']
    w3 = {}
    for (scope, s_, c, m), v in lab.items():
        b, w = 'better' in v.values(), 'worse' in v.values()
        both = 'mixed' if b and w else 'better' if b else 'worse' if w else 'no decision'
        for key, L_ in (('A1+A2', both), ('A1', v['A1']), ('A2', v['A2'])):
            if key == 'A1' and scope == 'stationary': continue
            t = w3.setdefault(f'{scope}|{key}', {'better': 0, 'worse': 0, 'mixed': 0, 'no decision': 0}); t[L_] += 1
    ci = counts_index('counts'); d3 = {}
    # consistency: the six methods plus FDKF+det give the counts of summary.json
    for x in S['tests']:
        if SET_ROOM[x['set']] == 'A' and x['method'] == FD[6] and x['family'][2] == 'A1+A2' and x['metric'] == 'A1' and x['scope'] != 'stationary':
            d3[x['scope']] = d3.get(x['scope'], {}); d3[x['scope']][x['label']] = d3[x['scope']].get(x['label'], 0) + 1
    for scope in ('at_least_20', 'under_20'):
        for L_ in ('better', 'worse', 'no decision'):
            assert w3[f'{scope}|A1'][L_] + d3[scope].get(L_, 0) == ci[('A', 'FD', scope, 'A1')][L_]
    VALUES['roomA_FD_six_methods_without_FDKF+det'] = w3
    # numerical difference between two threads and one thread of the room simulator (development seed 620)
    pra = json.loads((ROOT / 'results/r17/regression_pra2.json').read_text())['seed620']
    VALUES['pra_threads_seed620'] = {'conditions': len(pra), 'max_abs_dA1_dB': max(abs(x['actual']['A1'] - x['expected']['A1']) for x in pra),
                                     'max_abs_dA2_dB': max(abs(x['actual']['A2'] - x['expected']['A2']) for x in pra)}
    # drop of the median attenuation curve of the timeline figure after the move (computed by figs/make_fig_r17.py from the shard records)
    lv = json.loads((HERE / 'figs' / 'fig_r17_values.json').read_text())['fig5']['median_curve_levels']
    VALUES['timeline_drop_dB_proposed'] = {k.rsplit('|', 1)[0]: v['drop_dB'] for k, v in lv.items() if k.endswith('|proposed')}
    # Room A (E-A): margin of the median A1 of the proposed method to the lowest median A1 of the twelve other methods
    lead = [min(val for m, val in x.items() if m != 'proposed') - x['proposed'] for k, x in VALUES['roomA'].items() if k.startswith('A1|')]
    VALUES['roomA_A1_lead_dB'] = {'conditions': len(lead), 'proposed_lowest_in': sum(l > 0 for l in lead), 'min': min(lead), 'max': max(lead)}
    # the same margin in attenuation: proposed minus the highest attenuation of the twelve other methods (identical numbers)
    lead_att = [VALUES['roomA_att'][k]['proposed'] - max(val for m, val in VALUES['roomA_att'][k].items() if m != 'proposed')
                for k in VALUES['roomA_att'] if k.startswith('A1|')]
    assert all(abs(a - b) < 1e-12 for a, b in zip(lead_att, lead))
    VALUES['roomA_A1_lead_dB'].update({'att_proposed_highest_in': sum(l > 0 for l in lead_att), 'att_min': min(lead_att), 'att_max': max(lead_att)})
    # T_r (common level): condition-wise median of the paired difference to the two reference methods
    tr = sorted((x['median'], f"{x['set']}/{'/'.join(map(str, x['cell']))}|{x['method']}") for x in S['comparisons']
                if x['method'] in L2 and x['metric'] == 'Tr_common')
    c_r2 = [t for t in tr if t[1].startswith('E-C/') and 'R2' in t[1]]; rest = [t for t in tr if t not in c_r2]
    VALUES['Tr_common_median_diff_to_reference'] = {
        'conditions': len({t[1].split('|')[0] for t in tr}), 'min': tr[0][0], 'max': tr[-1][0],
        'roomC_R2': sorted({round(t[0], 6) for t in c_r2}), 'max_without_roomC_R2': rest[-1][0], 'argmax_without_roomC_R2': rest[-1][1]}
    # ablation in S7 (Room A, AR(1) noise)
    VALUES['ablation_S7_A1_hl'] = {x['method']: {'hl': x['hl'], 'ci95': x['ci95'], 'att_hl': neg(x['hl']), 'att_ci95': att_ci(x['ci95'])}
                                   for x in S['comparisons'] if x['method'] in ABL and x['cell'][2].startswith('S7') and x['metric'] == 'A1'}
    st = [x for x in S['detections'] if x['scope'] == 'stationary']
    VALUES['stationary_alarms'] = {'conditions': len(st), 'runs': sum(x['runs'] for x in st), 'alarms': sum(x['alarms'] for x in st)}
    # runs and failed runs of the proposed method
    VALUES['proposed_runs'] = {'runs': sum(x['runs'] for x in S['method_metrics'] if x['method'] == 'proposed'),
                               'failed': sum(x['counts'].get('proposed', 0) for x in S['failures'])}


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    for f in OUT.glob('*'): f.unlink()   # the v3 tables are not used in v4
    table_counts(); table_counts_sensitivity(); table_detections(); table_recovery(); table_noninf(); table_worse()
    table_ablation(); table_cost(); table_a2_continuous(); table_room_a(); extra_values()
    table_settings(); theory_values(); review_values()
    VALUES['sweeps'] = [{'set': x['set'], 'noise': x['noise'], 'x': x['x'], 'method': x['method'], 'A1': x['A1'],
                         'att_A1': [neg(x['A1'][2]), neg(x['A1'][1]), neg(x['A1'][0])]} for x in S['sweeps']]   # [q1, median, q3] of A1 (NR)
    VALUES['failures'] = {f"{x['set']}|{'/'.join(map(str, x['cell']))}": {k: v for k, v in x['counts'].items() if v} for x in S['failures']}
    VALUES['all_failed'] = S['all_failed']
    (OUT / 'values.json').write_text(json.dumps(VALUES, indent=1, ensure_ascii=False))
    print('written:', sorted(p.name for p in OUT.glob('*')))
