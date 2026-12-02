"""Rule 17d inputs and opt-in shard execution."""
import json
import os
from multiprocessing import get_context

import numpy as np

import revision17_pipeline as r17

ROOT = r17.ROOT / 'results/r17d'
SETTINGS = ROOT/'tune/selected.json'
ORACLE_METHODS = (r17.PROPOSED, *r17.L2, *r17.drows.DROWS[:2])
ORACLE_EVENT = [[8064, 8000]]


def settings(path):
    r17.committed(path)
    contents = json.loads(path.read_text())
    fixed = r17.flags()
    names = set(r17.FD+r17.RLS+r17.L2)
    if {k for k in contents if not k.startswith('_')} != names:
        raise ValueError('expected exactly twelve comparison settings')
    changed = set()
    for name in names:
        kind, old = fixed[name]
        item = contents[name]
        new = {k:v for k,v in (old | item['set']).items() if k not in item['unset']}
        if new != old:
            changed.add(name)
        fixed[name] = kind, new
    if changed != set(contents['_changed_methods']):
        raise ValueError('changed methods do not match the settings')
    return fixed, changed


def oracle_cells():
    return {name:[c for c in group if c[2] == 'S2 src 30cm' or
                  (name != 'E-A' and c[2] == 'R2 rig 30cm')]
            for name,group in r17.cells().items() if name in ('E-A','E-B','E-C')}


def load_donors(root, sets):
    from revision17_summary import shard_of
    index = {}
    for name in sets:
        for path in sorted((root/name).glob('*.jsonl')):
            meta = json.loads(path.with_suffix('.provenance.json').read_text())
            if (meta['set'] != name or meta['rule_sha256'] != r17.RULE_HASH or
                    meta['calibration_sha256'] != r17.sha(r17.CALIBRATION.read_bytes()) or
                    meta['cpu_check']['rows'] != 40 or meta['cpu_check']['max_delta_db'] > .01 or
                    meta['threads']['PRA_NUM_THREADS'] != '2'):
                raise ValueError(f'invalid old provenance: {path}')
            part, count = shard_of(path)
            expected = {(name,c,s) for c in r17.cells()[name] for s in r17.SEEDS if s % count == part}
            rows = r17.read_jsonl(path)
            actual = {(r['set'],tuple(r['cell']),r['seed']) for r in rows}
            if actual != expected or len(rows) != len(actual) or actual & index.keys():
                raise ValueError(f'missing, duplicate or mismatched old records: {path}')
            for row in rows:
                if tuple(rec['method'] for rec in row['records']) != r17.methods(name):
                    raise ValueError(f'mismatched old methods: {path}')
                index[name,tuple(row['cell']),row['seed']] = row
    return index


def configure_run(variant, fixed, cfg, up):
    old = {rec['method']:rec for rec in variant['donor']['records']}
    proposed = old[r17.PROPOSED]
    if proposed['prm'] != fixed[r17.PROPOSED][1]:
        raise ValueError('old proposal parameters do not match')
    # The reference only depends on the input signal. Cross-CPU FFT rounding
    # permits the explicitly checked numerical tolerance, not arbitrary input.
    reference = np.asarray(proposed['up'])
    if not len(reference) or not np.allclose(up[:len(reference)], reference, rtol=1e-11, atol=0):
        raise ValueError('old donor reference signal does not match')
    fixed.update(variant['fixed'])
    if variant['oracle']:
        if (cfg['sample_rate'],cfg['hop_length']) != (8000,128):
            raise ValueError('unexpected oracle sampling grid')
        kind, prm = fixed[r17.PROPOSED]
        fixed[r17.PROPOSED] = kind, dict(prm, detect=False, oracle_event=ORACLE_EVENT[0])
        return ORACLE_EVENT, [0.]*len(up)
    events = proposed['detections']
    hop = cfg['hop_length']
    if (len({stop for stop,_ in events}) != len(events) or
            any(stop % hop or not 0 <= tau < stop <= len(up)*hop for stop,tau in events)):
        raise ValueError('invalid old detections')
    if not set(variant['methods']) & set(r17.BORROW):
        return events, []
    # Remove each unchanged controller's modeled cost from its saved combined
    # cost. Independent borrowing rows must recover the same detector prefix.
    detector = np.array([],dtype=float)
    for name in r17.BORROW:
        rec = old[name]
        bare, reason = r17.baseline(rec,cfg,events)
        saved = np.asarray(rec['adaptation_flops'])
        if reason != 'borrowed detector ledger missing' or bare is None or saved.shape != bare.shape:
            raise ValueError(f'invalid stored FLOP ledger: {name}')
        candidate = saved-bare
        n = min(len(detector),len(candidate))
        if (not np.isfinite(candidate).all() or np.any(candidate < 0) or
                not np.array_equal(detector[:n],candidate[:n])):
            raise ValueError(f'inconsistent recovered detector FLOPs: {name}')
        if len(candidate) > len(detector):
            detector = candidate
    if len(detector) < len(proposed['tp']):
        raise ValueError('old rows do not cover the detector FLOP trace')
    return events, detector.tolist()


