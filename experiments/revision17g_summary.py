"""Validate and summarize all Rule 17g diagnostic records."""
import json

import numpy as np

from revision17d_eval import SETTINGS, settings
from revision17_summary import time_records
from revision17g_diag import OUT, PARTS, PROPOSED, VARIANTS, cases, r17, references, seals


def intake():
    fixed, _ = settings(SETTINGS)
    variants = OUT/'variants.json'
    calibration = OUT/'calibration.json'
    changes = json.loads(variants.read_text())
    cal = json.loads(calibration.read_text())['cells']
    meta = dict(rule_sha256=seals(),variants_sha256=r17.sha(variants.read_bytes()),
                calibration_sha256=r17.sha(calibration.read_bytes()),
                settings_sha256=r17.sha(SETTINGS.read_bytes()))
    paths = [OUT/'shards'/f'part{i:02}.jsonl' for i in range(PARTS)]
    missing = [str(p) for p in paths if not p.is_file()]
    if missing:
        raise ValueError(f'missing shards: {missing}')
    result = {}
    for part,path in enumerate(paths):
        expected = {(item[0],seed) for item in cases()
                    for seed in r17.SEEDS if (seed-1000)%PARTS==part}
        for row in r17.read_jsonl(path):
            key = tuple(row['cell']),row['seed']
            if key not in expected or any(row['provenance'][k]!=v for k,v in meta.items()):
                raise ValueError(f'invalid or duplicate row: {path}: {key}')
            records = row['records']
            if tuple(records)!=VARIANTS:
                raise ValueError(f'invalid variants: {path}: {key}')
            for name,group in records.items():
                methods = (PROPOSED,*r17.L2) if name=='V6' else (PROPOSED,)
                if tuple(rec['method'] for rec in group)!=methods:
                    raise ValueError(f'invalid diagnostic methods: {name}: {key}')
                for rec in group:
                    method = rec['method']
                    expected_params = fixed[method][1] | ({} if name=='V6' else changes[name])
                    if rec['prm']!=expected_params or (rec['room'],rec['noise'],rec['scen'],rec['seed'])!=(*key[0],key[1]):
                        raise ValueError(f'invalid run settings: {name}: {key}')
                    if method in r17.L2 and rec['calibration']!={'xf_power':cal[key[0][1]]['mean']['xf_power']}:
                        raise ValueError(f'invalid run calibration: {method}: {key}')
            result[key] = records
            expected.remove(key)
        if expected:
            raise ValueError(f'missing records: {path}: {sorted(expected)}')
    if sum(len(rows) for records in result.values() for rows in records.values())!=1280:
        raise ValueError('expected 1280 diagnostic runs')
    return result


def paired(a,b,metric):
    d = np.asarray([other[metric]-new[metric] for new,other in zip(a,b,strict=True)])
    i,j = np.triu_indices(len(d))
    return dict(hl=float(np.median((d[i]+d[j])/2)),ci95=r17.previous.bootstrap_ci(d),n=len(d))


def cost(rows):
    hops = [x for row in rows for x in row['adaptation_flops']]
    return dict(mean=float(np.mean(hops)),max=float(max(hops)))


def descript(cell, rows, targets, method):
    times = []
    for rec, pair in zip(rows, targets, strict=True):
        by_method = {r['method']:r for r in pair}
        by_method[method] = rec
        time = time_records(dict(set='E-LAB',cell=cell,records=list(by_method.values())))
        if time is not None and time[method]['Tr_common'] is not None:
            times.append(time[method]['Tr_common'])
    return dict(A_early=float(np.median([-r['A1'] for r in rows])),
                A_late=float(np.median([-r['A2'] for r in rows])),
                T_r=float(np.median([t['seconds'] for t in times])) if times else None,
                recovery_n=len(times),unrecovered=sum(t['unrecovered'] for t in times),
                failed=sum(x['fail'] for x in rows),adaptation=cost(rows))


