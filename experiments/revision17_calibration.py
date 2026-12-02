"""Rule 17 signal-only calibration, including optional fixed MeshRIR paths."""
import argparse
import json
from contextlib import contextmanager
from functools import lru_cache
import hashlib
import tempfile
from pathlib import Path
import zipfile

import numpy as np

import measured_move as mm
import revision17_pipeline as r17

ARCHIVE = mm.MP.DATA / 'S32-M441_npy.zip'
ARCHIVE_MD5 = '4fcd6137bcadb6914d4170ff366c86f9'
CAL_SEEDS = range(600, 620)


@lru_cache(maxsize=1)
def measured_peaks():
    with ARCHIVE.open('rb') as source:
        if hashlib.file_digest(source, 'md5').hexdigest() != ARCHIVE_MD5:
            raise ValueError('MeshRIR archive MD5 mismatch')
    with zipfile.ZipFile(ARCHIVE) as archive:
        for name in ('pos_src.npy', 'pos_mic.npy'):
            archive.extract(f'S32-M441_npy/{name}', mm.MP.DATA)
    return mm.build_peaks()


def allocation(seed):
    """Rule 16a's deterministic draw, with the Rule 17 seed domain."""
    if seed not in (300, *CAL_SEEDS, *r17.SEEDS):
        raise ValueError('forbidden measured-path seed')
    primary, secondary = measured_peaks()
    mic, src, lookup = mm.grid()
    choices = []
    for dx, dy in mm.DIRECTIONS:
        starts = []
        for i, q in enumerate(mic):
            route = [lookup.get(tuple(np.round(q + np.array([dx*j*.05, dy*j*.05, 0]), 8)))
                     for j in range(7)]
            if all(k is not None for k in route):
                starts.append((i, route))
        choices.append(starts)
    generator = np.random.Generator(np.random.PCG64(seed + 41337))
    for attempt in range(1, 1001):
        speaker = int(generator.integers(32))
        direction = int(generator.integers(4))
        starts = choices[direction]
        start, route = starts[int(generator.integers(len(starts)))]
        valid = np.all(primary[np.asarray(route), speaker, None] - secondary[None, :, speaker] >= 8, axis=0)
        valid[route] = False
        candidates = np.flatnonzero(valid)
        if len(candidates):
            gs = int(candidates[int(generator.integers(len(candidates)))])
            distances = np.linalg.norm(mic-src[speaker], axis=1)
            return dict(seed=seed, speaker=speaker, direction=mm.DIRECTIONS[direction], g0=start,
                        path=route, gs=gs, attempt=attempt,
                        peak_margin_samples=int(np.min(primary[route,speaker]-secondary[gs,speaker])),
                        geometric_margin_m=float(np.min(distances[route]-distances[gs])))
    raise ValueError(f'MeshRIR allocation exhausted for seed {seed}')


@lru_cache(maxsize=12)
def loaded_paths(seed):
    choice = allocation(seed)
    original = mm.MP.DATA
    with tempfile.TemporaryDirectory(prefix='r17-meshrir-') as directory:
        root = Path(directory)
        with zipfile.ZipFile(ARCHIVE) as archive:
            for index in set(choice['path'] + [choice['gs']]):
                archive.extract(f'S32-M441_npy/ir_{index}.npy', root)
        try:
            mm.MP.DATA = root
            primary, secondary, _ = mm.paths(choice)
        finally:
            mm.MP.DATA = original
    if any(int(np.argmax(np.abs(p)))-int(np.argmax(np.abs(secondary))) < 8 for p in primary):
        raise ValueError(f'MeshRIR arrival margin below 8 for seed {seed}')
    return primary, secondary, choice


@contextmanager
def measured_paths_for(seed, stationary=False):
    primary, secondary, choice = loaded_paths(seed)
    original = mm.simulator_paths

    def paths(cfg, actual, extra):
        if actual != seed:
            raise ValueError('unexpected measured-path seed')
        name = cfg['meshrir_move']
        targets = {'MM-5': 1, 'MM-10': 2, 'MM-30': 6}
        end = None if stationary else ([p.copy() for p in primary] if name == 'MM-stair'
                                       else primary[targets[name]].copy())
        extra['meshrir'] = {'allocation': choice, 'scenario': name, 'rule': '16a'}
        return primary[0].copy(), secondary.copy(), end, None

    try:
        mm.simulator_paths = paths
        yield
    finally:
        mm.simulator_paths = original


def signals(cfg, measured):
    snr = float(cfg['secondary_noise_snr_db'])
    rows = []
    for seed in CAL_SEEDS:
        if measured:
            with measured_paths_for(seed, stationary=True):
                signal = r17.SIM.prepare_signals(cfg, seed, r17.previous.R.TT)
        else:
            signal = r17.SIM.prepare_signals(cfg, seed, r17.previous.R.TT)
        d, xf, n = signal[1], signal[6], signal[-2]
        d_power = float(np.mean(d[:n] ** 2))
        rows.append(dict(seed=seed, samples=n, d_power=d_power, xf_power=float(np.mean(xf[:n] ** 2)),
                         noise_variance=d_power / 10**(snr / 10)))
    means = {field: float(np.mean([r[field] for r in rows])) for field in ('xf_power', 'noise_variance')}
    if any(not np.isfinite(value) or value <= 0 for value in means.values()):
        raise ValueError('invalid calibration power')
    return dict(snr_db=snr, per_seed=rows, mean=means)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--append-mesh', action='store_true')
    args = parser.parse_args()
    r17.rules()
    meta = r17.environment()
    if args.append_mesh:
        r17.committed(r17.CALIBRATION)
        previous = json.loads(r17.CALIBRATION.read_text())
        if 'E-MM' in previous['sets'] or not ARCHIVE.is_file():
            raise ValueError('append requires a new, available measured archive')
        layout = {'E-MM': r17.cells()['E-MM']}
    else:
        if r17.CALIBRATION.exists():
            raise FileExistsError(r17.CALIBRATION)
        layout = r17.cells()
    sets, unavailable, computed = {}, {}, {}
    for name, cells in layout.items():
        measured = name == 'E-MM'
        if measured and not ARCHIVE.is_file():
            unavailable[name] = 'MeshRIR S32-M441 archive was unavailable; no calibrated entries'
            continue
        values = {}
        for cell in cells:
            key = r17.cal_key(cell)
            if key in values:
                continue
            room, noise, scenario, *eps = cell
            cal_cell = (room, noise, scenario if measured else 'S8 stationary', *eps)
            if cal_cell not in computed:
                computed[cal_cell] = signals(r17.cfg_for(cal_cell), measured)
            values[key] = {'cell': cal_cell, **computed[cal_cell]}
        sets[name] = values
    if args.append_mesh:
        previous['sets'].update(sets)
        previous['unavailable'].pop('E-MM', None)
        previous['mesh_provenance'] = dict(meta, archive_md5=ARCHIVE_MD5)
        data = previous
    else:
        data = dict(seeds=list(CAL_SEEDS), sets=sets, unavailable=unavailable,
                    method='Rule 16c signal-only per-run means, averaged over seeds', provenance=meta)
    r17.write_json(r17.CALIBRATION, data)


if __name__ == '__main__':
    main()
