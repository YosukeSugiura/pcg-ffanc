"""Reconvergence time T_r of all ablation variants of Room A, under two common-target definitions.

No new simulation. T_r is computed only through ablation_tr (which reuses revision17_summary.time_records,
room_stats, read, key_of and the main-shard validation) so the definition is the one of ablation_tr.py.

Variants:
  - ablation_tr.VARIANTS: proposed, abl_no_shrink, abl_single_block (results/r17b), proposed and
    abl_anchor_ridge (results/r17c).
  - abl_* methods stored in the main Rule 17 shards (results/r17/shards): abl_old_apcg, abl_tailgain,
    abl_restart, abl_no_detector.
  - abl_anchor_ridge_full (origin/r17d-out/full-ridge, results/r17d/full_ridge/eval_1000_1039.jsonl).

Common target per run (same definition for every variant):
  (a) the higher pre-change attenuation of RLS + det and SFTF-H + det from the main shards (old Rule 17 restarts);
  (b) the same two restart baselines from the Rule 17d re-evaluation (origin/r17d/eval-results,
      results/r17d/eval/<set>/part*.jsonl), matched by set, cell and seed.
The full-tap ridge has no main-shard entry, so it is reported under (b) only.
"""
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ablation_tr as A  # noqa: E402  (also sets up sys.path for revision17_*)

ROOM_A = A.ROOM_A
RESTART = A.RESTART
REF_R17D_EVAL = 'origin/r17d/eval-results'
REF_FULL_RIDGE = 'origin/r17d-out/full-ridge'
FULL_RIDGE_FILE = 'results/r17d/full_ridge/eval_1000_1039.jsonl'
FULL_RIDGE_METHOD = 'abl_anchor_ridge_full'
MAIN_ABL = tuple(A.s17.r17.ABL)
N_CONDITIONS, N_SEEDS = 17, 40
N_RUNS = N_CONDITIONS * N_SEEDS


def git(*args):
    return subprocess.check_output(['git', '-C', str(A.ROOT), *args])


def git_jsonl(ref, path):
    return [json.loads(line) for line in git('show', f'{ref}:{path}').decode().splitlines() if line.strip()]


def restart_r17d():
    """{key: [RLS + det record, SFTF-H + det record]} from the Rule 17d re-evaluation, Room A only."""
    paths = git('ls-tree', '-r', '--name-only', REF_R17D_EVAL, 'results/r17d/eval/').decode().split()
    out = defaultdict(dict)
    for path in sorted(p for p in paths if p.endswith('.jsonl')):
        for entry in git_jsonl(REF_R17D_EVAL, path):
            if entry['set'] not in ROOM_A or entry.get('smoke'):
                continue
            key = A.key_of(entry)
            for rec in entry['records']:
                if rec['method'] in RESTART:
                    if rec['method'] in out[key]:
                        raise ValueError(f'duplicate r17d restart record {key} {rec["method"]}')
                    out[key][rec['method']] = rec
    restart = {}
    for key, recs in out.items():
        if set(recs) != set(RESTART):
            raise ValueError(f'incomplete r17d restart pair for {key}')
        restart[key] = [recs[m] for m in RESTART]
    return restart


def full_ridge_records():
    rows = git_jsonl(REF_FULL_RIDGE, FULL_RIDGE_FILE)
    out = {}
    for entry in rows:
        if entry['set'] not in ROOM_A:
            continue
        key = A.key_of(entry)
        rec = next(r for r in entry['records'] if r['method'] == FULL_RIDGE_METHOD)
        if key in out:
            raise ValueError(f'duplicate full-ridge run {key}')
        out[key] = rec
    return out


def tr_stats(runs, method):
    """runs: iterable of (key, restart records, variant record). Same statistic as ablation_tr.main()."""
    per_cell = defaultdict(list)
    for (name, cell, seed), restart, rec in runs:
        synth = dict(set=name, cell=cell, seed=seed, records=list(restart) + [rec])
        t = A.main_tr(synth)
        if t is None:
            continue
        if t[method][A.METRIC] is not None:
            per_cell[name, cell].append(t[method][A.METRIC])
    return A.room_stats(per_cell)


def abrupt(key):
    """Cells that time_records defines (E-SP and S8/S5/R3 are excluded by the pipeline)."""
    name, cell, _ = key
    return name != 'E-SP' and not cell[2].startswith(('S8', 'S5', 'R3'))


def check_coverage(keys, label):
    keys = [k for k in keys if abrupt(k)]
    cells = {k[:2] for k in keys}
    if len(cells) != N_CONDITIONS or len(keys) != N_RUNS:
        raise ValueError(f'{label}: {len(cells)} conditions, {len(keys)} runs')


def summarise(stats):
    return dict(median=stats['median_of_cell_medians'], unrecovered=stats['unrecovered'],
                runs=stats['runs'], conditions=stats['conditions'], pooled_iqr=stats['pooled_iqr'],
                pooled_quartiles=stats['pooled_quartiles'])


