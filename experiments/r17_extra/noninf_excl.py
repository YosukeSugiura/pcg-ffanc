"""Task A: non-inferiority counts with and without all-failed conditions (reads results/r17/summary.json only)."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
S = json.loads((ROOT / 'results/r17/summary.json').read_text())
L2 = ('RLS + det', 'SFTF-H + det')
LIMIT = {'A1': 1.0, 'A2': 0.5}
runs = {(f['set'], tuple(f['cell'])): f['counts'] for f in S['failures']}
detect_runs = {(d['set'], tuple(d['cell'])): d['runs'] for d in S['detections']}
PROP = 'proposed'


def key(row):
    return row['set'], tuple(row['cell'])


def rows():
    for r in S['comparisons']:
        if r['method'] in L2 and r['metric'] in LIMIT:
            yield r


def ok(r):
    return r['ci95'][1] < LIMIT[r['metric']]


def tally(cond_filter):
    c = Counter()
    members = []
    for r in rows():
        if not cond_filter(key(r)):
            continue
        c['n_' + r['metric']] += 1
        c['ok_' + r['metric']] += ok(r)
        c['n'] += 1
        c['ok'] += ok(r)
        if not ok(r):
            members.append(dict(set=r['set'], cell=r['cell'], method=r['method'], metric=r['metric'],
                                median=r['median'], ci95=r['ci95']))
    return dict(total=f"{c['ok']}/{c['n']}", A1=f"{c['ok_A1']}/{c['n_A1']}", A2=f"{c['ok_A2']}/{c['n_A2']}",
                not_within_margin=members)


cells = sorted(runs)
nrun = dict(detect_runs)  # runs per condition (detections table)
prop_all = [k for k in cells if runs[k][PROP] == nrun[k]]
both_all = [k for k in cells if runs[k][PROP] == nrun[k] and all(runs[k][b] == nrun[k] for b in L2)]
baseline_all_only = [k for k in cells if all(runs[k][b] == nrun[k] for b in L2)]

out = dict(
    source='results/r17/summary.json (margin rule: 95% bootstrap CI upper bound < 1 dB for A1, < 0.5 dB for A2; the summary code is reproduced exactly, see README)',
    baselines=list(L2),
    all_conditions=tally(lambda k: True),
    variant1_excluding_proposed_all_failed=dict(excluded=[dict(set=k[0], cell=list(k[1]), runs=nrun[k],
                                                  failures=runs[k]) for k in prop_all],
                                                **tally(lambda k: k not in prop_all)),
    variant2_excluding_proposed_and_baseline_all_failed=dict(excluded=[dict(set=k[0], cell=list(k[1]), runs=nrun[k],
                                                  failures=runs[k]) for k in both_all],
                                                **tally(lambda k: k not in both_all)),
    conditions_where_both_baselines_all_failed=[dict(set=k[0], cell=list(k[1]), runs=nrun[k], failures=runs[k])
                                                for k in baseline_all_only],
)
out['variant2_excluding_proposed_and_baseline_all_failed']['note'] = (
    'empty: no condition has every run failed for both RLS + det and SFTF-H + det; the all-failed condition has 35/40 for each')
dst = ROOT / 'results/r17_extra/noninf_excl.json'
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n')
print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk != 'excluded'}) for k, v in out.items()}, indent=1, ensure_ascii=False)[:3000])
