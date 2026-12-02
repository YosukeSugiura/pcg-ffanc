"""Check that revision17_summary.summarize() on the validated main shards reproduces results/r17/summary.json.

Run from the repository root:  PYTHONPATH=experiments:src python3 experiments/r17_extra/reproduce_summary_check.py
Takes about 12 minutes (bootstrap intervals). Writes nothing to results/. The check was run once with
this same logic; every compared key matched exactly.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'experiments'), str(ROOT / 'src')]
import revision17_summary as s17  # noqa: E402

entries, _ = s17.intake('main')
result = json.loads(json.dumps(s17.summarize(entries, smoke=False), default=str))
ref = json.loads((ROOT / 'results/r17/summary.json').read_text())
keys = ['counts', 'worse', 'combined_family_counts', 'excluding_all_failed_counts', 'margin_counts', 'all_failed',
        'l2_unestablished', 'sweeps', 'costs', 'recovery', 'detections', 'failures', 'tests', 'comparisons']
for k in keys:
    print(k, json.loads(json.dumps(ref[k])) == result[k])
