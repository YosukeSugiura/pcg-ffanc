"""Summarize complete Rule 17e extension shards and the original Rule 17e pairs."""
from collections import defaultdict
import json

import numpy as np

from revision17e_ablation import EXT_SETS, METHODS, SETS, cells, r17, rules
from revision17e_summary import costs, load
from r17_extra import ablation_tr_main as tr

OUT = r17.ROOT / 'results/r17e_ext'
METRICS = {'A_early': 'A1', 'A_late': 'A2'}


def extension_records(addendum, digest):
    _, base = r17.flags(include_d=False)[r17.PROPOSED]
    settings = (base, dict(base, anchor_prev=True))
    records, missing = {}, []
    for name, group in cells(EXT_SETS).items():
        for part in range(8):
            path = OUT / name / f'part{part}.jsonl'
            expected = {(name, cell, seed) for cell in group
                        for seed in range(1000 + part, 1040, 8)}
            for row in r17.read_jsonl(path) if path.is_file() else ():
                key = row['set'], tuple(row['cell']), row['seed']
                pair = row['records']
                if (key not in expected or row['rule17e_ext_sha256'] != digest
                        or row['rule17e_addendum_sha256'] != addendum
                        or tuple(rec['method'] for rec in pair) != METHODS):
                    raise ValueError(f'invalid or duplicate run in {path}: {key}')
                for rec, params in zip(pair, settings, strict=True):
                    if (rec['prm'] != params
                            or (rec['room'], rec['noise'], rec['scen'], rec['seed']) != (*key[1][:3], key[2])):
                        raise ValueError(f'invalid method metadata in {path}: {key}')
                expected.remove(key)
                records[key] = pair
            missing.extend(sorted(expected))
    if missing or len(records) != 1680:
        raise ValueError(f'{len(records)}/1680 extension pairs; missing: {missing}')
    return records


def restart_records(ref, keys):
    found = defaultdict(dict)
    for name in sorted({key[0] for key in keys}):
        for part in range(8):
            path = f'results/r17d/eval/{name}/part{part}.jsonl'
            for entry in tr.git_jsonl(ref, path):
                key = tr.A.key_of(entry)
                if key not in keys or entry.get('smoke'):
                    continue
                for rec in entry['records']:
                    if rec['method'] in tr.RESTART:
                        if rec['method'] in found[key]:
                            raise ValueError(f'duplicate restart record: {key}, {rec["method"]}')
                        found[key][rec['method']] = rec
    missing = sorted(key for key in keys if set(found.get(key, {})) != set(tr.RESTART))
    if missing:
        raise ValueError(f'missing restart pairs: {missing}')
    return {key: [found[key][m] for m in tr.RESTART] for key in keys}


def differences(records):
    values = defaultdict(list)
    for (name, cell, _), (proposal, variant) in sorted(records.items()):
        for label, field in METRICS.items():
            values[name, cell, label].append(variant[field] - proposal[field])
    comparisons = {}
    for key, runs in values.items():
        d = np.asarray(runs)
        i, j = np.triu_indices(len(d))
        comparisons[key] = dict(set=key[0], cell=key[1], metric=key[2], n=len(d),
                                hl=float(np.median((d[i] + d[j]) / 2)),
                                ci95=r17.previous.bootstrap_ci(d))
    return values, comparisons


def group_stats(records, targets, values, comparisons):
    conditions = {key[:2] for key in records}
    result = dict(conditions=len(conditions), pairs=len(records), costs=costs(records))
    for metric in METRICS:
        keys = [(name, cell, metric) for name, cell in sorted(conditions)]
        rows = [comparisons[key] for key in keys]
        d = np.asarray([x for key in keys if not key[1][2].startswith('S8') for x in values[key]])
        result[metric] = dict(hl_median=float(np.median([row['hl'] for row in rows])),
                              ci_above_zero=sum(row['ci95'][0] > 0 for row in rows),
                              ci_below_zero=sum(row['ci95'][1] < 0 for row in rows),
                              distribution=dict(n=len(d), median=float(np.median(d)),
                                                p05=float(np.quantile(d, .05)),
                                                p95=float(np.quantile(d, .95)),
                                                fraction_gt_1db=float(np.mean(d > 1)),
                                                fraction_lt_minus_0_5db=float(np.mean(d < -.5))))
    abrupt = sorted(key for key in records if tr.abrupt(key))
    valid = [key for key in abrupt if any(not rec['fail'] for rec in targets[key])]
    result['recovery'] = dict(eligible=len(abrupt), no_target=len(abrupt)-len(valid), methods={})
    for i, method in enumerate(METHODS):
        result['recovery']['methods'][method] = (
            tr.summarise(tr.tr_stats([(key, targets[key], records[key][i]) for key in valid], method))
            if valid else None)
    return result


def preflight_reports(addendum, digest):
    reports = {}
    for name in EXT_SETS:
        path = OUT / 'preflight' / f'{name}.json'
        check = json.loads(path.read_text())
        if (check['set'] != name or not check['passed'] or not check['checks']
                or not all(row['passed'] for row in check['checks'])
                or check['rule17e_ext_sha256'] != digest
                or check['rule17e_addendum_sha256'] != addendum):
            raise ValueError(f'invalid proposal preflight: {path}')
        reports[name] = check
    return reports


