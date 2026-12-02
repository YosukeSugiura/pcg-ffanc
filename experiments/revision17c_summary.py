"""Combine completed Rule 17c shards without executing simulations."""
import numpy as np

from revision17c_ablation import cells, selection
from revision17c_tune import OUT, RULE_HASH, r17

METHODS = ('proposed', 'abl_anchor_ridge')


def load(paths, expected, gamma, selection_sha):
    if not paths:
        raise FileNotFoundError('no results/r17c/eval_*.jsonl shards')
    runs = {}
    for path in paths:
        for row in r17.read_jsonl(path):
            seed = row['seed']
            key = row['set'], tuple(row['cell']), seed
            if (row['smoke'] or row['gamma'] != gamma or row['rule_sha256'] != RULE_HASH
                    or row['selection_sha256'] != selection_sha or seed not in range(1000, 1040)
                    or key[:2] not in expected or key in runs):
                raise ValueError(f'invalid or duplicate evaluation record: {path}: {key}')
            records = {rec['method']: rec for rec in row['records']}
            if len(row['records']) != len(METHODS) or set(records) != set(METHODS):
                raise ValueError(f'incomplete comparison: {path}: {key}')
            runs[key] = records
    if not runs:
        raise ValueError('empty evaluation shards')
    seeds = range(min(key[2] for key in runs), max(key[2] for key in runs) + 1)
    missing = {(name, cell, seed) for name, cell in expected for seed in seeds} - runs.keys()
    if missing:
        raise ValueError(f'{len(missing)} missing seed/cell pairs, first: {min(missing)}')
    return runs, seeds


def paired(d):
    i, j = np.triu_indices(len(d))
    return dict(hl=float(np.median((d[i]+d[j])/2)), median=float(np.median(d)),
                ci95=r17.previous.bootstrap_ci(d), proposed_better_gt_1db=float(np.mean(d < -1)),
                ablation_better_gt_1db=float(np.mean(d > 1)))


def summarize(runs, seeds, expected):
    by_cell = []
    for name, cell in sorted(expected):
        records = [runs[name, cell, seed] for seed in seeds]
        metrics = {}
        for metric in ('A1', 'A2'):
            d = np.array([r[METHODS[0]][metric]-r[METHODS[1]][metric] for r in records])
            metrics[metric] = paired(d)
        costs = {}
        for method in METHODS:
            group = [r[method] for r in records]
            costs[method] = dict(failures=sum(r['fail'] for r in group),
                                 flops_mean=float(np.mean([r['flops_mean'] for r in group])),
                                 flops_max=max(r['flops_max'] for r in group))
        by_cell.append(dict(set=name, cell=cell, metrics=metrics, costs=costs))
    aggregate = {}
    for name in sorted({name for name, _ in expected}):
        by_metric = {}
        for metric in ('A1', 'A2'):
            hl = np.array([c['metrics'][metric]['hl'] for c in by_cell
                           if c['set'] == name and not c['cell'][2].startswith('S8')])
            by_metric[metric] = dict(nonstationary=len(hl), hl_median=float(np.median(hl)),
                                     hl_min=float(hl.min()), hl_max=float(hl.max()),
                                     proposed_better_gt_1db=float(np.mean(hl < -1)),
                                     ablation_better_gt_1db=float(np.mean(hl > 1)))
        aggregate[name] = by_metric
    return dict(seeds=list(seeds), unrun_seeds=sorted(set(range(1000, 1040))-set(seeds)),
                aggregate=aggregate, per_condition=by_cell)


def main():
    gamma, selection_sha = selection()
    expected = {(name, tuple(cell)) for name, group in cells().items() for cell in group}
    paths = sorted(OUT.glob('eval_*.jsonl'))
    runs, seeds = load(paths, expected, gamma, selection_sha)
    result = summarize(runs, seeds, expected)
    r17.write_json(OUT/'summary.json', dict(result, gamma=gamma, selection_sha256=selection_sha,
                                          shards=[path.name for path in paths]))
    lines = ['# Rule 17c 固定リッジとの対比較', '',
             f'γ = {gamma:g}、seed {seeds.start}–{seeds.stop-1}。',
             '対差は提案法 − 固定リッジ。負の値は提案法の騒音低減が大きいことを示す。', '',
             '| セット | 条件 | 指標 | HL [dB] | 95% CI [dB] | 差 < −1 dB | 差 > +1 dB |',
             '|---|---|---|---:|---:|---:|---:|']
    for row in result['per_condition']:
        for metric, stats in row['metrics'].items():
            lo, hi = stats['ci95']
            condition = ' / '.join(row['cell'])
            lines.append(f"| {row['set']} | {condition} | {metric} | {stats['hl']:.3f} | "
                         f"[{lo:.3f}, {hi:.3f}] | {stats['proposed_better_gt_1db']:.1%} | "
                         f"{stats['ablation_better_gt_1db']:.1%} |")
    (OUT/'summary.md').write_text('\n'.join(lines)+'\n')


if __name__ == '__main__':
    main()
