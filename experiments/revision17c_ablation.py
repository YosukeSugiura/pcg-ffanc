"""Run one Rule 17c evaluation shard. SEED1 is exclusive."""
import argparse
import hashlib
import json
from pathlib import Path
import time

from revision17c_tune import OUT, RULE_HASH, powers, r17, run, setup


def selection():
    path = OUT / 'tune_summary.json'
    r17.committed(path)
    data = path.read_bytes()
    summary = json.loads(data)
    if summary['rule_sha256'] != RULE_HASH:
        raise ValueError('tuning rule mismatch')
    return summary['selected_gamma'], hashlib.sha256(data).hexdigest()


def cells(smoke=False):
    if smoke:
        return {'E-A': [('A', 'ar1', 'S2 src 30cm')]}
    return {name: r17.cells()[name] for name in ('E-A', 'E-SW')}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('seed0', type=int)
    parser.add_argument('seed1', type=int)
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    output = args.out.resolve()
    if args.smoke:
        if (args.seed0, args.seed1) != (1000, 1001) or output.parent != OUT / 'smoke':
            parser.error('smoke requires 1000 1001 and an output under results/r17c/smoke/')
    elif not (1000 <= args.seed0 < args.seed1 <= 1040):
        parser.error('expected 1000 <= SEED0 < SEED1 <= 1040')
    meta = setup()
    gamma, selection_sha = selection()
    r17.guard(args.seed0, evaluation=True)
    r17.clear_numba()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x') as stream:
        for seed in range(args.seed0, args.seed1):
            for name, group in cells(args.smoke).items():
                for cell in group:
                    start = time.monotonic()
                    cfg = r17.cfg_for(cell)
                    up = powers(cfg, seed, cell)
                    records = [run(cfg, up, cell, seed, g) for g in (None, gamma)]
                    row = dict(set=name, cell=cell, seed=seed, cpu=meta['cpu'], records=records,
                               gamma=gamma, rule_sha256=RULE_HASH, selection_sha256=selection_sha,
                               smoke=args.smoke, provenance=meta, wall_s=time.monotonic()-start)
                    stream.write(json.dumps(row, allow_nan=False) + '\n')
                    stream.flush()


if __name__ == '__main__':
    main()
