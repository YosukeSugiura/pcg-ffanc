"""Regenerate Rule 17d tables from completed shards, without simulation."""
import argparse
from collections import defaultdict
from pathlib import Path
import re

import numpy as np

import revision17_pipeline as r17
from revision17d_eval import ORACLE_EVENT, ORACLE_METHODS, ROOT, SETTINGS, load_donors, oracle_cells, settings
from revision17_summary import nr_trace, paired_description, recovery, summarize, time_records


def read_new(root, layout, names, digest, oracle=False):
    found = {}
    paths = sorted(root.glob('*.jsonl' if oracle else '*/*.jsonl'))
    for path in paths:
        match = re.fullmatch(r'part([0-7])',path.stem)
        if not match:
            raise ValueError(f'bad shard filename: {path}')
        part = int(match[1])
        selected = layout if oracle else {path.parent.name:layout[path.parent.name]}
        expected = {(name,cell,s) for name,cells in selected.items() for cell in cells
                    for s in r17.SEEDS if s % 8 == part}
        seen = set()
        for row in r17.read_jsonl(path):
            key = row['set'],tuple(row['cell']),row['seed']
            records = row['records']
            if (key not in expected or key in seen or key in found or row['smoke'] or row['oracle'] != oracle
                    or row['settings_sha256'] != digest or len(records) != len(names)
                    or {r['method'] for r in records} != names):
                raise ValueError(f'invalid or duplicate result: {path}: {key}')
            if any((r['room'],r['noise'],r['scen'],r['seed']) != (*key[1][:3],key[2]) for r in records):
                raise ValueError(f'record does not match shard key: {key}')
            seen.add(key)
            found[key] = records
        if seen != expected:
            raise ValueError(f'incomplete shard: {path}')
    return found


def replace(row, replacement):
    updates = {rec['method']:rec for rec in replacement}
    return dict(row,records=[updates.get(rec['method'],rec) for rec in row['records']])


def missing(layout, records):
    return [dict(set=name,part=k,missing=sum((name,c,s) not in records for c in group for s in r17.SEEDS if s%8==k))
            for name,group in layout.items() for k in range(8)
            if any((name,c,s) not in records for c in group for s in r17.SEEDS if s%8==k)]


def metrics(entry):
    recovery = time_records(entry)
    return {row['method']:dict(
        NR_early=row['A1'], NR_late=row['A2'],
        Tr_common=(recovery[row['method']]['Tr_common'] or {}).get('seconds') if recovery else None,
    ) for row in entry['records']}


def oracle_summary(records, revised):
    cells = defaultdict(list)
    for key, rows in sorted(records.items()):
        if key not in revised:
            continue
        # Both paths use the same mixed-record Rule 17 common target.  Only
        # change the method under measurement, keeping the donor L2 targets.
        reference = revised[key]
        original = metrics(reference)
        levels = [nr_trace(r)[1] for r in reference['records'] if r['method'] in r17.L2 and not r['fail']]
        level = max(levels) if levels else None
        forced = {}
        for row in rows:
            nr, _ = nr_trace(row)
            t = recovery(nr, level, bool(row['fail'])) if level is not None else None
            forced[row['method']] = dict(NR_early=row['A1'], NR_late=row['A2'],
                                         Tr_common=t['seconds'] if t is not None else None)
        cells[key[:2]].append((forced,original))
    output = []
    for (name,cell), group in cells.items():
        for m in ORACLE_METHODS:
            for metric in ('NR_early','NR_late','Tr_common'):
                modes = {}
                for index, mode in enumerate(('oracle','own_detection')):
                    values = [g[index][m][metric] for g in group if g[index][m][metric] is not None]
                    pairs = [(g[index][r17.PROPOSED][metric],g[index][m][metric]) for g in group]
                    paired = paired_description([round(a-b,3) if metric == 'Tr_common' else a-b
                                                 for a,b in pairs if a is not None and b is not None])
                    paired.pop('p')
                    modes[mode] = dict(median=float(np.median(values)) if values else None,
                                       n=len(values),proposed_minus_method=paired)
                output.append(dict(set=name,cell=cell,method=m,metric=metric,**modes))
    return output


