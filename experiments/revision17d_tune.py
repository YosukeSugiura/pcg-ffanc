"""Rule 17d §1: reproduce the seven historical scores before opening the grid."""
import argparse
from decimal import Decimal
import hashlib
import json
import os
from multiprocessing import get_context
from pathlib import Path
import time

import eval_v2 as legacy
import revision11_methods as r11
import revision17_pipeline as r17

OUT = r17.ROOT / 'results/r17d/tune'
DEFAULT_RECORDS = OUT / 'records.jsonl'
REPRODUCE = ('FD-FxNLMS', 'MFBLMS', 'convex FD-FxNLMS', 'FDKF', 'RLS', 'VFF-RLS', 'RLS + CUSUM')
SEEDS = (*range(300, 310), *range(600, 620))
CASES = {(noise, scene, seed) for noise, scene in legacy.COMBOS15 for seed in SEEDS}


def verify_rules():
    r17.rules()
    r17.committed(r17.CONFIG)
    for name in ('REVISION_RULE_17d.md', 'REVISION_RULE_17d_ADDENDUM.md'):
        path = r17.ROOT / 'docs/current' / name
        r17.committed(path)
        seal = path.with_suffix('.md.sha256')
        r17.committed(seal)
        if hashlib.sha256(path.read_bytes()).hexdigest() != seal.read_text().split()[0]:
            raise ValueError(f'hash mismatch: {name}')
    if len(CASES) != 450 or tuple(legacy.TUNE) != SEEDS:
        raise ValueError('historical evaluation domain changed')


def expected_score(name, params):
    if name == 'MFBLMS':
        return json.loads((r11.SEL_DIR/'selected.json').read_text())['new_rows'][name]['score']
    if name == 'RLS + CUSUM':
        return json.loads((legacy.SEL.parent/'protocol_v2_sel_cusum/selected.json').read_text())['score']
    selected = json.loads((legacy.SEL/'selected_e.json').read_text())['selected'][name]
    rows = {}
    for file in sorted(legacy.SEL.glob('runs*.jsonl')):
        for row in legacy.read_jsonl(file):
            if row['method'] == name and row['cfg'] == selected and row['prm'] == params:
                key = row['noise'], row['scen'], row['seed']
                prior = rows.setdefault(key, row)
                if any(prior[k] != row[k] for k in ('fail', 'A1', 'A2')):
                    raise ValueError(f'conflicting historical record: {name} {key}')
    if rows.keys() != CASES or any(row['fail'] for row in rows.values()):
        raise ValueError(f'incomplete historical selection: {name}')
    return legacy.score(list(rows.values()))


def simulate(task):
    name, kind, params, noise, scene, seed, *options = task
    phase, events = options or ('reproduction', None)
    if (noise, scene, seed) not in CASES:
        raise ValueError('outside the Rule 17d development domain')
    start = time.perf_counter()
    if phase == 'donor':
        cfg = r17.cfg_for(('A', noise, scene))
        raw = r17.execute(cfg, seed, kind, params, scene)
        return dict(phase=phase, method=name, params=params, noise=noise, scen=scene, seed=seed,
                    events=r11.epcg_events(raw), wall_s=time.perf_counter()-start)
    actual = dict(params, det_events=events) if events is not None else params
    if name == 'MFBLMS':
        record, _ = r11.run_record(name, kind, params, 'A', noise, scene, seed)
    else:
        cfg = legacy.cfg_of('A', noise, scene)
        raw = legacy.D.P.run(cfg, seed, kind, actual, legacy.TT, None if scene.startswith('S8') else legacy.D.CH)
        tp, up = raw['total_power'], raw['uncontrolled_power']
        record = dict(method=name, prm=params, room='A', noise=noise, scen=scene, seed=seed,
                      flag_stable=bool(raw['stable']), tp=list(tp), up=list(up[:len(tp)]), hops_full=len(up))
    m = legacy.run_metrics(record)
    return dict(phase=phase, method=name, params=params, noise=noise, scen=scene, seed=seed,
                fail=int(m['fail']), A1=float(m['A1']), A2=float(m['A2']),
                pra_threads=int(os.environ['PRA_NUM_THREADS']), wall_s=time.perf_counter()-start)