def report(data):
    lines = ['# Rule 17e 拡張', '',
             '減衰量の対差は提案法 − 変種。共通目標は同一試行の Rule 17d 再始動 2 行から作成。', '',
             '| 集計 | 条件数 | 指標 | HL の中央値 [dB] | CI < 0 | CI > 0 | 変化あり試行数 | 中央値 [dB] | 5%点 | 95%点 | > +1 dB | < −0.5 dB |',
             '|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for group, stats in data['groups'].items():
        for metric in METRICS:
            x = stats[metric]
            d = x['distribution']
            lines.append(f"| {group} | {stats['conditions']} | {metric} | {x['hl_median']:.5f} | "
                         f"{x['ci_below_zero']} | {x['ci_above_zero']} | {d['n']} | {d['median']:.5f} | "
                         f"{d['p05']:.5f} | {d['p95']:.5f} | {d['fraction_gt_1db']:.2%} | "
                         f"{d['fraction_lt_minus_0_5db']:.2%} |")
    lines += ['', '| 集計 | 手法 | T_r [s] | 未再収束 | 目標なし | 平均演算量比 | 最大演算量比 |',
              '|---|---|---:|---:|---:|---:|---:|']
    for group, stats in data['groups'].items():
        recovery = stats['recovery']
        for method, time in recovery['methods'].items():
            c = stats['costs'][method]
            elapsed = f"{time['median']:.3f}" if time else '—'
            count = f"{time['unrecovered']}/{time['runs']}" if time else '—'
            lines.append(f"| {group} | {method} | {elapsed} | {count} | {recovery['no_target']} | "
                         f"{c['mean_ratio']:.6f} | {c['max_ratio']:.6f} |")
    lines += ['', f"Rule 17d 入力コミット `{data['restart_commit']}`。", '',
              '| 事前照合 | 試行数 | ビット一致 | 最大絶対 ΔA_early [dB] | 最大絶対 ΔA_late [dB] |',
              '|---|---:|---:|---:|---:|']
    for name, check in data['preflight'].items():
        rows = check['checks']
        a1, a2 = (max(abs(row['delta_db'][k]) for row in rows) for k in METRICS.values())
        lines.append(f"| {name} | {len(rows)} | {sum(row['bitwise'] for row in rows)} | {a1:.9g} | {a2:.9g} |")
    lines += ['', '位置は 0 始まり。値とある行は項目全体の比較。以前の照合で記録にない詳細は未確認。', '',
              '| セット | 条件 | シード | 不一致項目 | 件数 | 最初の位置 | 旧 → 新 |',
              '|---|---|---:|---|---:|---|---|']
    for name, check in data['preflight'].items():
        for row in check['checks']:
            condition = ' / '.join(map(str, row['cell']))
            for field, matches in row['fields_match'].items():
                if matches:
                    continue
                diff = row.get('differences', {}).get(field)
                if diff is None:
                    detail = '未確認 | 未確認 | 未確認'
                else:
                    pos = diff['first_position']
                    detail = (f"{diff['count']} | {'値' if pos is None else pos} | "
                              f"`{diff['old']}` → `{diff['new']}`")
                lines.append(f"| {name} | {condition} | {row['seed']} | {field} | {detail} |")
    lines += ['', '| セット | 条件 | 指標 | HL [dB] | 95% CI [dB] |', '|---|---|---|---:|---:|']
    for row in data['comparisons']:
        lo, hi = row['ci95']
        lines.append(f"| {row['set']} | {' / '.join(map(str, row['cell']))} | {row['metric']} | "
                     f"{row['hl']:.5f} | [{lo:.5f}, {hi:.5f}] |")
    (OUT / 'summary.md').write_text('\n'.join(lines) + '\n')


def main():
    addendum, digest = rules(extension=True)
    extended = extension_records(addendum, digest)
    original = load(addendum)
    if extended.keys() & original.keys():
        raise ValueError('original and extension records overlap')
    records = original | extended
    if len({key[:2] for key in records}) != 65:
        raise ValueError('expected 65 conditions')
    ref = tr.git('rev-parse', tr.REF_R17D_EVAL).decode().strip()
    targets = restart_records(ref, {key for key in records if tr.abrupt(key)})
    values, comparisons = differences(records)
    subsets = {name: {k: v for k, v in records.items() if k[0] == name}
               for name in (*SETS, *EXT_SETS)}
    by_room = {'A': ('E-A', 'E-SW', 'E-SP'), 'B': ('E-B',), 'C': ('E-C',),
               'MM': ('E-MM',), 'SE': ('E-SE',)}
    subsets.update({room: {k: v for k, v in records.items() if k[0] in sets}
                    for room, sets in by_room.items()})
    subsets['65 条件'] = records
    data = dict(restart_commit=ref, rule17e_ext_sha256=digest, extension_pairs=len(extended),
                preflight=preflight_reports(addendum, digest),
                comparisons=list(comparisons.values()),
                groups={label: group_stats(subset, targets, values, comparisons)
                        for label, subset in subsets.items()})
    r17.write_json(OUT / 'summary.json', data)
    report(data)


if __name__ == '__main__':
    main()
