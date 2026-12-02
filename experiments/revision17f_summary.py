"""Validate the complete E-LAB evaluation and reuse the fixed Rule 17 analysis."""
from collections import Counter
import json

from revision17d_eval import SETTINGS, settings
from revision17f_lab import CALIBRATION, METHODS, OUT, PARTS, conditions, seals
import revision17_pipeline as r17
from revision17_summary import summarize


def intake():
    hashes = seals()
    fixed, _ = settings(SETTINGS)
    cal = json.loads(CALIBRATION.read_text())
    r17.committed(CALIBRATION)
    parts = {OUT/'shards'/f'part{part:02}.jsonl' for part in range(PARTS)}
    actual_parts = set((OUT/'shards').glob('*.jsonl'))
    if actual_parts != parts:
        raise ValueError(f'missing or unexpected shards: {sorted(parts^actual_parts)}')
    rows = []
    for part,path in enumerate(sorted(parts)):
        expected = {(tuple(cell),seed):(group,start,end) for cell,group,start,end in conditions()
                    for seed in r17.SEEDS if (seed-1000)%PARTS == part}
        for row in r17.read_jsonl(path):
            cell = tuple(row['cell'])
            key = cell, row['seed']
            meta = row['provenance']
            if (key not in expected or row['set'] != 'E-LAB'
                    or (row['group'],*row['paths']) != expected[key]
                    or meta['rule17f_sha256'] != hashes
                    or meta['settings_sha256'] != r17.sha(SETTINGS.read_bytes())
                    or meta['calibration_sha256'] != r17.sha(CALIBRATION.read_bytes())
                    or tuple(r['method'] for r in row['records']) != METHODS):
                raise ValueError(f'invalid or duplicate row: {path} {key}')
            cal_key = cal['mapping'][f'{cell[1]}:{cell[2]}']
            for rec in row['records']:
                method = rec['method']
                if rec['prm'] != fixed[method][1] or (rec['room'],rec['noise'],rec['scen'],rec['seed']) != (*cell,key[1]):
                    raise ValueError(f'parameters or run key differ: {path} {key} {method}')
                if method in r17.CAL_ROWS:
                    values = {k:v for k,v in cal['cells'][cal_key]['mean'].items()
                              if method == 'VFF-RLS' or k != 'noise_variance'}
                    if rec['calibration'] != values:
                        raise ValueError(f'calibration differs: {path} {key} {method}')
            del expected[key]
            rows.append(row)
        if expected:
            raise ValueError(f'missing rows in {path}: {sorted(expected)}')
    if len(rows)*len(METHODS) != 9360:
        raise ValueError(f'expected 9360 runs, got {len(rows)*len(METHODS)}')
    return rows