def reproduce(path=DEFAULT_RECORDS):
    verify_rules()
    OUT.mkdir(parents=True, exist_ok=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    fixed = r17.baseline_flags()
    results = {}
    for name in REPRODUCE:
        kind, params = fixed[name]
        old = expected_score(name, params)
        threads = '3' if name == 'RLS + CUSUM' else '2'
        os.environ['PRA_NUM_THREADS'] = threads
        meta = r17.environment(pra_threads=int(threads))
        cached = {}
        for row in read_records(path):
            if row['phase'] == 'reproduction' and row['method'] == name:
                key = row['noise'], row['scen'], row['seed']
                if key not in CASES or key in cached or row['params'] != params or row['pra_threads'] != int(threads):
                    raise ValueError(f'incompatible cached run: {name} {key}')
                cached[key] = row
        with get_context('spawn').Pool(2) as pool, path.open('a') as stream:
            jobs = [(name, kind, params, *key, 'reproduction', None) for key in sorted(CASES) if key not in cached]
            for row in pool.imap(simulate, jobs, chunksize=5):
                cached[row['noise'], row['scen'], row['seed']] = row
                stream.write(json.dumps(row, allow_nan=False)+'\n')
                stream.flush()
        failures = sum(row['fail'] for row in cached.values())
        score = legacy.score(list(cached.values()))
        delta = score-old
        passed = not failures and abs(delta) <= .01
        results[name] = dict(params=params, prior_db=old, reproduced_db=score, delta_db=delta,
                             failures=failures, runs=len(cached), passed=passed, provenance=meta)
        r17.write_json(OUT/'reproduction.json', results)
        print(f'{name}: {old:.8f} -> {score:.8f} dB, difference {delta:+.8f}, failures {failures}', flush=True)
        if not passed:
            raise SystemExit('Rule 17d addendum §5: score reproduction failed')


DELTAS = (.001, .003, .01, .03, .1)


def settings_key(params):
    return json.dumps(params, sort_keys=True)


def read_records(path, *, summary=False):
    paths = (DEFAULT_RECORDS, path)
    if summary:
        paths = (*paths, *sorted(OUT.glob('records*.jsonl')))
    seen = {}
    for source in dict.fromkeys(p.resolve() for p in paths):
        if not source.exists():
            continue
        for row in r17.read_jsonl(source):
            key = (row['phase'], row['method'], settings_key(row['params']),
                   row['noise'], row['scen'], row['seed'])
            prior = seen.get(key)
            if prior is None:
                seen[key] = row
            elif {k: v for k, v in prior.items() if k != 'wall_s'} != {
                    k: v for k, v in row.items() if k != 'wall_s'}:
                raise ValueError(f'conflicting records: {source}: {key}')
    return list(seen.values())


class IncompleteCandidate(Exception):
    """A required candidate has incomplete records during summary replay."""


class TuningRuns:
    def __init__(self, pool, stream, rows):
        self.pool, self.stream = pool, stream
        self.cache = {}
        for r in rows:
            key = (r['phase'], r['method'], settings_key(r['params']))
            case = r['noise'], r['scen'], r['seed']
            group = self.cache.setdefault(key, {})
            if case not in CASES or case in group:
                raise ValueError(f'invalid or duplicate record: {key} {case}')
            group[case] = r

    def run(self, phase, name, kind, params, donors=None):
        cache = self.cache.setdefault((phase, name, settings_key(params)), {})
        jobs = [(name, kind, params, *key, phase, donors[key]['events'] if donors is not None else None)
                for key in sorted(CASES) if key not in cache]
        if jobs and self.pool is None:
            raise IncompleteCandidate(f'{name}: {params}: {len(jobs)} missing runs')
        if not jobs:
            return cache
        print(f'{name}: {len(cache)} cached, {len(jobs)} pending for {params}', flush=True)
        for row in self.pool.imap(simulate, jobs, chunksize=5):
            cache[row['noise'], row['scen'], row['seed']] = row
            self.stream.write(json.dumps(row, allow_nan=False)+'\n')
            self.stream.flush()
        return cache


def choose(table, old):
    admissible = [row for row in table if row['score_db'] is not None]
    if not admissible:
        raise ValueError('no admissible setting')
    best = min(row['score_db'] for row in admissible)
    near = [row for row in admissible if row['score_db']-best < .02]
    def coordinates(params):
        if 'mu_hi' in params:
            return {'mu_hi/mu': Decimal(str(round(params['mu_hi']/params['mu'], 12))),
                    'K': Decimal(params['K'])}
        return {key: Decimal(str(value)) for key, value in params.items()
                if isinstance(value, (int, float)) and not isinstance(value, bool)}

    reference = coordinates(old)
    distances = [[abs(value-reference[key]) for key, value in sorted(coordinates(row['params']).items())]
                 for row in near]
    winners = [row for row, distance in zip(near, distances, strict=True)
               if all(all(a <= b for a,b in zip(distance, other, strict=True)) for other in distances)]
    if len(winners) != 1:
        raise ValueError(f'tie has no unique closest setting to {old}: {[r["params"] for r in near]}')
    return winners[0]


def point(axis, value, direction, step):
    v = Decimal(str(value))
    if axis == 'lam':
        gap = 1-v
        return float(1-(gap*2 if direction < 0 else gap/2))
    if step == 'ratio':
        candidate = v/2 if direction < 0 else 2*v
    else:
        candidate = v+direction*Decimal(str(step))
    return int(candidate) if isinstance(value, int) else float(candidate)


def tune_one(name, kind, old, runs, donor, chosen, reproduction):
    table = []

    def measure(params):
        for entry in table:
            if entry['params'] == params:
                return entry
        group = runs.run('tuning', name, kind, params, donor)
        failures = sum(r['fail'] for r in group.values())
        row = dict(params=params, failures=failures, runs=len(group),
                   score_db=None if failures else legacy.score(list(group.values())))
        table.append(row)
        if runs.pool is not None:
            print(name, params, row['score_db'], 'failures', failures, flush=True)
        return row

    def extend(axis, values, step):
        grid = set(values)
        for _ in range(4):
            now = choose(table, old)['params']
            value = now[axis]
            if value not in (min(grid), max(grid)):
                break
            direction = -1 if value == min(grid) else 1
            if axis == 'lam' and value == 1.:
                break
            candidate = point(axis, value, direction, step)
            if candidate == value:
                break
            entry = measure(dict(now, **{axis: candidate}))
            grid.add(candidate)
            if entry['failures']:
                break
        return grid

    if donor is None and name != 'RLS + CUSUM':
        ref = reproduction[name]
        base = dict(params=old, failures=ref['failures'], runs=ref['runs'], score_db=ref['reproduced_db'])
        table.append(base)
    else:
        base = measure(old)

    axes = {}
    if name == 'FD-FxNLMS':
        axes['mu'] = extend('mu', (.05,.10,.15,.20,.25,.30), .05)
    elif name == 'MFBLMS':
        axes['mu'] = {.025,.05,.10,.15,.20,.25,.30}
    elif name == 'convex FD-FxNLMS':
        for params in legacy.GRID[name][1]:
            measure(params)
        for fast, slow in ((.50,.30),(.65,.20),(.65,.30),(.35,.20)):
            measure(dict(old, mu_fast=fast, mu_slow=slow))
    elif name == 'FDKF':
        axes['P0'] = extend('P0', (10.,30.), 'ratio')
    elif name == 'RLS':
        axes['lam'] = extend('lam', (.9995,.9998,.9999), None)
    elif name == 'VFF-RLS':
        axes['N0'] = extend('N0', (500.,2000.), 'ratio')
    elif name == 'RLS + CUSUM':
        axes['cusum_k'] = extend('cusum_k', (16,32), 'ratio')
    elif name in r17.L2:
        lam_grid = (.9999, 1.) if name == r17.L2[0] else (.9998, .9999, 1.)
        for lam in lam_grid:
            for delta in DELTAS:
                measure(dict(old, lam=lam, delta=delta))
        axes['lam'] = extend('lam', lam_grid, None)
        axes['delta'] = set(DELTAS)
        if name == r17.L2[1]:
            axes['hybrid'] = extend('hybrid', (512,1024,2048), 'ratio')
    elif name in r17.drows.DROWS[:2]:
        mu = chosen['FD-FxNLMS']['selected']['mu']
        for ratio in (1.5,2,3,4):
            for K in (4,8,16,32,64):
                measure(dict(old, mu=mu, mu_hi=mu*ratio, K=K))
        # Restrict the new selection to configurations on the prescribed grid.
        candidates = [x for x in table if x['params']['mu'] == mu and
                      any(x['params']['mu_hi'] == mu*k for k in (1.5,2,3,4))]
        axes.update(mu_hi={mu*1.5,mu*2,mu*3,mu*4}, K={4,8,16,32,64})
    elif name == r17.drows.DROWS[2]:
        final = measure(dict(old, P0=chosen['FDKF']['selected']['P0']))
    else:
        raise ValueError(f'unknown method: {name}')
    if name != r17.drows.DROWS[2]:
        final = choose(candidates if name in r17.drows.DROWS[:2] else table, old)
    prev, score = base['score_db'], final['score_db']
    params = final['params']
    return dict(old=old, selected=params, changed=params != old, old_score_db=prev, new_score_db=score,
                delta_db=None if prev is None or score is None else score-prev,
                boundary_axes=[k for k,v in axes.items() if params[k] in (min(v),max(v))],
                candidates=table, kind=kind)


def write_selection(chosen, reproduction, provenance, complete):
    r17.write_json(OUT/'summary.json', dict(reproduction=reproduction, methods=chosen,
                                          complete=complete, provenance=provenance))
    lines = ['# Rule 17d §1 比較法の再調整', '',
             '| 手法 | 旧設定 | 新設定 | 旧スコア | 新スコア | 差 [dB] | 端の軸 | 変更 |',
             '|---|---|---|---:|---:|---:|---|---|']
    for name, row in chosen.items():
        lines.append(f"| {name} | {row['old']} | {row['selected']} | {row['old_score_db']} | "
                     f"{row['new_score_db']} | {row['delta_db']} | {', '.join(row['boundary_axes'])} | {row['changed']} |")
    for name, row in chosen.items():
        lines += ['', f'## {name}', '', '| 設定 | スコア [dB] | 失敗 | run |',
                  '|---|---:|---:|---:|']
        lines += [f"| {x['params']} | {x['score_db']} | {x['failures']} | {x['runs']} |" for x in row['candidates']]
    (OUT/'summary.md').write_text('\n'.join(lines)+'\n')
    if complete:
        r17.write_json(OUT/'selected.json',
                       {name: dict(set=row['selected'], unset=sorted(row['old'].keys()-row['selected'].keys()))
                        for name,row in chosen.items()})


def replay_summary(path, names, fixed, reproduction, meta):
    runner = TuningRuns(None, None, read_records(path, summary=True))
    chosen = {}
    for name in names:
        try:
            donor = runner.run('donor', r17.PROPOSED, *fixed[r17.PROPOSED]) if name in r17.BORROW else None
            if name in r17.drows.DROWS[:2] and 'FD-FxNLMS' not in chosen:
                continue
            if name == r17.drows.DROWS[2] and 'FDKF' not in chosen:
                continue
            chosen[name] = tune_one(name, *fixed[name], runner, donor, chosen, reproduction)
        except IncompleteCandidate:
            continue
    write_selection(chosen, reproduction, meta, len(chosen) == len(names))
    return chosen


def tune(path=DEFAULT_RECORDS, methods=None):
    verify_rules()
    reproduction = json.loads((OUT/'reproduction.json').read_text())
    if set(reproduction) != set(REPRODUCE) or not all(row['passed'] for row in reproduction.values()):
        raise ValueError('Rule 17d reproduction gate not satisfied')
    meta = r17.environment()
    fixed = r17.flags()
    names = (*REPRODUCE, *r17.L2, *r17.drows.DROWS[:3])
    requested = names if methods is None else methods
    if not requested or len(set(requested)) != len(requested) or any(name not in names for name in requested):
        raise ValueError(f'invalid --methods: {requested}; choose from {names}')
    path.parent.mkdir(parents=True, exist_ok=True)
    with get_context('spawn').Pool(2) as pool, path.open('a') as stream:
        runner = TuningRuns(pool, stream, read_records(path, summary=True))
        chosen = replay_summary(path, names, fixed, reproduction, meta) if methods is not None else {}
        donors = None
        for name in names:
            if name not in requested:
                continue
            if name in r17.BORROW and donors is None:
                donors = runner.run('donor', r17.PROPOSED, *fixed[r17.PROPOSED])
            chosen[name] = tune_one(name, *fixed[name], runner, donors if name in r17.BORROW else None,
                                    chosen, reproduction)
            replay_summary(path, names, fixed, reproduction, meta)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('reproduce','tune'), default='reproduce', nargs='?')
    parser.add_argument('--methods', help='comma-separated method names for the tune phase')
    parser.add_argument('--records', type=Path, default=DEFAULT_RECORDS, help='JSONL run output')
    args = parser.parse_args()
    if args.phase == 'reproduce':
        if args.methods is not None:
            parser.error('--methods requires the tune phase')
        reproduce(args.records)
    else:
        methods = tuple(name.strip() for name in args.methods.split(',')) if args.methods is not None else None
        tune(args.records, methods)