def old_new_summary(old, revised, names):
    buckets = defaultdict(lambda: ([],[]))
    for before,after in zip(old,revised,strict=True):
        a,b = metrics(before),metrics(after)
        for method in names:
            for metric in a[method]:
                x,y = a[method][metric],b[method][metric]
                if x is not None and y is not None:
                    bucket = buckets[method,metric]
                    bucket[0].append(x)
                    bucket[1].append(y)
    return [dict(method=m,metric=k,n=len(a),old=float(np.median(a)),new=float(np.median(b)))
            for (m,k),(a,b) in sorted(buckets.items())]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--donor-shards',type=Path,default=r17.OUT/'shards')
    parser.add_argument('--eval',type=Path,default=ROOT/'eval')
    parser.add_argument('--oracle',type=Path,default=ROOT/'oracle')
    parser.add_argument('--oracle-only', action='store_true', help='refresh only the true-change-time tables')
    args = parser.parse_args()
    r17.rules()
    fixed,changed = settings(SETTINGS)
    digest = r17.sha(SETTINGS.read_bytes())
    layout = r17.cells()
    old = load_donors(args.donor_shards,layout)
    new = read_new(args.eval,layout,changed,digest)
    oracle_layout = oracle_cells()
    forced = read_new(args.oracle,oracle_layout,set(ORACLE_METHODS),digest,oracle=True)
    if not (new.keys() | forced.keys()) <= old.keys():
        raise ValueError('new shards include runs without old records')
    for entry in (*new.values(), *forced.values()):
        for rec in entry:
            name = rec['method']
            params = fixed[name][1]
            if name == r17.PROPOSED:
                params = dict(params,detect=False,oracle_event=ORACLE_EVENT[0])
            if rec['prm'] != params:
                raise ValueError(f'settings mismatch in record: {name}')
    if not args.oracle_only:
        # Keep each set's full family and 40-seed strata intact.
        ready = {name for name,cells in layout.items() if all((name,c,s) in new for c in cells for s in r17.SEEDS)}
        keys = sorted(k for k in old if k[0] in ready)
        before = [old[k] for k in keys]
        revised = [replace(old[k],new[k]) for k in keys]
        result = summarize(revised) if revised else {}
        comparisons = old_new_summary(before,revised,changed)
        absent = missing(layout,new)
        result.update(complete_sets=sorted(ready),missing=absent,old_new=comparisons)
        r17.write_json(args.eval/'summary.json',result)
        md = ['# Rule 17d 再評価', '', f"集計済みセット {', '.join(sorted(ready)) or 'なし'}", '',
              '| 手法 | 指標 | 対の数 | 旧設定の中央値 | 新設定の中央値 |',
              '|---|---|---:|---:|---:|']
        for row in comparisons:
            md.append(f"| {row['method']} | {row['metric']} | {row['n']} | {row['old']:.5f} | {row['new']:.5f} |")
        md.extend(['','| セット | パート | 欠けている run |','|---|---:|---:|'])
        md.extend(f"| {r['set']} | {r['part']} | {r['missing']} |" for r in absent)
        if revised:
            md.extend(['','| 部屋 | 層 | 区分 | 指標 | better | worse | mixed | no decision |',
                       '|---|---|---|---|---:|---:|---:|---:|'])
            for row in result['counts']:
                values = [row[k] for k in ('room','layer','scope','metric')]
                values += [row['counts'][k] for k in ('better','worse','mixed','no decision')]
                md.append('| '+' | '.join(map(str,values))+' |')
        (args.eval/'summary.md').write_text('\n'.join(md)+'\n')
    oracle_ready = {key:rows for key,rows in forced.items() if key in new}
    # D1 and proposed were unchanged. Reuse their old own-detection results.
    targets = {k:replace(old[k],new[k]) for k in oracle_ready}
    oracle = oracle_summary(oracle_ready,targets)
    missing_own = [dict(set=k[0],cell=k[1],seed=k[2]) for k in sorted(forced.keys()-oracle_ready.keys())]
    r17.write_json(args.oracle/'summary.json',dict(cells=oracle,missing=missing(oracle_layout,forced),
                                                waiting_for_own_detection=missing_own))
    lines = ['# Rule 17d 真の変化時刻', '',
             f'通常検出の再評価を待つ run は {len(missing_own)} 件。', '',
             '| セット・条件 | 手法 | 指標 | 通常検出の中央値 | 真値の中央値 | 通常 HL [95% CI] | 真値 HL [95% CI] |',
             '|---|---|---|---:|---:|---:|---:|']
    def text(row):
        if row['median'] is None:
            return '—','—'
        pair = row['proposed_minus_method']
        return (f"{row['median']:.5f}",f"{pair['hl']:.5f} {pair['ci95']}" if pair['hl'] is not None else '—')
    for row in oracle:
        a,b = text(row['own_detection']),text(row['oracle'])
        lines.append(f"| {row['set']} {' / '.join(row['cell'])} | {row['method']} | {row['metric']} | "
                     f"{a[0]} | {b[0]} | {a[1]} | {b[1]} |")
    (args.oracle/'summary.md').write_text('\n'.join(lines)+'\n')


if __name__ == '__main__':
    main()
