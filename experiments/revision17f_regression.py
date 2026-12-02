"""Check legacy Rule 17 proposal records after enabling the opt-in lab plant."""
import json
import pickle
import subprocess

import numpy as np

from revision17d_eval import load_donors
from revision17e_ext_check import field_difference, MISSING
import revision17_pipeline as r17


def main():
    meta = r17.environment()
    source = subprocess.check_output(['git','show','89b23ad3:experiments/prototype_new_algorithms.py'],
                                     cwd=r17.ROOT)
    previous = dict(__file__=r17.SIM.__file__, __name__='r17f_reference_sim')
    exec(compile(source, r17.SIM.__file__, 'exec'), previous)
    n = np.random.default_rng(300).normal(size=1024)
    r = np.zeros(1200)
    r[0] = 1.
    identity = r17.SIM.lab_reference(n, r).tobytes() == n.tobytes()
    sets = ('E-A', 'E-B', 'E-SE')
    donors = load_donors(r17.OUT/'shards', sets)
    kind, params = r17.flags(include_d=False)[r17.PROPOSED]
    checks = []
    for name in sets:
        for cell in r17.cells()[name]:
            if cell[2] != 'S2 src 30cm' or cell[1] != 'ar1':
                continue
            seed = 1000
            r17.guard(seed, evaluation=True)
            cfg = r17.cfg_for(cell)
            args = cfg, seed, kind, params, r17.previous.R.TT, 1.
            before = previous['run'](*args)
            with r17.Meter() as meter:
                raw = r17.SIM.run(*args)
            exact = pickle.dumps(before, protocol=5) == pickle.dumps(raw, protocol=5)
            up = np.asarray(raw['uncontrolled_power'], dtype='<f8')
            actual = r17.measure(raw, r17.PROPOSED, params, cell, seed, up)
            actual.update(detections=r17.previous.R.epcg_events(raw),
                          adaptation_flops=[row['total'] for row in meter.rows],
                          common_flops=r17.common_fft(cfg, len(meter.rows)).tolist())
            old = donors[name, cell, seed]['records'][0]
            ref = json.loads((r17.OUT/'shards'/name/'part-0-of-8.provenance.json').read_text())
            same = all(ref[k] == meta[k] for k in ('cpu','python','modules','platform','blas'))
            differences = {}
            for key in sorted((old.keys() | actual.keys())-{'wall_s'}):
                diff = field_difference(old.get(key, MISSING), actual.get(key, MISSING))
                if diff is not None:
                    differences[key] = diff
            deltas = {m: actual[m]-old[m] for m in ('A1','A2')}
            matches = not differences if same else max(map(abs,deltas.values())) <= .01
            checks.append(dict(set=name,cell=cell,seed=seed,legacy_bitwise=exact,
                               same_reference_system=same,deltas_db=deltas,differences=differences,
                               passed=exact and matches))
    passed = identity and all(row['passed'] for row in checks)
    r17.write_json(r17.ROOT/'results/r17f/regression.json',
                   dict(passed=passed,unit_impulse_bitwise=identity,provenance=meta,checks=checks))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
