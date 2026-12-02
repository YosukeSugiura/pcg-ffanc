"""Validate and integrate complete Rule 17 shards and calculate fixed comparisons."""
import argparse
from collections import Counter, defaultdict

import numpy as np

import revision17_pipeline as r17

CHANGE = 63
HOP = .016
FE = r17.previous.R.ev.FE
LAYERS = {'FD': r17.FD, 'RLS': r17.RLS}
LIMITS = {'A1': 1., 'A2': .5, 'Tr_common': .1, 'Tr_own': .1, 'Tr_sensitivity': .1}


def nr_trace(row):
    """Rule 16e corrected power ratio and trailing four-hop window."""
    tp, up = (np.asarray(row[key], float) for key in ('tp', 'up'))
    if tp.shape != up.shape or tp.ndim != 1:
        raise ValueError('unaligned power traces')
    nr = np.full(len(tp), np.nan)
    if len(tp) >= 4:
        tail = np.lib.stride_tricks.sliding_window_view
        with np.errstate(divide='ignore', invalid='ignore'):
            nr[3:] = 10 * np.log10(tail(up, 4).sum(axis=1) / tail(tp, 4).sum(axis=1))
    pre = float(np.median(nr[CHANGE-16:CHANGE])) if len(nr) >= CHANGE else None
    if not row['fail'] and (pre is None or not np.isfinite(pre)):
        raise ValueError('stable run has no finite pre-change level')
    return nr, pre


def recovery(nr, pre, failed, margin=3., length=10):
    """Rule 16e, retain the original observed horizon for failures."""
    streak, start = 0, None
    if not failed:
        for h in range(CHANGE, len(nr)):
            streak = streak+1 if nr[h] >= pre-margin else 0
            if streak == length:
                start = h-length+1
                break
    return dict(seconds=round(max(0, (len(nr)-1 if start is None else start)-CHANGE)*HOP, 3),
                unrecovered=start is None)


def time_records(entry):
    if entry['set'] == 'E-SP' or entry['cell'][2].startswith(('S8', 'S5', 'R3')):
        return None
    rows = {r['method']: r for r in entry['records']}
    traces = {method: nr_trace(row) for method, row in rows.items()}
    l2 = [traces[m][1] for m in r17.L2 if not rows[m]['fail']]
    level = max(l2) if l2 else None
    result = {}
    for method, (nr, pre) in traces.items():
        fail = bool(rows[method]['fail'])
        result[method] = {
            'Tr_common': None if level is None else recovery(nr, level, fail),
            'Tr_own': recovery(nr, pre, fail),
            'Tr_sensitivity': None if level is None else recovery(nr, level, fail, 6., 5),
        }
    return result


def paired_description(values, alpha=.05):
    if not len(values):
        return dict(n=0, median=None, hl=None, ci95=None, p=1.)
    x = np.asarray(values, float)
    i,j = np.triu_indices(len(x))
    return dict(n=len(x), median=float(np.median(x)), hl=float(np.median((x[i]+x[j])/2)),
                ci95=r17.previous.bootstrap_ci(x, alpha), p=FE.pval(x))


def apply_holm(rows, combine=False):
    families = defaultdict(list)
    for row in rows:
        layer = 'FD+RLS' if combine else row['layer']
        metric = 'A1+A2' if row['metric'] in ('A1','A2') else row['metric']
        families[row['set'], layer, metric].append(row)
    result = []
    for family, tests in sorted(families.items()):
        for row, p in zip(tests, FE.holm([r['p'] for r in tests]), strict=True):
            d, limit = row['median'], LIMITS[row['metric']]
            label = ('better' if d is not None and p < .05 and d <= -limit else
                     'worse' if d is not None and p < .05 and d >= limit else 'no decision')
            result.append(dict(row, family=list(family), family_size=len(tests), holm_p=float(p), label=label))
    return result