def presentation(data):
    group = {cell:g for cell,g,_,_ in conditions()}
    tests = {(tuple(row['cell']),row['method'],row['metric']):row for row in data['tests']}
    recovery = {(tuple(row['cell']),row['method']):row for row in data['recovery']
                if row['metric'] == 'Tr_common'}
    medians = []
    for row in data['method_metrics']:
        key = tuple(row['cell']),row['method']
        t = recovery.get(key)
        medians.append(dict(cell=key[0],group=group[key[0]],method=key[1],
                            A_early=-row['quantiles']['A1'][1],A_late=-row['quantiles']['A2'][1],
                            T_r=t['quantiles'][1] if t and t['quantiles'] else None,
                            T_r_n=t['n'] if t else None, unrecovered=t['unrecovered'] if t else None))
    comparisons = []
    for row in data['comparisons']:
        metric = row['metric']
        if metric not in ('A1','A2','Tr_common'):
            continue
        key = tuple(row['cell']),row['method'],metric
        test = tests.get(key)
        values = {k:row[k] for k in ('n','hl','median','ci95')}
        if metric in ('A1','A2'):
            values.update(hl=-row['hl'],median=-row['median'],ci95=[-x for x in reversed(row['ci95'])])
        comparisons.append(dict(cell=key[0],group=group[key[0]],method=key[1],
                                metric={'A1':'A_early','A2':'A_late','Tr_common':'T_r'}[metric],
                                **values,label=test['label'] if test else None,
                                holm_p=test['holm_p'] if test else None,
                                noninferior=row.get('within_margin'),
                                bonferroni_noninferior=row.get('bonferroni_within_margin')))
    counts = {}
    scopes = {'f':{'f'}, 't':{'t'}, 'main_changes':{'f','t'},
              'main_all':{'f','t','steady'}, 'supplement':{'supplement'}}
    for scope,groups in scopes.items():
        selected = [r for r in comparisons if r['group'] in groups]
        count = Counter((r['method'],r['metric'],r['label']) for r in selected if r['label'] is not None)
        l2 = [r for r in selected if r['method'] in r17.L2 and r['metric'] in ('A_early','A_late')]
        counts[scope] = dict(comparisons=len(l2),noninferior=sum(r['noninferior'] for r in l2),
                             bonferroni_noninferior=sum(r['bonferroni_noninferior'] for r in l2),
                             labels=[dict(method=m,metric=k,label=l,n=n) for (m,k,l),n in sorted(count.items())])
    if counts['main_changes']['comparisons'] != 48:
        raise ValueError('expected 48 main change noninferiority comparisons')
    return dict(medians=medians,comparisons=comparisons,counts=counts)


def fmt(x):
    return '—' if x is None else f'{x:.5f}'


def report(data):
    lines = ['# Rule 17f E-LAB', '', '18 条件 × 40 シード × 13 手法。減衰量は正方向で表示。',
             '対差は提案法 − 比較法。L2 は記述と非劣性。Holm と Bonferroni は E-LAB セット単位。', '',
             '| 集計 | L2 の非劣性 | Bonferroni | 比較数 |','|---|---:|---:|---:|']
    for k,row in data['counts'].items():
        lines.append(f"| {k} | {row['noninferior']} | {row['bonferroni_noninferior']} | {row['comparisons']} |")
    for title, include in [('主条件',lambda r:r['group']!='supplement'),
                           ('補足条件',lambda r:r['group']=='supplement')]:
        lines.extend(['',f'## {title}', '',
                      '| 条件 | 雑音 | 手法 | A_early [dB] | A_late [dB] | T_r [s] | 未再収束 |',
                      '|---|---|---|---:|---:|---:|---:|'])
        for r in filter(include,data['medians']):
            _,noise,cell = r['cell']
            n = f"{r['unrecovered']}/{r['T_r_n']}" if r['T_r_n'] is not None else '—'
            lines.append(f"| {cell} | {noise} | {r['method']} | {fmt(r['A_early'])} | {fmt(r['A_late'])} | {fmt(r['T_r'])} | {n} |")
        lines.extend(['','| 条件 | 雑音 | 比較法 | 指標 | HL | 95% CI | 判定 | 非劣性 |',
                      '|---|---|---|---|---:|---|---|---|'])
        for r in filter(include,data['comparisons']):
            _,noise,cell = r['cell']
            ci = '['+', '.join(map(fmt,r['ci95']))+']' if r['ci95'] else '—'
            ni = {True:'成立',False:'未成立',None:'—'}[r['noninferior']]
            lines.append(f"| {cell} | {noise} | {r['method']} | {r['metric']} | {fmt(r['hl'])} | {ci} | {r['label'] or '—'} | {ni} |")
    (OUT/'summary.md').write_text('\n'.join(lines)+'\n')


def main():
    rows = intake()
    original = summarize(rows)
    data = presentation(original)
    data.update(runs=len(rows)*len(METHODS),rule_sha256=seals(),rule17=original,
                preflight=json.loads((OUT/'regression.json').read_text()))
    r17.write_json(OUT/'summary.json',data)
    report(data)


if __name__ == '__main__':
    main()