def run_job(args, parser, meta):
    if not all((args.methods,args.settings,args.donor_shards,args.output)):
        parser.error('Rule 17d requires --methods, --settings, --donor-shards and --output together')
    fixed, changed = settings(args.settings.resolve())
    names = tuple(x.strip() for x in args.methods.split(','))
    allowed = set(ORACLE_METHODS) if args.oracle else changed
    if args.r17d_smoke and not args.oracle:
        allowed = allowed | {r17.PROPOSED}
    if len(set(names)) != len(names) or not names or not set(names) <= allowed:
        parser.error(f'invalid Rule 17d methods, expected members of {sorted(allowed)}')
    if args.oracle and set(names) not in (allowed, {r17.PROPOSED}):
        parser.error('oracle requires all five methods or proposed only')
    if args.r17d_smoke:
        if args.mode != 'smoke' or args.set != 'E-A':
            parser.error('Rule 17d smoke requires smoke E-A')
        layout = {'E-A':[('A','ar1','S2 src 30cm')]}
        seeds = [1000]
        if not args.output.resolve().is_relative_to(ROOT/'smoke'):
            parser.error('smoke output must be under results/r17d/smoke')
    else:
        if (args.mode != 'shard' or not args.authorize_main_evaluation or args.shards != 8 or
                args.part not in range(8) or args.parity is not None):
            parser.error('Rule 17d shards require --shards 8 --part K and explicit authorization')
        layout = oracle_cells() if args.oracle else r17.cells()
        if args.set != 'all' or not args.oracle:
            if args.set not in layout:
                parser.error('invalid Rule 17d set')
            layout = {args.set:layout[args.set]}
        seeds = [seed for seed in r17.SEEDS if seed % 8 == args.part]
    r17.guard(seeds[0],evaluation=True)
    index = load_donors(args.donor_shards,layout)
    keys = [(name,cell,seed) for name,group in layout.items() for seed in seeds for cell in group]
    if not set(keys) <= index.keys():
        raise ValueError('old donor shards do not cover the requested runs')
    if args.plan:
        print(json.dumps(dict(sets=list(layout),seeds=seeds,cases=len(keys),methods=names)))
        return
    if not args.r17d_smoke:
        r17.committed(r17.CPU_REFERENCE)
        r17.clear_numba()
        meta = dict(meta,cpu_check=r17.c4_check())
    result = args.output
    partial = result.with_suffix('.partial')
    if result.exists():
        raise FileExistsError(result)
    result.parent.mkdir(parents=True,exist_ok=True)
    def tasks():
        for name,cell,seed in keys:
            variant = dict(fixed=fixed,methods=names,oracle=args.oracle,donor=index[name,cell,seed])
            yield name,cell,seed,variant

    digest = r17.sha(args.settings.read_bytes())
    workers = int(os.environ.get('R17D_WORKERS', '2'))
    if workers not in (1,2):
        raise ValueError('R17D_WORKERS must be 1 or 2')
    with partial.open('x') as stream:
        if args.r17d_smoke or workers == 1:
            write_rows(stream,map(evaluate,tasks()),meta,digest,args.oracle,args.r17d_smoke)
        else:
            with get_context('spawn').Pool(2) as pool:
                write_rows(stream,pool.imap(evaluate,tasks()),meta,digest,args.oracle,False)
    partial.rename(result)


def evaluate(task):
    name,cell,seed,variant = task
    row = r17.run_cell(name,cell,seed,evaluation=True,variant=variant)
    if variant['oracle']:
        rec = next(r for r in row['records'] if r['method'] == r17.PROPOSED)
        if len(rec['tp'])*128 >= ORACLE_EVENT[0][0] and rec['detections'] != ORACLE_EVENT:
            raise ValueError(f'oracle event mismatch: {name} {cell} {seed}')
    return row


def write_rows(stream, rows, meta, digest, oracle, smoke):
    for row in rows:
        row.update(provenance=meta,oracle=oracle,smoke=smoke,settings_sha256=digest)
        stream.write(json.dumps(row,allow_nan=False)+'\n')
        stream.flush()