def report_counts(tests, omit=frozenset()):
    groups = defaultdict(dict)
    for row in tests:
        cell = tuple(row['cell'])
        if (row['set'], cell) not in omit:
            groups[row['set'], cell, row['layer'], row['method']][row['metric']] = row
    counts, worse = defaultdict(Counter), []
    for (name, cell, layer, method), metrics in groups.items():
        row = next(iter(metrics.values()))
        room = name if name == 'E-SE' else cell[0]
        scope = row['scope']
        signs = {metrics[k]['label'] for k in ('A1','A2')}
        joint = 'mixed' if {'better','worse'} <= signs else ('better' if 'better' in signs else
                                                           'worse' if 'worse' in signs else 'no decision')
        counts[room, layer, scope, 'A1+A2'][joint] += 1
        for key, value in metrics.items():
            if key != 'A1' or scope != 'stationary':
                counts[room, layer, scope, key][value['label']] += 1
            if value['label'] == 'worse':
                worse.append(value)
    return ([dict(room=room, layer=layer, scope=scope, metric=metric, counts={
                k: count[k] for k in ('better','worse','mixed','no decision')})
             for (room,layer,scope,metric), count in sorted(counts.items())], worse)


def summarize(entries, smoke=False):
    groups = defaultdict(list)
    for entry in entries:
        groups[entry['set'], tuple(entry['cell'])].append(entry)
    tests, descriptive, recovery_stats, detections, failures, method_metrics = [], [], [], [], [], []
    all_failed = set()
    costs = defaultdict(lambda: [0., 0., 0., 0., 0])
    cell_counts = Counter(name for name,_ in groups)
    for (name, cell), runlist in sorted(groups.items()):
        runs = [{r['method']:r for r in entry['records']} for entry in sorted(runlist, key=lambda r:r['seed'])]
        count = sum(any(stop > 8000 for stop,_ in run[r17.PROPOSED]['detections']) for run in runs)
        stationary = cell[2].startswith('S8')
        scope = 'stationary' if stationary else 'at_least_20' if count >= 20 else 'under_20'
        detections.append(dict(set=name, cell=cell, detected=count, runs=len(runs), scope=scope,
                               alarms=sum(len(run[r17.PROPOSED]['detections']) for run in runs)))
        f = {m:sum(run[m]['fail'] for run in runs) for m in runs[0]}
        failures.append(dict(set=name, cell=cell, counts=f))
        if all(f[m] >= 30 for m in (r17.PROPOSED,*r17.L2)):
            all_failed.add((name, cell))
        time = [t for entry in sorted(runlist,key=lambda r:r['seed']) if (t := time_records(entry)) is not None]
        if time:
            for m in runs[0]:
                for metric in ('Tr_common','Tr_own','Tr_sensitivity'):
                    table = [t[m][metric] for t in time if t[m][metric] is not None]
                    recovery_stats.append(dict(set=name, cell=cell, method=m, metric=metric,
                        n=len(table), excluded=len(time)-len(table), unrecovered=sum(t['unrecovered'] for t in table),
                        quantiles=np.quantile([t['seconds'] for t in table], [.25,.5,.75]).tolist() if table else None))
        for m in runs[0]:
            method_metrics.append(dict(set=name, cell=cell, method=m, runs=len(runs),
                quantiles={k: np.quantile([r[m][k] for r in runs], [.25,.5,.75]).tolist() for k in ('A1','A2')},
                A2_continuous=[dict(seed=r[m]['seed'], A2=r[m]['A2'], fail=r[m]['fail']) for r in runs]
                if name == 'E-SP' or cell[2].startswith(('S5','R3')) else None))
            for run in runs:
                a, c = (np.asarray(run[m][k]) for k in ('adaptation_flops','common_flops'))
                acc = costs[name if name == 'E-SE' else cell[0],m]
                acc[0] += float(a.sum())
                acc[1] += float((a+c).sum())
                acc[2] = max(acc[2], float(a.max(initial=0)))
                acc[3] = max(acc[3], float((a+c).max(initial=0)))
                acc[4] += len(a)
            if m == r17.PROPOSED:
                continue
            layer = next((k for k,v in LAYERS.items() if m in v), None)
            for metric in ('A1','A2',*(['Tr_common','Tr_own','Tr_sensitivity'] if time else [])):
                info = dict(set=name, cell=cell, method=m, scope=scope, metric=metric)
                if metric in ('A1','A2'):
                    values = [run[r17.PROPOSED][metric]-run[m][metric] for run in runs]
                    successful = [v for run,v in zip(runs,values,strict=True)
                                  if not (run[r17.PROPOSED]['fail'] or run[m]['fail'])]
                else:
                    pairs = [(t[r17.PROPOSED][metric],t[m][metric]) for t in time]
                    values = [round(a['seconds']-b['seconds'], 3) for a,b in pairs if a is not None and b is not None]
                stats = paired_description(values)
                row = dict(**info, **stats)
                if layer:
                    tests.append(dict(row, layer=layer))
                if metric in ('A1','A2'):
                    row['successful_pairs'] = paired_description(successful)
                    if m in (*r17.L2,*r17.RLS):
                        upper = stats['ci95'][1] if stats['ci95'] else None
                        row['within_margin'] = upper is not None and upper < LIMITS[metric]
                    if m in r17.L2:
                        row['bonferroni_ci'] = r17.previous.bootstrap_ci(values, .05/(2*cell_counts[name]*len(r17.L2)))
                        row['bonferroni_within_margin'] = row['bonferroni_ci'][1] < LIMITS[metric]
                descriptive.append(row)
    main, combined = apply_holm(tests), apply_holm(tests, combine=True)
    costs_table = []
    for (room,m),(a,t,am,tm,n) in sorted(costs.items()):
        pa,pt,pam,ptm,pn = costs[room,r17.PROPOSED]
        costs_table.append(dict(room=room, method=m, hops=n, adaptation_mean=a/n if n else None,
                                total_mean=t/n if n else None, adaptation_max=am, total_max=tm,
                                adaptation_mean_ratio=(a/n)/(pa/pn) if n and pa else None,
                                total_mean_ratio=(t/n)/(pt/pn) if n and pt else None,
                                adaptation_max_ratio=am/pam if pam else None, total_max_ratio=tm/ptm if ptm else None))
    margin_counts = defaultdict(Counter)
    for row in descriptive:
        if 'within_margin' not in row:
            continue
        for scope in ('all','excluding_all_failed'):
            if scope == 'excluding_all_failed' and (row['set'],tuple(row['cell'])) in all_failed:
                continue
            cell = row['cell']
            room = row['set'] if row['set'] == 'E-SE' else cell[0]
            layer = 'L2' if row['method'] in r17.L2 else 'RLS'
            count = margin_counts[room, layer, scope, row['metric']]
            count['n'] += 1
            count['within_margin'] += row['within_margin']
            if layer == 'L2':
                count['bonferroni_within_margin'] += row['bonferroni_within_margin']
    sweep = []
    aliases = {'S1 src 10cm': [('E-SW', 10.)], 'S2 src 30cm': [('E-SW', 30.)],
               'S5 src 30cm cont': [('E-SP', .5)]}
    for r in method_metrics:
        name, (_, noise, scenario, *_) = r['set'], r['cell']
        if name == 'E-SW':
            points = [(name,float(scenario.split()[1].removesuffix('cm')))]
        elif name == 'E-SP':
            points = [(name,float(scenario.split()[1].removesuffix('mps')))]
        else:
            points = aliases.get(scenario, []) if name == 'E-A' else []
        for sweep_name,x in points:
            sweep.append(dict(set=sweep_name, source=name, cell=r['cell'], noise=noise,
                              x=x, method=r['method'], A1=r['quantiles']['A1']))
    return dict(smoke=smoke, method_metrics=method_metrics, sweeps=sweep, counts=report_counts(main)[0], worse=report_counts(main)[1],
                combined_family_counts=report_counts(combined)[0], excluding_all_failed_counts=report_counts(main, all_failed)[0],
                tests=main, combined_tests=combined, comparisons=descriptive, detections=detections,
                failures=failures, all_failed=sorted(all_failed), recovery=recovery_stats, costs=costs_table,
                margin_counts=[dict(room=r, layer=l, scope=s, metric=m, counts=dict(c))
                               for (r,l,s,m),c in sorted(margin_counts.items())],
                l2_unestablished=[r for r in descriptive if r['method'] in r17.L2 and not r.get('within_margin',True)])