def main():
    main_entries, _ = A.s17.intake('status', status_only=True)
    main_check = A.main_check(main_entries)
    if main_check['mismatches']:
        raise SystemExit(f'validation failed (main shards): {main_check}')
    index = {A.key_of(e): e for e in main_entries if e['set'] in ROOM_A}
    keys_main = sorted(index)
    check_coverage(keys_main, 'main shards')

    r17d = restart_r17d()
    check_coverage(sorted(r17d), 'r17d restart')
    ridge = full_ridge_records()
    check_coverage(sorted(ridge), 'full-ridge')

    # Ablation files (r17b, r17c): same loading as ablation_tr.main().
    rows_by_file = {}
    for tag, paths in A.ABLATION_FILES.items():
        rows = [row for p in paths for row in A.read(p)]
        rows_by_file[tag] = {A.key_of(r): r for r in rows}
        check_coverage(sorted(rows_by_file[tag]), tag)

    variants = {}  # name -> {'a': stats or None, 'b': stats}

    # (1) ablation_tr variants.
    for tag, method in A.VARIANTS:
        name = f'{tag} {method}'
        rows = rows_by_file[tag]
        runs_a = [(k, [r for r in index[k]['records'] if r['method'] in RESTART],
                   next(r for r in row['records'] if r['method'] == method))
                  for k, row in sorted(rows.items())]
        runs_b = [(k, r17d[k], next(r for r in row['records'] if r['method'] == method))
                  for k, row in sorted(rows.items())]
        variants[name] = dict(a=tr_stats(runs_a, method), b=tr_stats(runs_b, method))

    # (2) abl_* variants stored in the main shards.
    for method in MAIN_ABL:
        runs_a, runs_b = [], []
        for k in keys_main:
            rec = [r for r in index[k]['records'] if r['method'] == method]
            if len(rec) != 1:
                raise ValueError(f'{method} missing or duplicated for {k}')
            runs_a.append((k, [r for r in index[k]['records'] if r['method'] in RESTART], rec[0]))
            runs_b.append((k, r17d[k], rec[0]))
        variants[f'main {method}'] = dict(a=tr_stats(runs_a, method), b=tr_stats(runs_b, method))

    # (3) full-tap ridge, Rule 17d records only.
    variants[f'r17d {FULL_RIDGE_METHOD}'] = dict(
        a=None, b=tr_stats([(k, r17d[k], ridge[k]) for k in sorted(ridge)], FULL_RIDGE_METHOD))

    # Validation: (a) of the ablation_tr variants must reproduce results/r17_extra/ablation_tr.json.
    stored = json.loads((A.ROOT / 'results/r17_extra/ablation_tr.json').read_text())['room_A']
    mismatch = []
    for tag, method in A.VARIANTS:
        name = f'{tag} {method}'
        old = stored[name]
        new = variants[name]['a']
        same = (old['median_of_cell_medians'] == new['median_of_cell_medians']
                and old['unrecovered'] == new['unrecovered'] and old['runs'] == new['runs']
                and abs(old['pooled_iqr'] - new['pooled_iqr']) < 1e-12)
        if not same:
            mismatch.append(name)
    proposed = variants['r17b proposed']['a']
    if mismatch or proposed['median_of_cell_medians'] != 0.08 or proposed['unrecovered'] != 7:
        raise SystemExit(f'validation failed: proposed={summarise(proposed)} mismatch={mismatch}')

    out = dict(
        definition=('T_r = revision17_summary.time_records Tr_common (ablation_tr.py); target per run = higher '
                    'pre-change attenuation of RLS + det and SFTF-H + det. (a) restart records from main shards; '
                    '(b) restart records from origin/r17d/eval-results (Rule 17d) matched by set, cell, seed. '
                    'Room A = E-A and E-SW abrupt cells (17 conditions x 40 seeds = 680 runs).'),
        sources=dict(main_shards='results/r17/shards', r17b=A.ABLATION_FILES['r17b'],
                     r17c=A.ABLATION_FILES['r17c'], r17d_restart=REF_R17D_EVAL,
                     full_ridge=f'{REF_FULL_RIDGE}:{FULL_RIDGE_FILE}'),
        validation=dict(main_shard_recompute=main_check,
                        ablation_tr_json_reproduced_under_a=[f'{t} {m}' for t, m in A.VARIANTS],  # all matched, else SystemExit
                        proposed_a=summarise(proposed)),
        variants=variants,
    )
    out['headline'] = {name: {t: (None if d[t] is None else summarise(d[t])) for t in ('a', 'b')}
                       for name, d in variants.items()}
    A.s17.r17.write_json(A.ROOT / 'results/r17_extra/ablation_tr_all.json', out)

    print(f"{'variant':36s} {'med(a)':>7s} {'med(b)':>7s} {'unrec(a)':>8s} {'unrec(b)':>8s} "
          f"{'runs(a)':>7s} {'runs(b)':>7s} {'IQR(a)':>7s} {'IQR(b)':>7s}")
    for name, h in out['headline'].items():
        a, b = h['a'], h['b']
        f = lambda x, key, fmt: '-' if x is None else format(x[key], fmt)  # noqa: E731
        print(f"{name:36s} {f(a,'median','.3f'):>7s} {f(b,'median','.3f'):>7s} "
              f"{f(a,'unrecovered','d'):>8s} {f(b,'unrecovered','d'):>8s} "
              f"{f(a,'runs','d'):>7s} {f(b,'runs','d'):>7s} "
              f"{f(a,'pooled_iqr','.3f'):>7s} {f(b,'pooled_iqr','.3f'):>7s}")


if __name__ == '__main__':
    main()
