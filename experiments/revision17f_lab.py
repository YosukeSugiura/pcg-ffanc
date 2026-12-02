"""Calibrate and run the sealed Rule 17f E-LAB evaluation."""
import argparse
import json
from pathlib import Path
import time

import numpy as np

from lab_paths import BASE_F, BASE_T, POSITIONS
from revision17_calibration import signals
from revision17d_eval import SETTINGS, settings
import revision17_pipeline as r17

OUT = r17.ROOT / 'results/r17f'
CALIBRATION = OUT / 'calibration.json'
METHODS = (r17.PROPOSED, *r17.FD, *r17.RLS, *r17.L2)
NOISES = ('ar1', 'harmonic')
PARTS = 16


def seals():
    r17.rules()
    digests = {}
    for suffix in ('', '_ADD1'):
        path = r17.ROOT / f'docs/current/REVISION_RULE_17f{suffix}.md'
        seal = path.with_suffix('.md.sha256')
        r17.committed(path)
        r17.committed(seal)
        digest = r17.sha(path.read_bytes())
        if digest != seal.read_text().split()[0]:
            raise ValueError(f'Rule 17f seal mismatch: {path}')
        digests[path.name] = digest
    return digests


def condition(noise, group, start, end):
    scenario = 'S8 stationary' if group == 'steady' else f'LAB {end}'
    return ('LAB', noise, scenario), group, start, end


def conditions():
    return [condition(noise, *p) for p in POSITIONS for noise in NOISES]


def config(noise, start, end):
    cfg = r17.cfg_for(('A', noise, 'S8 stationary'))
    return dict(cfg, path_source='lab', lab_start=start, lab_end=end)


def calibrate(hashes, meta):
    if CALIBRATION.exists():
        raise FileExistsError(CALIBRATION)
    cells = {f'{noise}:{base}':signals(config(noise,base,base),False)
             for base in (BASE_F, BASE_T) for noise in NOISES}
    mapping = {f'{cell[1]}:{cell[2]}':f'{cell[1]}:{start}'
               for cell, _, start, _ in conditions()}
    data = dict(set='E-LAB', rule_sha256=hashes, cells=cells, mapping=mapping,
                path_provenance_sha256=r17.sha((OUT/'paths.json').read_bytes()), provenance=meta)
    r17.write_json(CALIBRATION,data)
    lines = ['# E-LAB 校正値', '', 'シード 600–619。制御器の実行なし。', '',
             '| 雑音と固定経路 | x_f 平均パワー | VFF-RLS 雑音分散 |',
             '|---|---:|---:|']
    for key, row in cells.items():
        p = row['mean']
        lines.append(f"| {key} | {p['xf_power']:.10g} | {p['noise_variance']:.10g} |")
    (OUT/'calibration.md').write_text('\n'.join(lines)+'\n')


def evaluate(item, seed, fixed, calibration, *, methods=METHODS, reference_impulse=False):
    cell, group, start, end = item
    cfg = config(cell[1], start, end)
    if reference_impulse:
        cfg['lab_reference_impulse'] = True
    up = np.asarray(r17.execute(cfg,seed,'fixed_binwise',{'mu':0.},cell[2])['uncontrolled_power'],dtype='<f8')
    rows = []
    events, detector = [], []
    for name in methods:
        kind, params = fixed[name]
        prm = dict(params)
        if name in r17.BORROW:
            prm['det_events'] = events
        if name in r17.CAL_ROWS:
            prm['r16c_calibration'] = {k:v for k,v in calibration.items()
                                      if name == 'VFF-RLS' or k != 'noise_variance'}
        started = time.monotonic()
        if name == r17.PROPOSED:
            with r17.Meter() as meter:
                raw = r17.execute(cfg,seed,kind,prm,cell[2])
            events = r17.previous.R.epcg_events(raw)
            detector = [row['detector']+(row.get('startup',0.) if i == 0 else 0.)
                        for i,row in enumerate(meter.rows)]
        else:
            raw = r17.execute(cfg,seed,kind,prm,cell[2])
        # Both laboratory microphones switch on the same 1 s grid as Rule 17's S2.
        metric_cell = (*cell[:2], 'S2 src 30cm') if group != 'steady' else cell
        rec = r17.measure(raw,name,params,metric_cell,seed,up)
        rec['scen'] = cell[2]
        if name in r17.CAL_ROWS:
            rec['calibration'] = prm['r16c_calibration']
        if name == r17.PROPOSED:
            rec['detections'] = events
            adaptation = [row['total'] for row in meter.rows]
        else:
            source = dict(rec)
            if name == 'RLS + CUSUM':
                source['events'] = r17.previous.R.epcg_events(raw)
            if name in r17.BORROW:
                n = len(rec['tp'])
                source.update(detector_uniform_flops=(detector+[0.]*n)[:n],
                              cost_convention=r17.CONVENTION)
            adaptation, reason = r17.baseline(source,cfg,events)
            if adaptation is None or reason:
                raise ValueError(f'missing FLOP ledger: {name}: {reason}')
        if len(adaptation) != len(rec['tp']) or not np.isfinite(adaptation).all():
            raise ValueError(f'invalid FLOP ledger: {name}/{cell}/{seed}')
        rec.update(adaptation_flops=list(adaptation),common_flops=r17.common_fft(cfg,len(adaptation)).tolist(),
                   wall_s=time.monotonic()-started)
        rows.append(rec)
    return dict(set='E-LAB',cell=cell,group=group,paths=[start,end],seed=seed,records=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('calibrate','smoke','shard'))
    parser.add_argument('--part', type=int, choices=range(PARTS))
    args = parser.parse_args()
    if (args.mode == 'shard') != (args.part is not None):
        parser.error('--part is required for shards only')
    hashes = seals()
    meta = r17.environment()
    r17.committed(OUT/'paths.json')
    if args.mode == 'calibrate':
        calibrate(hashes, meta)
        return
    r17.committed(CALIBRATION)
    r17.committed(OUT/'regression.json')
    if not json.loads((OUT/'regression.json').read_text())['passed']:
        raise ValueError('legacy regression did not pass')
    fixed, _ = settings(SETTINGS)
    cal = json.loads(CALIBRATION.read_text())
    if cal['rule_sha256'] != hashes or cal['path_provenance_sha256'] != r17.sha((OUT/'paths.json').read_bytes()):
        raise ValueError('calibration inputs differ')
    meta.update(rule17f_sha256=hashes, calibration_sha256=r17.sha(CALIBRATION.read_bytes()),
                settings_sha256=r17.sha(SETTINGS.read_bytes()))
    if args.mode == 'shard':
        output = OUT/'shards'/f'part{args.part:02}.jsonl'
        seeds = [s for s in r17.SEEDS if (s-1000)%PARTS == args.part]
        cases = conditions()
    else:
        output = OUT/'smoke.jsonl'
        seeds = [300]
        cases = [condition('ar1','f',BASE_F,'R20_f'), condition('harmonic','t',BASE_T,'R20_t')]
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    temporary = output.with_suffix('.partial')
    with temporary.open('w') as f:
        for seed in seeds:
            r17.guard(seed,evaluation=args.mode=='shard')
            for item in cases:
                cell = item[0]
                key = cal['mapping'][f'{cell[1]}:{cell[2]}']
                row = evaluate(item, seed, fixed, cal['cells'][key]['mean'])
                row['provenance'] = meta
                f.write(json.dumps(row,allow_nan=False)+'\n')
                f.flush()
    temporary.rename(output)


if __name__ == '__main__':
    main()