def shard_of(path):
    """Shard index and count from the file name: parity-P (2 parts) or part-P-of-K (Rule 17a)."""
    stem = path.stem
    if stem.startswith('parity-'):
        p, k = int(stem.removeprefix('parity-')), 2
    elif stem.startswith('part-') and '-of-' in stem:
        a, b = stem.removeprefix('part-').split('-of-')
        p, k = int(a), int(b)
    else:
        raise ValueError(f'invalid shard: {path}')
    if k not in (2, 4, 8) or not 0 <= p < k:
        raise ValueError(f'invalid shard: {path}')
    return p, k


def intake(mode, *, drops=(), status_only=False):
    layout = r17.cells()
    tree = r17.OUT / ('smoke' if mode == 'smoke' else 'shards')
    out, progress = [], []
    seen = set()
    calibration = r17.sha(r17.CALIBRATION.read_bytes())
    for name,cells in layout.items():
        if name in drops:
            if (tree/name).exists() and any((tree/name).iterdir()):
                raise ValueError(f'cannot exclude started set {name}')
            continue
        for path in sorted((tree/name).glob('*.jsonl')):
            meta = r17.json.loads(path.with_suffix('.provenance.json').read_text())
            if (meta['set'] != name or meta['rule_sha256'] != r17.RULE_HASH
                    or meta['calibration_sha256'] != calibration
                    or meta['cpu_check']['rows'] != 40 or meta['cpu_check']['max_delta_db'] > .01
                    or meta['threads']['PRA_NUM_THREADS'] != '2'):
                raise ValueError(f'invalid provenance: {path}')
            rows = r17.read_jsonl(path)
            if mode == 'smoke':
                expected = {(r17.smoke_cell(cells),300)}
            else:
                shard, nshard = shard_of(path)
                expected = {(c,s) for c in cells for s in r17.SEEDS if s%nshard == shard}
            keys = [(tuple(e['cell']),e['seed']) for e in rows]
            if len(keys) != len(expected) or set(keys) != expected:
                raise ValueError(f'incomplete or duplicate records: {path}')
            for entry in rows:
                key = (name,tuple(entry['cell']),entry['seed'])
                if key in seen or entry['set'] != name or tuple(r['method'] for r in entry['records']) != r17.methods(name):
                    raise ValueError(f'wrong set, duplicate or wrong methods: {key}')
                seen.add(key)
                for record in entry['records']:
                    if len(record['tp']) != len(record['up']) or not np.isfinite(record['up']).all():
                        raise ValueError(f'invalid reference trace: {key}')
                    if any(x is None for x in record['tp']) and not record['fail']:
                        raise ValueError(f'unflagged non-finite residual: {key}')
            out.extend(rows)
            progress.append(dict(set=name, shard=path.stem, rows=len(rows), provenance=meta))
    if mode == 'main' and not status_only:
        expected_sets = set(layout)-set(drops)
        full = {(name,c,s) for name in expected_sets for c in layout[name] for s in r17.SEEDS}
        if {k for k in seen if k[0] in expected_sets} != full:
            raise ValueError('all included sets must have complete shards before statistical analysis')
    if not out and not status_only:
        raise ValueError('no validated records')
    return out,progress


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('status','smoke','main'))
    parser.add_argument('--all-sets-started', action='store_true')
    parser.add_argument('--unstarted', action='append', choices=tuple(r17.cells()), default=[])
    args = parser.parse_args()
    if args.mode == 'main' and not args.all_sets_started:
        parser.error('main requires explicit --all-sets-started')
    entries, progress = intake(args.mode, drops=args.unstarted, status_only=args.mode=='status')
    if args.mode == 'status':
        print(r17.json.dumps(progress, indent=2))
        return
    result = summarize(entries, smoke=args.mode=='smoke')
    result.update(inputs=progress, unstarted=args.unstarted)
    path = r17.OUT / ('smoke_summary.json' if args.mode=='smoke' else 'summary.json')
    r17.write_json(path,result)
    rows = ['| 部屋 | 層 | 区分 | 指標 | better | worse | mixed | no decision |',
            '|---|---|---|---|---:|---:|---:|---:|']
    for row in result['counts']:
        fields = [row[k] for k in ('room','layer','scope','metric')]
        values = [row['counts'][k] for k in ('better','worse','mixed','no decision')]
        rows.append('| ' + ' | '.join(map(str, fields+values)) + ' |')
    path.with_suffix('.md').write_text('# Rule 17 ' + args.mode + '\n\n'+'\n'.join(rows)+'\n')


if __name__ == '__main__':
    main()
