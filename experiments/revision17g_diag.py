"""Run the sealed Rule 17g laboratory diagnosis."""
import argparse
import json
import time

from revision17_calibration import signals
from revision17d_eval import SETTINGS, settings
from revision17e_ext_check import field_difference, MISSING
import revision17f_lab as lab

r17 = lab.r17
OUT = r17.ROOT/'results/r17g'
PARTS = 8
PROPOSED = r17.PROPOSED
VARIANTS = ('V1','V2','V3','V4','V5','V6')


def cases():
    return [item for item in lab.conditions() if item[-1] in (lab.BASE_F,'R20_f')]


def seals():
    hashes = lab.seals()
    for suffix in ('','_ADD1'):
        p = r17.ROOT/f'docs/current/REVISION_RULE_17g{suffix}.md'
        seal = p.with_suffix('.md.sha256')
        r17.committed(p)
        r17.committed(seal)
        digest = r17.sha(p.read_bytes())
        if digest != seal.read_text().split()[0]:
            raise ValueError(f'invalid seal: {p}')
        hashes[p.name] = digest
    return hashes


def references(seeds):
    wanted = {(item[0],seed) for item in cases() for seed in seeds}
    records = {}
    for part in sorted({(seed-1000)%lab.PARTS for seed in seeds}):
        for row in r17.read_jsonl(lab.OUT/'shards'/f'part{part:02}.jsonl'):
            key = tuple(row['cell']),row['seed']
            if key in wanted:
                if key in records:
                    raise ValueError(f'duplicate Rule 17f reference {key}')
                records[key] = row
    if records.keys() != wanted:
        raise ValueError(f'missing Rule 17f references: {wanted-records.keys()}')
    return records


def regression(fixed, meta):
    refs = references((1000,1001))
    checks = []
    for seed in (1000,1001):
        r17.guard(seed,evaluation=True)
        for item in cases():
            old_row = refs[item[0],seed]
            old = old_row['records'][0]
            new = lab.evaluate(item,seed,fixed,{},methods=(PROPOSED,))['records'][0]
            same = all(meta[k]==old_row['provenance'][k] for k in ('cpu','python','modules','platform','blas'))
            diffs = {}
            for k in sorted((new.keys()|old.keys())-{'wall_s'}):
                diff = field_difference(old.get(k,MISSING),new.get(k,MISSING))
                if diff is not None:
                    diffs[k] = diff
            delta = {k:new[k]-old[k] for k in ('A1','A2')}
            checks.append(dict(cell=item[0],seed=seed,delta_db=delta,bitwise=not diffs,
                               differences=diffs,same_fingerprint=same,
                               passed=not diffs if same else max(map(abs,delta.values()))<=.01))
    passed = len(checks)==8 and all(c['passed'] for c in checks)
    r17.write_json(OUT/'regression.json',dict(passed=passed,provenance=meta,checks=checks))
    return 0 if passed else 1


def calibrate(meta):
    cells = {}
    for noise in lab.NOISES:
        cfg = lab.config(noise,lab.BASE_F,lab.BASE_F)
        cfg['lab_reference_impulse'] = True
        cells[noise] = signals(cfg,False)
    r17.write_json(OUT/'calibration.json',dict(provenance=meta,cells=cells))
    lines = ['# V6 校正値','', '| 雑音 | x_f 平均パワー | 雑音分散 |','|---|---:|---:|']
    for noise,cell in cells.items():
        m=cell['mean']
        lines.append(f"| {noise} | {m['xf_power']:.10g} | {m['noise_variance']:.10g} |")
    (OUT/'calibration.md').write_text('\n'.join(lines)+'\n')


def shard(part, fixed, meta):
    calibration = OUT/'calibration.json'
    variants = OUT/'variants.json'
    for path in (calibration,variants,OUT/'regression.json'):
        r17.committed(path)
    if not json.loads((OUT/'regression.json').read_text())['passed']:
        raise ValueError('Rule 17g regression failed')
    cal = json.loads(calibration.read_text())
    if cal['provenance']['rule_sha256'] != meta['rule_sha256']:
        raise ValueError('calibration rules differ')
    changes = json.loads(variants.read_text())
    meta.update(calibration_sha256=r17.sha(calibration.read_bytes()),
                variants_sha256=r17.sha(variants.read_bytes()),
                settings_sha256=r17.sha(SETTINGS.read_bytes()))
    kind, base = fixed[PROPOSED]
    output = OUT/'shards'/f'part{part:02}.jsonl'
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    temporary = output.with_suffix('.partial')
    with temporary.open('w') as f:
        for seed in r17.SEEDS:
            if (seed-1000)%PARTS != part:
                continue
            r17.guard(seed,evaluation=True)
            for item in cases():
                records = {}
                for name in VARIANTS[:-1]:
                    chosen = {PROPOSED:(kind,base|changes[name])}
                    records[name] = lab.evaluate(item,seed,chosen,{},methods=(PROPOSED,))['records']
                records['V6'] = lab.evaluate(item,seed,fixed,cal['cells'][item[0][1]]['mean'],
                                              methods=(PROPOSED,*r17.L2),
                                              reference_impulse=changes['V6']['lab_reference_impulse'])['records']
                row = dict(cell=item[0],seed=seed,records=records,provenance=meta)
                f.write(json.dumps(row,allow_nan=False)+'\n')
                f.flush()
    temporary.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('regression','calibrate','shard'))
    parser.add_argument('--part',type=int,choices=range(PARTS))
    args = parser.parse_args()
    if (args.mode=='shard')!=(args.part is not None):
        parser.error('--part is required only for shard')
    meta = dict(r17.environment(),rule_sha256=seals())
    r17.committed(lab.OUT/'paths.json')
    fixed,_ = settings(SETTINGS)
    if args.mode=='regression':
        return regression(fixed,meta)
    if args.mode=='calibrate':
        calibrate(meta)
    else:
        start=time.monotonic()
        shard(args.part,fixed,meta)
        print(f'part {args.part}: {time.monotonic()-start:.2f} s')


if __name__=='__main__':
    raise SystemExit(main())
