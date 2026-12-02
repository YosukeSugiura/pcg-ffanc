"""Convert measured takes (ir_measure.py) to 8 kHz paths for the simulator.

  python tools/measure/import_lab_ir.py --takes data/lab_ir/raw --latency N --out data/lab_ir/paths_8k.npz

N is the round-trip latency of the interface in samples at 48 kHz (IR peak of the loopback take). It is removed
from every impulse response. The resampling is the one used for MeshRIR (experiments/measured_paths.py).
Output: one array per take, shape (inputs, 1200), and a json file with the metadata of all takes.
The use of these paths in an evaluation is fixed separately (Rule 17f); this script only converts.
"""
import argparse, hashlib, json, pathlib, sys
import numpy as np
from scipy.signal import resample_poly

LEN = 1200          # samples at 8 kHz (150 ms); the secondary path uses the first 512


def to_8k(h48, latency):
    h = np.asarray(h48, float)[latency:]
    h = resample_poly(h, up=1, down=6, window=('kaiser', 5.0), padtype='constant', cval=0.0)
    return np.pad(h, (0, max(0, LEN - len(h))))[:LEN]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--takes', required=True); p.add_argument('--latency', type=int, required=True)
    p.add_argument('--out', required=True)
    a = p.parse_args()
    takes = sorted(pathlib.Path(a.takes).glob('*.json'))
    if not takes: sys.exit('no takes found')
    out, meta = {}, []
    for j in takes:
        m = json.loads(j.read_text())
        if m.get('kind') != 'measure': continue
        f = j.with_suffix('.npz')
        if hashlib.sha256(f.read_bytes()).hexdigest() != m['sha256']: sys.exit(f'checksum mismatch: {f}')
        if m['sweep']['fs'] != 48000: sys.exit(f'{f}: only 48 kHz takes are supported')
        if any(c['clipped'] for c in m['inputs']): sys.exit(f'{f}: clipped take; measure again')
        ir = np.load(f)['ir']
        out[j.stem] = np.stack([to_8k(ir[c], a.latency) for c in range(ir.shape[0])])
        tail = [float(np.sum(out[j.stem][c, -100:] ** 2) / np.sum(out[j.stem][c] ** 2)) for c in range(ir.shape[0])]
        meta.append(dict(m, name=j.stem, tail_energy_share=tail))
    o = pathlib.Path(a.out); o.parent.mkdir(parents=True, exist_ok=True)
    if o.exists(): sys.exit(f'{o} exists')
    np.savez_compressed(o, **out)
    o.with_suffix('.json').write_text(json.dumps(dict(latency_samples_48k=a.latency, length_8k=LEN,
        resample=dict(up=1, down=6, window=['kaiser', 5.0]), takes=meta), indent=1, ensure_ascii=False) + '\n')
    print(f'{len(out)} takes -> {o}')


if __name__ == '__main__':
    main()
