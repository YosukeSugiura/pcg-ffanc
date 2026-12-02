"""Report Rule 17e paired attenuation, common-target recovery and FLOPs."""
from collections import defaultdict

import numpy as np

from revision17e_ablation import METHODS, OUT, cells, r17, rules
from r17_extra import ablation_tr_main as tr


def load(digest):
    out = {}
    expected_settings = r17.flags(include_d=False)[r17.PROPOSED][1]
    for lo,hi in ((1000,1020),(1020,1040)):
        file = OUT/f'eval_{lo}_{hi-1}.jsonl'
        expected = {(name,cell,seed) for name,group in cells().items() for cell in group
                    for seed in range(lo,hi)}
        seen = set()
        for row in r17.read_jsonl(file):
            key = row['set'],tuple(row['cell']),row['seed']
            records = row['records']
            if (key not in expected or key in seen or row['rule17e_addendum_sha256']!=digest
                    or tuple(r['method'] for r in records)!=METHODS):
                raise ValueError(f'invalid or duplicate run: {key}')
            for rec,params in zip(records,(expected_settings,dict(expected_settings,anchor_prev=True)),strict=True):
                if rec['prm']!=params or (rec['room'],rec['noise'],rec['scen'],rec['seed'])!=(*key[1],key[2]):
                    raise ValueError(f'inconsistent run parameters: {key}')
            seen.add(key)
            out[key] = records
        if seen!=expected:
            raise ValueError(f'incomplete shard: {file}')
    if len(out)!=920:
        raise ValueError('expected 920 pairs')
    return out


def attenuation(records):
    groups = defaultdict(list)
    distribution = defaultdict(list)
    for (name,cell,seed),(proposal,variant) in sorted(records.items()):
        for metric,nr in (('A_early','A1'),('A_late','A2')):
            change = variant[nr]-proposal[nr]
            groups[name,cell,metric].append(change)
            if not cell[2].startswith('S8'):
                distribution[metric].append(change)
    comparisons = []
    for (name,cell,metric),values in groups.items():
        d = np.asarray(values)
        i,j = np.triu_indices(len(d))
        comparisons.append(dict(set=name,cell=cell,metric=metric,n=len(d),
                                hl=float(np.median((d[i]+d[j])/2)),
                                ci95=r17.previous.bootstrap_ci(d)))
    overall = {}
    for metric,values in distribution.items():
        rows = [r for r in comparisons if r['metric']==metric]
        if len(rows)!=23 or len(values)!=840:
            raise ValueError(f'incorrect attenuation coverage: {metric}')
        d = np.asarray(values)
        overall[metric] = dict(conditions=len(rows),hl_median=float(np.median([r['hl'] for r in rows])),
                               ci_above_zero=sum(r['ci95'][0]>0 for r in rows),
                               ci_below_zero=sum(r['ci95'][1]<0 for r in rows),
                               distribution=dict(n=len(d),median=float(np.median(d)),
                                                 p05=float(np.quantile(d,.05)),p95=float(np.quantile(d,.95)),
                                                 fraction_gt_1db=float(np.mean(d>1)),
                                                 fraction_lt_minus_0_5db=float(np.mean(d<-.5))))
    return comparisons,overall


def recovery(records,targets):
    tr.check_coverage(records,'Rule 17e ablation')
    tr.check_coverage(targets,'Rule 17d restart targets')
    if not records.keys()<=targets.keys():
        raise ValueError('missing matched Rule 17d restart rows')
    result = {}
    for i,name in enumerate(METHODS):
        stats = tr.tr_stats([(key,targets[key],pair[i]) for key,pair in sorted(records.items())],name)
        result[name] = tr.summarise(stats)
        if stats['runs']!=680 or stats['conditions']!=17:
            raise ValueError(f'incomplete T_r sample: {name}')
    return result


def costs(records):
    result = {}
    for i,name in enumerate(METHODS):
        group = [pair[i] for pair in records.values()]
        weights = [len(r['tp']) for r in group]
        result[name] = dict(mean=float(np.average([r['flops_mean'] for r in group],weights=weights)),
                            max=max(r['flops_max'] for r in group), hops=sum(weights),
                            failures=sum(r['fail'] for r in group))
    for k in ('mean','max'):
        for row in result.values():
            row[f'{k}_ratio']=row[k]/result[METHODS[0]][k]
    return result


def write_report(data):
    lines = ['# Rule 17e アンカーの比較', '',
             '減衰量の対差は提案法 − 変種。NR の符号を反転。CI は対応差の bootstrap 10,000回、seed 0。', '',
             '| 指標 | 条件別 HL の中央値 [dB] | CI が0より上 | CI が0より下 |',
             '|---|---:|---:|---:|']
    for m,x in data['overall'].items():
        lines.append(f"| {m} | {x['hl_median']:.5f} | {x['ci_above_zero']}/23 | {x['ci_below_zero']}/23 |")
    lines += ['', '| 指標 | 中央値 [dB] | 5%点 [dB] | 95%点 [dB] | > +1 dB | < −0.5 dB |',
              '|---|---:|---:|---:|---:|---:|']
    for m,x in data['overall'].items():
        d=x['distribution']
        lines.append(f"| {m} | {d['median']:.5f} | {d['p05']:.5f} | {d['p95']:.5f} | "
                     f"{d['fraction_gt_1db']:.2%} | {d['fraction_lt_minus_0_5db']:.2%} |")
    lines += ['', '分布は変化あり840試行。演算量は適応と共通の合計で、平均は全記録ホップで集計。', '',
              '| 手法 | 共通目標 T_r [s] | 未再収束 | 平均 FLOP | 最大 FLOP | 平均比 | 最大比 | 失敗 |',
              '|---|---:|---:|---:|---:|---:|---:|---:|']
    for m,t in data['recovery'].items():
        c=data['costs'][m]
        lines.append(f"| {m} | {t['median']:.3f} | {t['unrecovered']}/680 | {c['mean']:.2f} | {c['max']:.0f} | "
                     f"{c['mean_ratio']:.6f} | {c['max_ratio']:.6f} | {c['failures']} |")
    lines += ['',f"共通目標の Rule 17d 入力コミット `{data['restart_commit']}`。",'',
              '| セット | 条件 | 指標 | HL [dB] | 95% CI [dB] |','|---|---|---|---:|---:|']
    for r in data['comparisons']:
        lo,hi=r['ci95']
        lines.append(f"| {r['set']} | {' / '.join(r['cell'])} | {r['metric']} | {r['hl']:.5f} | [{lo:.5f}, {hi:.5f}] |")
    (OUT/'summary.md').write_text('\n'.join(lines)+'\n')


def main():
    records=load(rules())
    comparisons,overall=attenuation(records)
    restart_commit=tr.git('rev-parse',tr.REF_R17D_EVAL).decode().strip()
    tr.REF_R17D_EVAL=restart_commit
    data=dict(runs=len(records),restart_commit=restart_commit,comparisons=comparisons,overall=overall,
              recovery=recovery(records,tr.restart_r17d()),costs=costs(records))
    r17.write_json(OUT/'summary.json',data)
    write_report(data)


if __name__=='__main__':
    main()
