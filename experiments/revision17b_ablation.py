"""Rule 17b: two extra ablations of the proposed method (E-A and E-SW, seeds 1000-1039).
abl_no_shrink: lambda_j = 1 (nested LS toward the anchor, no shrinkage). abl_single_block: one block (J = 1).
The proposed method is run again in the same environment as the paired reference.
python experiments/revision17b_ablation.py OUT.jsonl SEED0 SEED1"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'experiments')]
import revision17_pipeline as r17

EXTRA = {'proposed': {}, 'abl_no_shrink': {'ns_no_shrink': True}, 'abl_single_block': {'ns_grid': ()}}


def main(out, s0, s1):
    meta = r17.environment(); r17.rules()
    kind, base = r17.flags(include_d=False)[r17.PROPOSED]
    cells = r17.cells()
    with open(out, 'a') as f:
        for seed in range(s0, s1):
            r17.guard(seed, evaluation=True)
            for name in ('E-A', 'E-SW'):
                for cell in cells[name]:
                    cfg = r17.cfg_for(cell)
                    up = np.asarray(r17.execute(cfg, seed, 'fixed_binwise', {'mu': 0.}, cell[2])['uncontrolled_power'], dtype='<f8')
                    recs = []
                    for row, st in EXTRA.items():
                        prm = dict(base); prm.update(st)
                        raw = r17.execute(cfg, seed, kind, prm, cell[2])
                        rec = r17.measure(raw, row, prm, cell, seed, up)
                        rec['detections'] = r17.previous.R.epcg_events(raw)
                        recs.append(rec)
                    f.write(json.dumps(dict(set=name, cell=list(cell), seed=seed, cpu=meta['cpu'], records=recs)) + '\n'); f.flush()


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
