"""Reconvergence time T_r of the ablation variants (Rule 17b/17c records), no new simulation.

T_r is computed by the main-summary pipeline (revision17_summary.time_records, Tr_common), so the
definition is exactly the one of results/r17/summary.json. Common target per run: the higher pre-change
attenuation of the two restart baselines (RLS + det, SFTF-H + det) taken from the main shards at the same
set, cell and seed. Ablation variants are evaluated against that same target.

Room A abrupt-change conditions: the cells of E-A and E-SW for which time_records is defined
(S8 stationary, S5 and R3 continuous moves are excluded by the pipeline).
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'experiments'), str(ROOT / 'src')]
import revision17_pipeline as r17  # noqa: E402
import revision17_summary as s17  # noqa: E402

ROOM_A = ('E-A', 'E-SW')
RESTART = ('RLS + det', 'SFTF-H + det')
ABLATION_FILES = {
    'r17b': ['results/r17b/abl_a.jsonl', 'results/r17b/abl_b.jsonl'],
    'r17c': ['results/r17c/eval_1000_1019.jsonl', 'results/r17c/eval_1020_1039.jsonl'],
}
VARIANTS = [('r17b', 'proposed'), ('r17b', 'abl_no_shrink'), ('r17b', 'abl_single_block'),
            ('r17c', 'proposed'), ('r17c', 'abl_anchor_ridge')]
BASELINES = ('proposed', 'RLS + det', 'SFTF-H + det', 'RLS', 'FD-FxNLMS')
METRIC = 'Tr_common'


def read(path):
    return [json.loads(line) for line in (ROOT / path).read_text().splitlines() if line.strip()]


def key_of(row):
    return row['set'], tuple(row['cell']), row['seed']


def seconds_stats(values):
    """Per-cell quartiles as in revision17_summary.summarize (np.quantile, linear)."""
    return np.quantile(values, [.25, .5, .75]).tolist()


def room_stats(per_cell):
    """per_cell: {(set, cell): list of run dicts with seconds and unrecovered}."""
    cell_medians, unrec, pooled, cells = [], 0, [], {}
    for (name, cell), runs in sorted(per_cell.items()):
        sec = [r['seconds'] for r in runs]
        q = seconds_stats(sec)
        cell_medians.append(q[1])
        unrec += sum(r['unrecovered'] for r in runs)
        pooled.extend(sec)
        cells[f'{name} {cell[2]}'] = dict(n=len(runs), unrecovered=sum(r['unrecovered'] for r in runs), quartiles=q)
    p25, p50, p75 = np.quantile(pooled, [.25, .5, .75]).tolist()
    return dict(conditions=len(per_cell), runs=len(pooled), median_of_cell_medians=float(np.median(cell_medians)),
                unrecovered=unrec, pooled_quartiles=[p25, p50, p75], pooled_iqr=p75 - p25, cells=cells)


def main_tr(entry):
    """time_records for a main-shard entry; None when the pipeline does not define it."""
    return s17.time_records(entry)


def main_check(main_entries):
    """Recompute recovery stats of the main shards and compare to results/r17/summary.json."""
    summary = json.loads((r17.OUT / 'summary.json').read_text())
    expected = {(x['set'], tuple(x['cell']), x['method'], x['metric']): x for x in summary['recovery']}
    groups = defaultdict(list)
    for e in main_entries:
        if e['set'] in ROOM_A:
            groups[e['set'], tuple(e['cell'])].append(e)
    checked = mismatched = 0
    for (name, cell), runs in groups.items():
        per = defaultdict(list)
        for e in sorted(runs, key=lambda r: r['seed']):
            t = main_tr(e)
            if t is None:
                continue
            for m, d in t.items():
                for metric in ('Tr_common', 'Tr_own', 'Tr_sensitivity'):
                    if d[metric] is not None:
                        per[m, metric].append(d[metric])
        for (m, metric), table in per.items():
            ref = expected.get((name, cell, m, metric))
            if ref is None:
                mismatched += 1
                continue
            got = seconds_stats([x['seconds'] for x in table])
            ok = (len(table) == ref['n'] and sum(x['unrecovered'] for x in table) == ref['unrecovered']
                  and np.allclose(got, ref['quantiles'], rtol=0, atol=1e-9))
            checked += 1
            mismatched += not ok
    proposed_checked = sum(1 for k in expected if k[0] in ROOM_A and k[2] == 'proposed' and k[3] == METRIC)
    return dict(cells_checked=checked, mismatches=mismatched,
                proposed_Tr_common_cells_in_summary_room_A=proposed_checked)


def main():
    main_entries, _ = s17.intake('status', status_only=True)
    index = {key_of(e): e for e in main_entries}
    main_check_result = main_check(main_entries)
    if main_check_result['mismatches']:
        raise SystemExit(f'validation failed: {main_check_result}')

    # Validation of the ablation copies of 'proposed' against the main shards.
    rows_by_file = {}
    for tag, paths in ABLATION_FILES.items():
        rows = [row for p in paths for row in read(p)]
        keys = [key_of(r) for r in rows]
        if len(keys) != len(set(keys)):
            raise ValueError(f'duplicate ablation rows in {tag}')
        rows_by_file[tag] = {key_of(r): r for r in rows}
    cells = {k[:2] for k in rows_by_file['r17b']}
    seeds = range(1000, 1040)
    for tag in rows_by_file:
        for name, cell in cells:
            for seed in seeds:
                if (name, cell, seed) not in rows_by_file[tag]:
                    raise ValueError(f'missing ablation run {tag} {name} {cell} {seed}')
    max_diff = 0.
    for key, row in rows_by_file['r17b'].items():
        main_prop = next(r for r in index[key]['records'] if r['method'] == 'proposed')
        b17 = next(r for r in row['records'] if r['method'] == 'proposed')
        if main_prop['fail'] != b17['fail'] or len(main_prop['tp']) != len(b17['tp']):
            max_diff = float('inf')
            break
        a = np.array([np.nan if x is None else x for x in main_prop['tp']], float)
        b = np.array([np.nan if x is None else x for x in b17['tp']], float)
        max_diff = max(max_diff, float(np.nanmax(np.abs(a - b))) if a.size else 0.)
    ablation_check = dict(proposed_r17b_vs_main_max_abs_tp_diff=max_diff)

    results = {}
    for tag, method in VARIANTS:
        per_cell = defaultdict(list)
        for key, row in rows_by_file[tag].items():
            name, cell, seed = key
            if name not in ROOM_A:
                continue
            main = index[key]
            rec = next(r for r in row['records'] if r['method'] == method)
            synth = dict(set=name, cell=cell, seed=seed,
                         records=[r for r in main['records'] if r['method'] in RESTART] + [rec])
            t = main_tr(synth)
            if t is None:
                continue
            if t[method][METRIC] is not None:
                per_cell[name, cell].append(t[method][METRIC])
        results[f'{tag} {method}'] = room_stats(per_cell)

    # Baselines from the main shards, same statistic, plus IQR of the four named methods.
    main_per = {m: defaultdict(list) for m in BASELINES}
    for e in main_entries:
        if e['set'] not in ROOM_A:
            continue
        t = main_tr(e)
        if t is None:
            continue
        for m in BASELINES:
            if t[m][METRIC] is not None:
                main_per[m][e['set'], tuple(e['cell'])].append(t[m][METRIC])
    for m in BASELINES:
        results[f'main {m}'] = room_stats(main_per[m])

    out = dict(
        definition='revision17_summary.time_records Tr_common (common target: higher pre-change attenuation of RLS + det and SFTF-H + det, same run, main shards); Room A abrupt conditions = E-A and E-SW cells with time_records defined',
        validation=dict(main_shard_recompute=main_check_result, ablation_proposed_vs_main=ablation_check),
        room_A=results,
    )
    r17.write_json(ROOT / 'results/r17_extra/ablation_tr.json', out)
    for k, v in results.items():
        print(f"{k:32s} med={v['median_of_cell_medians']:.3f} unrec={v['unrecovered']:4d} "
              f"runs={v['runs']} IQR={v['pooled_iqr']:.3f} cond={v['conditions']}")
    print(json.dumps(out['validation'], indent=1))


if __name__ == '__main__':
    main()
