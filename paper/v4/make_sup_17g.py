"""Supplement table of the post-hoc diagnosis (Rule 17g). Sources: checks/r17g_summary.json (r17g/diag a7cfa8da,
results/r17g/summary.json) and checks/lab_summary.json (Rule 17f, the proposed method)."""
import json
G = json.load(open('checks/r17g_summary.json'))
F = json.load(open('checks/lab_summary.json'))
cols = [('S8 stationary', 'ar1'), ('S8 stationary', 'harmonic'), ('LAB R20_f', 'ar1'), ('LAB R20_f', 'harmonic')]
names = {'V1': '16 iterations', 'V2': '64 iterations, tolerance 0.01',
         'V3': 'Window of 96 frames', 'V4': 'Window of 192 frames', 'V5': 'Ridge 0.0001',
         'V6': 'Source as reference$^{\\rm a}$'}
def cell(hl, lo):
    return f'${hl:+.2f}$ (${lo:+.2f}$)'
L = ['\\begin{tabular}{@{}lccccc@{}}', '\\hline',
     ' & \\multicolumn{2}{c}{No move} & \\multicolumn{2}{c}{20~cm toward the source} & Cost\\\\',
     'Variant & AR(1) & Harmonic & AR(1) & Harmonic & mean\\\\', '\\hline']
row = ['Proposed']
for c, n in cols:
    x = [y for y in F['comparisons'] if y['cell'] == ['LAB', n, c] and y['method'] == 'RLS + det' and y['metric'] == 'A_late'][0]
    row.append(cell(x['hl'], x['ci95'][0]))
L.append(' & '.join(row + ['1']) + '\\\\')
vals = {}
for v in ['V1', 'V2', 'V3', 'V4', 'V5', 'V6']:
    row = [names[v]]; rm = []; rx = []
    for c, n in cols:
        r = [y for y in G['results'] if y['cell'] == ['LAB', n, c] and y['variant'] == v][0]
        a = r['comparisons']['RLS + det']['A_late']
        row.append(cell(a['hl'], a['ci95'][0])); rm.append(r['adaptation_ratio']['mean']); rx.append(r['adaptation_ratio']['max'])
        vals[f'{v}|{c}|{n}'] = dict(hl=a['hl'], lo=a['ci95'][0], cost_mean=r['adaptation_ratio']['mean'])
    row += [f'{min(rm):.2f}--{max(rm):.2f}']
    L.append(' & '.join(row) + '\\\\')
L += ['\\hline', '\\end{tabular}']
open('tables/tab_lab_diag.tex', 'w').write('\n'.join(L) + '\n')
json.dump(vals, open('checks/r17g_values.json', 'w'), indent=1)
