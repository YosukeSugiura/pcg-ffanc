"""Verify proposal reproducibility against the frozen Rule 17 shards."""
from contextlib import nullcontext
import json
from itertools import zip_longest

from revision17e_ablation import powers, r17
from revision17d_eval import load_donors


def measured(name,seed):
    if name=='E-MM':
        from revision17_calibration import measured_paths_for
        return measured_paths_for(seed)
    return nullcontext()


MISSING = object()


def serialized(value):
    if value is MISSING:
        return None
    return json.dumps(value, sort_keys=True)


def field_difference(old, new):
    if serialized(old) == serialized(new):
        return None
    if isinstance(old, list) and isinstance(new, list):
        positions = [i for i, (a, b) in enumerate(zip_longest(old, new, fillvalue=MISSING))
                     if serialized(a) != serialized(b)]
        if not positions:
            raise ValueError('unequal lists with no differing positions')
        first = positions[0]
        return dict(count=len(positions), first_position=first,
                    old=old[first] if first < len(old) else None,
                    new=new[first] if first < len(new) else None)
    return dict(count=1, first_position=None, old_missing=old is MISSING, new_missing=new is MISSING,
                old=None if old is MISSING else old, new=None if new is MISSING else new)


def preflight(name,group,path,kind,base,meta,seals):
    seed = 1000
    candidates = dict.fromkeys((group[0],group[len(group)//2],group[-1],
                                next((c for c in group if c[2].startswith('S2 ')),group[0])))
    donors = load_donors(r17.OUT/'shards',(name,))
    ref_meta = json.loads((r17.OUT/'shards'/name/'part-0-of-8.provenance.json').read_text())
    same_system = all(meta[k]==ref_meta[k] for k in ('cpu','python','modules','platform','blas'))
    checks = []
    with measured(name,seed):
        for cell in candidates:
            cfg = r17.cfg_for(cell)
            up = powers(cfg,seed,cell)
            old = donors[name,cell,seed]['records'][0]
            with r17.Meter() as meter:
                raw = r17.execute(cfg,seed,kind,base,cell[2])
            rec = r17.measure(raw,r17.PROPOSED,base,cell,seed,up)
            rec.update(detections=r17.previous.R.epcg_events(raw),
                        adaptation_flops=[x['total'] for x in meter.rows],
                        common_flops=r17.common_fft(cfg,len(meter.rows)).tolist())
            fields = (old.keys() | rec.keys())-{'wall_s'}
            differences = {}
            for field in sorted(fields):
                difference = field_difference(old.get(field, MISSING), rec.get(field, MISSING))
                if difference is not None:
                    differences[field] = difference
            delta = {k:rec[k]-old[k] for k in ('A1','A2')}
            bitwise = not differences
            passed = bitwise if same_system else max(map(abs,delta.values()))<=.01
            checks.append(dict(cell=cell,seed=seed,delta_db=delta,
                               fields_match={k:k not in differences for k in sorted(fields)},
                               differences=differences,bitwise=bitwise,passed=passed))
    report = dict(comparison_version=2,set=name,checks=checks,passed=all(x['passed'] for x in checks),
                  same_system_fingerprint=same_system,old_provenance=ref_meta,provenance=meta,
                  rule17e_addendum_sha256=seals[0],rule17e_ext_sha256=seals[1])
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        raise FileExistsError(path)
    r17.write_json(path,report)
    for check in checks:
        print(name,check['cell'],check['delta_db'],check['bitwise'],check['passed'],
              {k:v for k,v in check['differences'].items() if k not in ('tp','up')},flush=True)
    if not report['passed']:
        raise SystemExit('Rule 17e extension preflight failed')