def summarize(records):
    original = references(r17.SEEDS)
    summary = json.loads((r17.ROOT/'results/r17f/summary.json').read_text())
    gaps = {(tuple(row['cell']),row['method']) for row in summary['comparisons']
            if row['metric']=='A_late' and row['method'] in r17.L2 and not row['noninferior']}
    results, reading = [], []
    for cell,_,_,_ in cases():
        old = [{x['method']:x for x in original[cell,seed]['records']} for seed in r17.SEEDS]
        proposed = [x[PROPOSED] for x in old]
        cost_original = cost(proposed)
        for variant in VARIANTS:
            rows = [records[cell,seed][variant] for seed in r17.SEEDS]
            estimate = [r[0] for r in rows]
            if variant=='V6':
                alternatives = {m:[r[i] for r in rows] for i,m in enumerate(r17.L2,1)}
                targets = [r[1:] for r in rows]
            else:
                alternatives = {m:[r[m] for r in old] for m in (*r17.L2,PROPOSED)}
                targets = [[r[m] for m in r17.L2] for r in old]
            medians = {PROPOSED:descript(cell,estimate,targets,PROPOSED)}
            if variant=='V6':
                medians.update({m:descript(cell,other,targets,m) for m,other in alternatives.items()})
            comparisons = {}
            for m,other in alternatives.items():
                comparisons[m] = dict(A_early=paired(estimate,other,'A1'),A_late=paired(estimate,other,'A2'))
                if (cell,m) in gaps:
                    lower = comparisons[m]['A_late']['ci95'][0]
                    reading.append(dict(cell=cell,method=m,variant=variant,lower_db=lower,
                                        gap_closed=lower>-.5))
            ratio = {k:medians[PROPOSED]['adaptation'][k]/v for k,v in cost_original.items()}
            results.append(dict(cell=cell,variant=variant,medians=medians,comparisons=comparisons,
                                adaptation_ratio=ratio,reference_proposed_adaptation=cost_original))
    if len(reading)!=48:
        raise ValueError(f'expected 8 Rule 17f gaps across 6 variants, got {len(reading)}')
    return dict(runs=1280,rule_sha256=seals(),results=results,reading=reading)


def fmt(val):
    return '—' if val is None else f'{val:.4f}'


def report(data):
    lines = ['# Rule 17g 事後の診断','',
             '減衰量の対差は変種 − 比較相手。CI は対応差の bootstrap 10,000 回、seed 0。V6 の比較相手と共通目標は x = n。演算量比の分母は Rule 17f の提案法。',
             'V2 の停止許容は回復時の全次数問題にも作用し、V3・V4 は回復フェーズの長さも変える。','',
             '| 条件 | 雑音 | 変種 | 手法 | A_early [dB] | A_late [dB] | T_r [s] | T_r 対象 | 未再収束 | 適応演算 平均比 | 最大比 |',
             '|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for r in data['results']:
        _,noise,cell = r['cell']
        for method,row in r['medians'].items():
            ratio = r['adaptation_ratio'] if method==PROPOSED else {}
            lines.append(f"| {cell} | {noise} | {r['variant']} | {method} | {fmt(row['A_early'])} | "
                         f"{fmt(row['A_late'])} | {fmt(row['T_r'])} | {row['recovery_n']} | {row['unrecovered']} | "
                         f"{fmt(ratio.get('mean'))} | {fmt(ratio.get('max'))} |")
    lines += ['', '| 条件 | 雑音 | 変種 | 相手 | 指標 | HL [dB] | 95% CI [dB] |',
              '|---|---|---|---|---|---:|---:|']
    for r in data['results']:
        _,noise,cell = r['cell']
        for m,metrics in r['comparisons'].items():
            for metric,value in metrics.items():
                low,high=value['ci95']
                lines.append(f"| {cell} | {noise} | {r['variant']} | {m} | {metric} | "
                             f"{fmt(value['hl'])} | [{fmt(low)}, {fmt(high)}] |")
    lines += ['', '| 条件 | 雑音 | 相手 | 変種 | A_late CI 下限 [dB] | 読み方 |',
              '|---|---|---|---|---:|---|']
    for r in data['reading']:
        _,noise,cell = r['cell']
        label = 'その変更で差が消えた' if r['gap_closed'] else 'その要因だけでは説明できない'
        lines.append(f"| {cell} | {noise} | {r['method']} | {r['variant']} | {fmt(r['lower_db'])} | {label} |")
    (OUT/'summary.md').write_text('\n'.join(lines)+'\n')


def main():
    data = summarize(intake())
    r17.write_json(OUT/'summary.json',data)
    report(data)


if __name__=='__main__':
    main()
