"""Rule 17 protected simulation runner. Use --help for shard commands."""
import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import pickle
import platform
import subprocess
import time

import numpy as np
import scipy
import revision16_pipeline as previous
import revision16b_pipeline as drows
from revision16b_flops_model import CONVENTION, baseline
from revision16b_uniform_meter import UniformMeter
from ffanc_norm.epcg import FFTCounter, fft_flops

ROOT = previous.ROOT
OUT = ROOT / 'results/r17'
CONFIG = ROOT / 'results/final/rule17_configs.json'
CALIBRATION = OUT / 'calibration.json'
CPU_REFERENCE = OUT / 'c4_numba/c4_ref_pra2.jsonl'
RULE_HASH = '5c93c30f688b5cdc7256fd1513ea4be96235714a52b60a3f347df5f4af42c7a9'
REFERENCES = dict(zip(('', '_THEORY', 'a', 'b', 'c', 'd', 'e', 'e_ERRATUM'),
                      ('a5a4a8aa4259', '77bd7470a432', '1dbcc67e1f5b', 'b92381bf35e6',
                       '18d637b0499f', '905a0b01d181', '3c17faad2d9f', 'a39363c7cca3'), strict=True))
CONFIG_HASH = 'cc5962af432e1e86fed0d476b51b587643f70557f4586b5a5be00da851dddd17'
D_SETTINGS_HASH = 'f8ed4e2e2be10f7b760a273773a556e9de2c358f3736a680e8d43bae69ca7735'
THREADS = dict(PRA_NUM_THREADS='2', RLS_FAST='1', RLS_NUMBA='1', OMP_NUM_THREADS='1',
               OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', BLIS_NUM_THREADS='1')
VERSIONS = {'numpy': '2.5.3', 'scipy': '1.18.1', 'pyroomacoustics': '0.10.1',
            'numba': '0.68.1', 'llvmlite': '0.50.0'}
SEEDS = range(1000, 1040)
C4_CELLS = [(room, noise, 'S2 src 30cm') for room in 'ABC' for noise in ('ar1', 'harmonic')]
C4_CELLS += [('A', 'harmonic', 'S8 stationary'), ('C', 'harmonic', 'R2 rig 30cm')]
PROPOSED = 'proposed'
FD = previous.L1[:4] + drows.DROWS[:3]
RLS = previous.L1[4:]
L2 = previous.L2
BORROW = drows.DROWS[:3] + L2
CAL_ROWS = RLS + L2
ABL = ('abl_old_apcg', 'abl_tailgain', 'abl_restart', 'abl_no_detector')
SIM = previous.R.ev.D.P


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_jsonl(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n')
    temporary.replace(path)


def committed(path):
    if path.read_bytes() != git('show', f'HEAD:{path.relative_to(ROOT)}'):
        raise ValueError(f'working-tree input differs from committed {path.name}')


def rules():
    path = ROOT / 'docs/current/REVISION_RULE_17.md'
    if sha(path.read_bytes()) != RULE_HASH or path.with_suffix('.sha256').read_text().split()[0] != RULE_HASH:
        raise ValueError('Rule 17 hash mismatch')
    for suffix, expected in REFERENCES.items():
        if not sha(path.with_name(f'REVISION_RULE_16{suffix}.md').read_bytes()).startswith(expected):
            raise ValueError(f'Rule 16{suffix} hash mismatch')
    if sha(CONFIG.read_bytes()) != CONFIG_HASH:
        raise ValueError('Rule 17 configuration hash mismatch')


def guard(seed, *, evaluation=False):
    if seed != 300 and (not evaluation or seed not in SEEDS):
        raise ValueError(f'forbidden Rule 17 seed: {seed}')
    rules()
    committed(CONFIG)
    committed(CALIBRATION)


def environment(*, pra_threads=2):
    installed = {name: version(name) for name in VERSIONS}
    if installed != VERSIONS or platform.python_version_tuple()[:2] != ('3', '13'):
        raise ValueError(f'Rule 17 environment mismatch: {installed}, Python {platform.python_version()}')
    expected = dict(THREADS, PRA_NUM_THREADS=str(pra_threads))
    if any(os.environ.get(k) != value for k, value in expected.items() if k not in ('MKL_NUM_THREADS', 'BLIS_NUM_THREADS')):
        raise ValueError('set Rule 17 thread environment before invoking Python')
    cpu = next(line.split(':', 1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines()
               if line.startswith('model name'))
    return dict(python=platform.python_version(), modules=installed, cpu=cpu, platform=platform.platform(),
                blas={m.__name__: m.show_config(mode='dicts')['Build Dependencies'] for m in (np, scipy)},
                threads={k: os.environ.get(k) for k in THREADS},
                commit=git('rev-parse', 'HEAD').decode().strip(), rule_sha256=RULE_HASH)


def clear_numba():
    for folder in (ROOT/'src', ROOT/'experiments'):
        for cache in folder.rglob('__pycache__'):
            for pattern in ('*.nbi', '*.nbc'):
                for path in cache.glob(pattern):
                    path.unlink()


def cells():
    base = previous.cells()
    base['E-SW'] = [c for c in base['E-SW'] if c[2] not in ('E-SW 10cm', 'E-SW 30cm')]
    base['E-SP'] = [c for c in base['E-SP'] if c[2] != 'E-SP 0.5mps']
    base['E-SE'] = drows.secondary_cells()
    return {name: [tuple(c) for c in base[name]]
            for name in ('E-A', 'E-SW', 'E-SP', 'E-B', 'E-C', 'E-MM', 'E-SE')}


def methods(set_name):
    return (PROPOSED, *FD, *RLS, *L2, *(ABL if set_name in ('E-A', 'E-SW', 'E-B', 'E-C') else ()))


def baseline_flags():
    old, new = previous.R.BASE13, previous.R.selected_new()
    return {name: (new if name in new else old)[name] for name in previous.L1 + L2}


def flags(include_d=True):
    data = json.loads(CONFIG.read_text())
    base = json.loads((CONFIG.parent/'final_config.json').read_text())['flags']
    result = baseline_flags()
    for name in (PROPOSED, *ABL):
        delta = data[name]
        result[name] = ('E-PCG-F', {k: v for k,v in (base | delta['set']).items() if k not in delta['unset']})
    if include_d:
        raw = (ROOT / 'results/r16b/tune/selected.json').read_bytes()  # copy of 0f5b424:results/r16b/tune/selected.json
        if sha(raw) != D_SETTINGS_HASH:
            raise ValueError('fixed D selections differ')
        selected = json.loads(raw)
        result.update({name: (entry['kind'], entry['params']) for name, entry in [
            (drows.DROWS[0], selected['selected'][drows.DROWS[0]]),
            (drows.DROWS[1], selected['selected'][drows.DROWS[1]]),
            (drows.DROWS[2], selected['D3'])]})
    return result


def cfg_for(cell):
    cfg = previous.R.cfg_for(*cell[:3])
    if len(cell) == 4:
        cfg['r16b_shat_epsilon'] = cell[3]
    return cfg


def execute(cfg, seed, kind, params, scenario):
    return SIM.run(cfg, seed, kind, params, previous.R.TT, None if scenario.startswith('S8') else 1.)


def measure(raw, name, params, cell, seed, up):
    tp = np.asarray(raw['total_power'], dtype='<f8')
    reference = np.asarray(raw['uncontrolled_power'], dtype='<f8')[:len(tp)]
    if len(tp) > len(up) or reference.tobytes() != up[:len(tp)].tobytes():
        raise ValueError(f'uncontrolled reference mismatch: {name}/{cell}/{seed}')
    if not np.isfinite(up).all():
        raise ValueError(f'non-finite uncontrolled reference: {cell}/{seed}')
    record = dict(method=name, prm=params, room=cell[0], noise=cell[1], scen=cell[2],
                  seed=seed, tp=tp.tolist(), up=reference.tolist(), hops_full=len(up),
                  flag_stable=bool(raw['stable']), restart_hops=raw['reset_hops'])
    finite = np.isfinite(tp)
    metrics = previous.measure(record, up) if raw['stable'] and finite.all() else {'fail': 1, 'A1': 0., 'A2': 0.}
    if not np.isfinite([metrics['A1'], metrics['A2']]).all():
        metrics = {'fail': 1, 'A1': 0., 'A2': 0.}
    record.update(metrics)
    record['tp'] = [float(p) if ok else None for p, ok in zip(tp, finite, strict=True)]
    record['nonfinite_residual_hops'] = np.flatnonzero(~finite).tolist()
    return record


class Meter(UniformMeter):
    """The legacy uniform meter charges each call; undo charges for X1 cache hits."""
    def call(self, fn, *args, **kwargs):
        counter = getattr(fn, '__self__', None)
        if not isinstance(counter, FFTCounter) or fn.__name__ not in ('rfft', 'irfft'):
            return super().call(fn, *args, **kwargs)
        n = args[1]
        before = counter.calls.get(n, 0)
        result = super().call(fn, *args, **kwargs)
        if counter.calls.get(n, 0) == before:
            self.count[self.phase] -= fft_flops(n)
        return result


def common_fft(cfg, length):
    """Overlap-save accounting for output FIR and secondary-model FIR."""
    m, h, ls = [int(cfg[key]) for key in ('controller_length', 'hop_length', 'len_s')]
    n, ns = (1 << (h + taps - 2).bit_length() for taps in (m, ls))
    # Per hop: transform the changing control weights and their input; the fixed
    # secondary model spectrum is prepared once. Complex products, inverse,
    # d-hat subtraction and outer FD bookkeeping follow the declared ledger.
    bins = int(cfg['fft_length']) // 2 + 1
    regular = 3*fft_flops(n) + 6*(n//2+1) + 2*fft_flops(ns) + 6*(ns//2+1) + h + 6*bins + 6
    trace = np.full(length, regular)
    if length:
        trace[0] += fft_flops(ns) - (3*bins+6)
    # Uniform reference filtering and its statistics are shared across all rows.
    return trace + h*(2*ls-1) + fft_flops(int(cfg['fft_length']))


def c4_rows():
    cells()
    observed = []
    fixed = flags(include_d=False)
    for cell in C4_CELLS:
        cfg = cfg_for(cell)
        change = cell[2]
        up = np.asarray(execute(cfg, 300, 'fixed_binwise', {'mu': 0.}, change)['uncontrolled_power'], dtype='<f8')
        prop = execute(cfg, 300, *fixed[PROPOSED], change)
        events = previous.R.epcg_events(prop)
        for name in CAL_ROWS:
            kind, params = fixed[name]
            raw = execute(cfg, 300, kind, dict(params, det_events=events) if name in L2 else params, change)
            rec = measure(raw, name, params, cell, 300, up)
            observed.append(dict(cell=list(cell), row=name, seed=300, fail=rec['fail'], A1=rec['A1'],
                                 A2=rec['A2'], restart_hops=rec['restart_hops'] if name in L2 else None,
                                 flag_stable=rec['flag_stable']))

    return observed


def c4_check():
    committed(CPU_REFERENCE)
    provenance_path = CPU_REFERENCE.with_suffix('.provenance.json')
    committed(provenance_path)
    ref_meta = json.loads(provenance_path.read_text())
    if ref_meta['threads']['PRA_NUM_THREADS'] != '2' or ref_meta['rows'] != 40:
        raise ValueError('invalid CPU reference provenance')
    expected = read_jsonl(CPU_REFERENCE)
    observed = c4_rows()
    maximum = 0.
    for old, new in zip(expected, observed, strict=True):
        delta = max(abs(old[k]-new[k]) for k in ('A1', 'A2'))
        if any(old[k] != new[k] for k in old if k not in ('A1','A2')) or delta > .01:
            raise ValueError(f'C-4 CPU mismatch: expected {old}, got {new}')
        maximum = max(delta, maximum)
    return dict(rows=len(observed), max_delta_db=maximum, reference_cpu=ref_meta['cpu'],
                reference_sha256=sha(CPU_REFERENCE.read_bytes()))


def run_cell(set_name, cell, seed, *, evaluation=False, variant=None):
    guard(seed, evaluation=evaluation)
    if set_name == 'E-MM':
        from revision17_calibration import measured_paths_for
    else:
        from contextlib import nullcontext
        measured_paths_for = lambda seed, stationary=False: nullcontext()
    fixed = flags()
    cfg = cfg_for(cell)
    values = json.loads(CALIBRATION.read_text())['sets'][set_name][cal_key(cell)]
    records = []
    with measured_paths_for(seed):
        up = np.asarray(execute(cfg, seed, 'fixed_binwise', {'mu': 0.}, cell[2])['uncontrolled_power'], dtype='<f8')
        events, detector = [], []
        if variant is not None:
            from revision17d_eval import configure_run
            events, detector = configure_run(variant, fixed, cfg, up)
        for name in methods(set_name) if variant is None else variant['methods']:
            kind, params = fixed[name]
            prm = dict(params)
            if name in BORROW:
                prm['det_events'] = events
            if name in CAL_ROWS:
                prm['r16c_calibration'] = {k:v for k,v in values['mean'].items()
                                          if name == 'VFF-RLS' or k != 'noise_variance'}
            start = time.perf_counter()
            if kind == 'E-PCG-F':
                with Meter() as meter:
                    raw = execute(cfg, seed, kind, prm, cell[2])
                plain = execute(cfg, seed, kind, prm, cell[2])
                if pickle.dumps(raw, protocol=5) != pickle.dumps(plain, protocol=5):
                    raise ValueError(f'meter changed full return: {name}/{cell}/{seed}')
            else:
                raw = execute(cfg, seed, kind, prm, cell[2])
            rec = measure(raw, name, params, cell, seed, up)
            if name in CAL_ROWS:
                rec['calibration'] = prm['r16c_calibration']
            if kind == 'E-PCG-F':
                rec['detections'] = previous.R.epcg_events(raw)
                adaptation = [r['total'] for r in meter.rows]
                if name == PROPOSED and not (variant and variant['oracle']):
                    events = rec['detections']
                    detector = [r['detector']+(r.get('startup', 0.) if i == 0 else 0.)
                                for i,r in enumerate(meter.rows)]
            else:
                source = dict(rec)
                if name == 'RLS + CUSUM':
                    source['events'] = previous.R.epcg_events(raw)
                if name in BORROW:
                    n = len(rec['tp'])
                    source.update(detector_uniform_flops=(detector+[0.]*n)[:n], cost_convention=CONVENTION)
                adaptation, reason = baseline(source, cfg, events)
                if adaptation is None or reason:
                    raise ValueError(f'missing FLOP ledger: {name}: {reason}')
            if len(adaptation) != len(rec['tp']) or not np.isfinite(adaptation).all():
                raise ValueError(f'invalid adaptation ledger: {name}/{cell}/{seed}')
            rec.update(adaptation_flops=list(adaptation), common_flops=common_fft(cfg, len(adaptation)).tolist(),
                       wall_s=time.perf_counter()-start)
            records.append(rec)
    return dict(set=set_name, cell=list(cell), seed=seed, records=records)


def cal_key(cell):
    if len(cell) == 4:
        return f'{cell[1]}:{cell[3]:.17g}'
    if cell[0] == 'M_MM':
        return f'{cell[1]}:{cell[2]}'
    return cell[1]


def smoke_cell(options):
    return next((c for c in options if c[2].startswith(('S2 ', 'MM-'))), options[0])


def write_shard(name, seeds, options, meta, parity, evaluation, shards=2):
    folder = OUT / ('shards' if evaluation else 'smoke') / name
    stem = ((f'parity-{parity}' if shards == 2 else f'part-{parity}-of-{shards}') if evaluation else 'seed-300')
    folder.mkdir(parents=True, exist_ok=True)
    result = folder / f'{stem}.jsonl'
    partial = folder / f'{stem}.partial'
    if result.exists():
        raise FileExistsError(result)
    start = time.perf_counter()
    provenance = folder/f'{stem}.provenance.json'
    job_meta = dict(meta, set=name, seeds=seeds)
    with partial.open('x') as stream:
        write_json(provenance, job_meta)
        for seed in seeds:
            for cell in options if evaluation else [smoke_cell(options)]:
                row = run_cell(name, cell, seed, evaluation=evaluation)
                stream.write(json.dumps(row, allow_nan=False)+'\n')
                stream.flush()
    elapsed = time.perf_counter()-start
    write_json(provenance, dict(job_meta, wall_s=elapsed))
    partial.replace(result)
    print(f'{name}: {elapsed:.3f} s', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('smoke', 'shard', 'cpu-check', 'cpu-reference'))
    parser.add_argument('set', nargs='?')
    parser.add_argument('--parity', type=int, choices=(0, 1))
    parser.add_argument('--shards', type=int, choices=(2, 4, 8), default=2,
                        help='Rule 17a: split the seeds into K parts by seed %% K (K=2 keeps the parity files)')
    parser.add_argument('--part', type=int, help='Rule 17a: part index 0..K-1 when --shards > 2')
    parser.add_argument('--authorize-main-evaluation', action='store_true')
    parser.add_argument('--plan', action='store_true', help='validate and print the job size without executing')
    parser.add_argument('--methods', help='comma-separated Rule 17d method names')
    parser.add_argument('--settings', type=Path)
    parser.add_argument('--donor-shards', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--oracle', action='store_true')
    parser.add_argument('--r17d-smoke', action='store_true', help='E-A ar1 S2, seed 1000 only')
    args = parser.parse_args()
    meta = environment()
    rules()
    if any((args.methods, args.settings, args.donor_shards, args.output, args.oracle, args.r17d_smoke)):
        from revision17d_eval import run_job
        return run_job(args, parser, meta)
    if not args.plan:
        clear_numba()
    if args.mode == 'cpu-reference':
        if args.plan or CPU_REFERENCE.exists():
            parser.error('cpu-reference creates a new reference')
        rows = c4_rows()
        with CPU_REFERENCE.open('x') as stream:
            stream.writelines(json.dumps(row, allow_nan=False)+'\n' for row in rows)
        write_json(CPU_REFERENCE.with_suffix('.provenance.json'), dict(meta, seed=300, rows=len(rows)))
        return
    if args.mode == 'cpu-check':
        if args.plan:
            parser.error('cpu-check executes the fixed seed-300 reference cells')
        print(json.dumps(c4_check()))
        return
    all_cells = cells()
    evaluation = args.mode == 'shard'
    if args.set not in all_cells and not (args.mode == 'smoke' and args.set == 'all'):
        parser.error('choose one Rule 17 set, or smoke all')
    if args.shards > 2:
        if args.parity is not None or args.part is None or not 0 <= args.part < args.shards:
            parser.error('with --shards K > 2 give --part in 0..K-1 and no --parity')
        args.parity = args.part
    elif args.part is not None:
        parser.error('--part needs --shards 4 or 8')
    if evaluation and (not args.authorize_main_evaluation or args.parity is None):
        parser.error('shard requires an explicit authorization and parity')
    seeds = [s for s in SEEDS if s % args.shards == args.parity] if evaluation else [300]
    guard(seeds[0], evaluation=evaluation)
    committed(CPU_REFERENCE)
    cal = json.loads(CALIBRATION.read_text())['sets']
    selected = list(cal) if args.set == 'all' else [args.set]
    if any(name not in cal for name in selected):
        raise ValueError('set has no committed calibration')
    flags()
    if args.plan:
        for name in selected:
            print(json.dumps(dict(set=name, seeds=seeds, cells=len(all_cells[name]) if evaluation else 1,
                                  rows=len(methods(name)))))
        return
    started = time.perf_counter()
    checked = c4_check()
    checked['wall_s'] = time.perf_counter()-started
    meta.update(calibration_sha256=sha(CALIBRATION.read_bytes()), cpu_check=checked)
    for name in selected:
        write_shard(name, seeds, all_cells[name], meta, args.parity, evaluation, args.shards)


if __name__ == '__main__':
    main()
