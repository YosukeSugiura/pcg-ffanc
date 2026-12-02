"""Run a paired Rule 17e shard. SEED1 is exclusive."""
import argparse
from contextlib import nullcontext
import json
from pathlib import Path
import time

import numpy as np

from revision17c_tune import powers, r17

OUT = r17.ROOT/'results/r17e'
METHODS = ('proposed','abl_anchor_prev')
SETS = ('E-A','E-SW')
EXT_SETS = ('E-SP','E-B','E-C','E-MM','E-SE')


def rules(extension=False):
    r17.rules()
    for suffix in ('','_ADDENDUM'):
        path = r17.ROOT/f'docs/current/REVISION_RULE_17e{suffix}.md'
        seal = path.with_suffix('.md.sha256')
        r17.committed(path)
        r17.committed(seal)
        if r17.sha(path.read_bytes())!=seal.read_text().split()[0]:
            raise ValueError(f'rule hash mismatch: {path}')
    addendum = r17.sha(path.read_bytes())
    if not extension:
        return addendum
    path = r17.ROOT/'docs/current/REVISION_RULE_17e_EXT.md'
    seal = path.with_suffix('.md.sha256')
    r17.committed(path)
    r17.committed(seal)
    digest = r17.sha(path.read_bytes())
    if digest != seal.read_text().split()[0]:
        raise ValueError('Rule 17e extension hash mismatch')
    return addendum,digest


def cells(sets=SETS):
    layout = r17.cells()
    return {name:layout[name] for name in sets}


def run(cfg,up,cell,seed,name,kind,params):
    start = time.monotonic()
    with r17.Meter() as meter:
        raw = r17.execute(cfg,seed,kind,params,cell[2])
    rec = r17.measure(raw,name,params,cell,seed,up)
    adaptation = np.asarray([row['total'] for row in meter.rows])
    if not len(adaptation) or len(adaptation)!=len(rec['tp']) or not np.isfinite(adaptation).all():
        raise ValueError(f'invalid FLOP ledger: {name}/{cell}/{seed}')
    flops = adaptation+r17.common_fft(cfg,len(adaptation))
    return dict(rec,detections=r17.previous.R.epcg_events(raw),
                flops_mean=float(flops.mean()),flops_max=float(flops.max()),
                adaptation_mean=float(adaptation.mean()),adaptation_max=float(adaptation.max()),
                wall_s=time.monotonic()-start)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('seed0',type=int)
    parser.add_argument('seed1',type=int)
    parser.add_argument('--set',choices=EXT_SETS)
    parser.add_argument('--part',type=int,choices=range(8))
    parser.add_argument('--preflight',action='store_true')
    args = parser.parse_args()
    if not 1000<=args.seed0<args.seed1<=1040:
        parser.error('expected 1000 <= SEED0 < SEED1 <= 1040')
    extension = args.set is not None
    if (args.part is not None or args.preflight) and not extension:
        parser.error('--part and --preflight require --set')
    if args.preflight and args.part is not None:
        parser.error('--preflight uses seed 1000')
    start = time.monotonic()
    seals = rules(extension)
    meta = r17.environment()
    r17.guard(args.seed0,evaluation=True)
    kind, base = r17.flags(include_d=False)[r17.PROPOSED]
    settings = (base,dict(base,anchor_prev=True))
    layout = cells((args.set,)) if extension else cells()
    if args.preflight:
        from revision17e_ext_check import preflight
        return preflight(args.set,layout[args.set],args.out,kind,base,meta,seals)
    if extension:
        from revision17e_ext_check import measured
        if args.part is not None and (args.seed0,args.seed1)!=(1000,1040):
            parser.error('--part requires seed bounds 1000 1040')
    else:
        measured = lambda name,seed: nullcontext()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    partial = args.out.with_suffix('.partial') if extension else args.out
    if args.out.exists():
        raise FileExistsError(args.out)
    with partial.open('x') as stream:
        for seed in range(args.seed0,args.seed1):
            if args.part is not None and seed%8!=args.part:
                continue
            for name,group in layout.items():
                with measured(name,seed):
                    for cell in group:
                        cfg = r17.cfg_for(cell)
                        up = powers(cfg,seed,cell)
                        records = [run(cfg,up,cell,seed,method,kind,prm)
                                   for method,prm in zip(METHODS,settings,strict=True)]
                        row = dict(set=name,cell=cell,seed=seed,records=records,provenance=meta)
                        if extension:
                            row.update(rule17e_addendum_sha256=seals[0],rule17e_ext_sha256=seals[1])
                        else:
                            row['rule17e_addendum_sha256']=seals
                        stream.write(json.dumps(row,allow_nan=False)+'\n')
                        stream.flush()
    if extension:
        partial.rename(args.out)
    print(f'{args.out}: {time.monotonic()-start:.3f} s',flush=True)


if __name__=='__main__':
    main()
