"""Synthetic checks for the pre-registered Rule 17 decisions."""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'experiments'))
import revision17_summary as s


def test_rule17_family_scope_and_mixed():
    rows = [
        dict(set='E-A', cell=('A','ar1','S2'), scope='under_20',
             layer='FD', method='FD-FxNLMS', metric='A1', median=-1., p=.01),
        dict(set='E-A', cell=('A','ar1','S2'), scope='under_20',
             layer='FD', method='FD-FxNLMS', metric='A2', median=.5, p=.02),
        dict(set='E-A', cell=('A','ar1','S2'), scope='under_20',
             layer='RLS', method='RLS', metric='A1', median=-1., p=.04),
        dict(set='E-A', cell=('A','ar1','S2'), scope='under_20',
             layer='RLS', method='RLS', metric='A2', median=-.49, p=.01),
    ]
    adjusted = s.apply_holm(rows)
    assert [r['label'] for r in adjusted] == ['better','worse','better','no decision']
    assert {r['family_size'] for r in adjusted} == {2}
    assert {r['family_size'] for r in s.apply_holm(rows, combine=True)} == {4}
    counts, worse = s.report_counts(adjusted)
    assert next(r for r in counts if r['layer']=='FD' and r['metric']=='A1+A2')['counts']['mixed'] == 1
    assert [r['metric'] for r in worse] == ['A2']


def test_rule17_recovery_uses_first_hop_of_streak_and_correct_sign():
    tp = np.ones(312)
    up = np.full(312, 10.)
    tp[63:70] = 10.
    nr, pre = s.nr_trace(dict(tp=tp, up=up, fail=0))
    assert pre == 10.
    assert s.recovery(nr, pre, False) == dict(seconds=.160, unrecovered=False)
    assert s.recovery(nr, pre, True) == dict(seconds=3.968, unrecovered=True)


def test_rule17_common_baseline_excludes_two_failed_l2_rows():
    rows = [dict(method=m, tp=[1.]*312, up=[10.]*312, fail=int(m in s.r17.L2))
            for m in (s.r17.PROPOSED, *s.r17.L2)]
    result = s.time_records(dict(set='E-A', cell=('A','ar1','S2'), records=rows))
    assert result[s.r17.PROPOSED]['Tr_common'] is None
    assert result[s.r17.PROPOSED]['Tr_own'] == dict(seconds=0., unrecovered=False)
    assert s.paired_description([])['n'] == 0
    assert s.paired_description([-.5]*4)['ci95'] == [-.5,-.5]


def test_rule17a_shard_names():
    assert s.shard_of(Path('parity-1.jsonl')) == (1, 2)
    assert s.shard_of(Path('part-3-of-8.jsonl')) == (3, 8)
    for bad in ('part-8-of-8.jsonl', 'part-1-of-3.jsonl', 'x.jsonl'):
        try:
            s.shard_of(Path(bad))
        except ValueError:
            continue
        raise AssertionError(bad)
