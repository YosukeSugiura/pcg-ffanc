"""Rule 13-G (docs/current/REVISION_RULE_13.md §2): gate of method v3 against v2 on the tuning seeds.

v2 = results/final_dev/final_config_core_main.json, v3 = results/v3_dev/final_config_core_v3.json (both 'E-PCG-F').
Seeds 300-309 and 600-619 only (anything else is refused). Same job, same environment for both versions; the
uncontrolled power `up` of the two runs of one key must be byte-identical on the hops both recorded. Pass / fail is
computed on 600-619 (G-N*, G-S*) and on all 30 seeds for G-adm; 300-309 is tabulated next to it. Output: results/r13_gate/.

usage (environment C, Rule 11b; 2 processes; shard index si of sn, keep sn fixed when resuming):
  export PRA_NUM_THREADS=2 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 RLS_FAST=1
  python experiments/revision13_gate.py check                 # sha256, environment, MeshRIR (run once, before the shards)
  python experiments/revision13_gate.py run 0 2 & python experiments/revision13_gate.py run 1 2
  python experiments/revision13_gate.py summary               # summary.md, gate.json (reads runs_*.jsonl and .jsonl.gz)
preflight (Rule 13 §2.5; usable before the rule is fixed):
  R13_SRC=/tmp/r13_ref/src python experiments/revision13_gate.py p1 /tmp/p1_old.json   # pre-v3 code (git archive 32821e4 src)
  python experiments/revision13_gate.py p1 /tmp/p1_new.json ; python experiments/revision13_gate.py p1cmp /tmp/p1_old.json /tmp/p1_new.json
  python experiments/revision13_gate.py smoke                 # p5: seed 300 -> results/r13_preflight/smoke.json
  python experiments/revision13_gate.py p6                    # seed contamination (Rule 13 §1.1)
"""
import gzip, hashlib, json, os, platform, subprocess, sys, time, zipfile, zlib
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src')); sys.path.insert(0, str(ROOT / 'experiments'))
import revision11_methods as R  # noqa: E402
if os.environ.get('R13_SRC'):                     # preflight p1: run the E-PCG code of another tree (e.g. 32821e4)
    import ffanc_norm                             # already imported by the simulator: redirect the package path
    sys.modules.pop('ffanc_norm.epcg', None)
    ffanc_norm.__path__.insert(0, str(Path(os.environ['R13_SRC']) / 'ffanc_norm'))

ev = R.ev; D = ev.D
OUT = ROOT / 'results' / 'r13_gate'
PRE = ROOT / 'results' / 'r13_preflight'
RULE13 = ROOT / 'docs/archive/2026-11-revisions/REVISION_RULE_13.md'
RULE13_SHA256 = '531a14cc3e8055a6900f7927cfe96028ed622f47c8306c1bb6425a48a9d63bee'
CFG = {'v2': ROOT / 'results/final_dev/final_config_core_main.json',
       'v3': ROOT / 'results/v3_dev/final_config_core_v3.json'}
CFG_SHA256 = {'v2': 'aab4a80cfcddd051d5b9fdfa8240227afb42faff5d03e622289d32a7f961e814',
              'v3': '933e8641e696cb48bc99697bc571b1b969f62348af28a12e8d2fdab2fe8fce0e'}
EPCG_PY = ROOT / 'src/ffanc_norm/epcg.py'
REF_COMMIT = '32821e4'
TUNE_OLD = list(range(300, 310)); TUNE_NEW = list(range(600, 620)); SEEDS = TUNE_OLD + TUNE_NEW
COST_MAX = 2.0

# distance sweep (Rule 13 §3.2 E-SW): abrupt source moves at 1.0 s; 10 / 30 cm are S1 / S2
SWEEP = {'W02 src 2cm': 0.02, 'W05 src 5cm': 0.05, 'W20 src 20cm': 0.20, 'W60 src 60cm': 0.60}
for _n, _dx in SWEEP.items():
    D.SCEN[_n] = dict(D.cab, move_dx=_dx)

NOISES = ('ar1', 'harmonic')
CELLS = ([('A', nz, sc) for nz, sc in ev.COMBOS15]                                                   # 15
         + [('A', nz, sc) for nz in NOISES for sc in SWEEP]                                          # 8
         + [(rm, nz, sc) for rm in ('B', 'C') for nz in NOISES for sc in ('S8 stationary', 'S2 src 30cm', 'S5 src 30cm cont')]  # 12
         + [('A_snr10', nz, sc) for nz in NOISES for sc in ('S8 stationary', 'S2 src 30cm')]          # 4
         + [('M_8a', nz, 'S2 src 30cm') for nz in NOISES] + [('M_S', nz, 'S8 stationary') for nz in NOISES]  # 4
         + [(rm, nz, 'R2 rig 30cm') for rm in ('B', 'C') for nz in NOISES])                          # 4 (stress)
STRESS = {(rm, nz, 'R2 rig 30cm') for rm in ('B', 'C') for nz in NOISES}
ROOM_A15 = [('A', nz, sc) for nz, sc in ev.COMBOS15]
assert len(CELLS) == 47 and len(set(CELLS)) == 47


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def flags(v):
    if sha256(CFG[v]) != CFG_SHA256[v]:
        raise RuntimeError(f'{CFG[v]} differs from the fixed configuration')
    return json.loads(CFG[v].read_text())['flags']


def code_commit():
    """Last commit that changed the code (not the results): stable when results are committed afterwards."""
    return subprocess.run(['git', 'log', '-1', '--format=%H', '--', 'experiments', 'src'], capture_output=True, text=True,
                          cwd=ROOT).stdout.strip()


def check_rule():
    if not RULE13.exists() or sha256(RULE13) != RULE13_SHA256:
        raise RuntimeError('REVISION_RULE_13.md missing or differs from the fixed version')


def check(meas=True):
    check_rule()
    for v in CFG:
        flags(v)
    R.check_runtime_env('C', meas=meas)
    if meas:
        prepare_meshrir()
    assert not set(SEEDS) & (set(range(480, 520)) | set(range(800, 840)) | set(range(900, 940)))
    return True


def prepare_meshrir():
    """Rule 8a checks of revision11_meas.prepare for the tuning seeds; writes only data/meshrir and results/r13_gate/."""
    import measured_paths as mp
    import revision11_meas as RM
    zp = RM.DATA / 'S32-M441_npy.zip'
    if not zp.exists() or zp.stat().st_size != RM.ZIP_SIZE:
        raise RuntimeError('MeshRIR archive missing or incomplete')
    with zp.open('rb') as f:
        if hashlib.file_digest(f, 'md5').hexdigest() != '4fcd6137bcadb6914d4170ff366c86f9':
            raise RuntimeError('MeshRIR archive MD5 mismatch')
    if not (RM.DATA / 'README.md').exists() or not (RM.DATA / 'LICENSE').exists():
        raise RuntimeError('MeshRIR README or LICENSE unavailable')
    with zipfile.ZipFile(zp) as z:
        for name in ('S32-M441_npy/pos_mic.npy', 'S32-M441_npy/pos_src.npy'):
            z.extract(name, RM.DATA)
        mp.coordinates.cache_clear()
        alloc = [mp.allocation(sd) for sd in SEEDS]
        mics = {int(a[k]) for a in alloc for k in ('m0', 'm1')}
        for m in sorted(mics):
            name = f'S32-M441_npy/ir_{m}.npy'
            p = RM.DATA / name
            if not p.exists() or zlib.crc32(p.read_bytes()) != z.getinfo(name).CRC:
                z.extract(name, RM.DATA)
    for m in sorted(mics):
        ir = np.load(RM.DATA / f'S32-M441_npy/ir_{m}.npy', mmap_mode='r', allow_pickle=False)
        if ir.shape != (32, 32768) or not np.isfinite(np.asarray(ir)).all():
            raise RuntimeError(f'MeshRIR ir_{m}.npy invalid')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'meshrir_tune_allocation.json').write_text(json.dumps(alloc, indent=1) + '\n')


def provenance(tag):
    """One file per job start (Rule 13 §1.4): code, rule and configuration sha256, software, machine."""
    machine = R.machine_fingerprint()
    try:
        cls = R.env_class(machine)
    except Exception as exc:                       # the gate compares inside one job; the class is recorded, not required
        cls = f'unknown ({exc})'
    d = {'tag': tag, 'time': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'commit': code_commit(),
         'head': subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True, cwd=ROOT).stdout.strip(),
         'git_status_porcelain': subprocess.run(['git', 'status', '--porcelain', '--', 'experiments', 'src'],
                                                capture_output=True, text=True, cwd=ROOT).stdout,
         'rule13_sha256': sha256(RULE13), 'config_sha256': {v: sha256(p) for v, p in CFG.items()},
         'epcg_py_sha256': sha256(EPCG_PY), 'script_sha256': sha256(__file__),
         'python': platform.python_version(),
         'versions': R.installed_versions(['numpy', 'scipy', 'pyroomacoustics', 'numba', 'soundfile']),
         'threads': {k: os.environ.get(k) for k in ('PRA_NUM_THREADS', 'OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS',
                                                    'MKL_NUM_THREADS', 'RLS_FAST')},
         'machine': machine, 'env_class': cls}
    OUT.mkdir(parents=True, exist_ok=True)
    k = 0
    while (OUT / f'provenance_{tag}_{k}.json').exists():
        k += 1
    (OUT / f'provenance_{tag}_{k}.json').write_text(json.dumps(d, indent=1) + '\n')
    return d


def one(v, room, nz, sc, sd):
    if sd not in SEEDS:
        raise ValueError(f'seed {sd} is not a tuning seed')
    t0 = time.time()
    prm = flags(v)
    r = D.P.run(R.cfg_for(room, nz, sc), sd, 'E-PCG-F', dict(prm), R.TT, None if sc.startswith('S8') else D.CH)
    tp, up = np.asarray(r['total_power'], float), np.asarray(r['uncontrolled_power'], float)
    if not np.all(np.isfinite(up)):
        raise ValueError(f'non-finite uncontrolled power {v} {room} {nz} {sc} {sd}')
    fl = np.asarray(r.get('flop_hist') or [np.nan], float)
    rec = {'version': v, 'method': v, 'prm': prm, 'room': room, 'noise': nz, 'scen': sc, 'seed': sd,
           'flag_stable': bool(r['stable']), 'tp': tp.tolist(), 'up': up[:len(tp)].tolist(), 'hops_full': len(up),
           'flops_mean': float(np.mean(fl)), 'flops_max': float(np.max(fl)), 'detections': R.epcg_events(r),
           'epcg_py_sha256': sha256(EPCG_PY), 'wall_s': round(time.time() - t0, 2)}
    if 'path_provenance' in r:
        rec['path_provenance'] = r['path_provenance']
    return rec


def read_records(path, mode):
    """Complete JSONL records (as revision11_methods.read_jsonl; 'repair' may only touch results/r13_gate/)."""
    path = Path(path)
    if path.name.endswith('.gz'):
        data = gzip.decompress(path.read_bytes())
        mode = 'strict'
    else:
        data = path.read_bytes()
    cut = data.rfind(b'\n') + 1
    if cut < len(data):
        if mode == 'strict':
            raise ValueError(f'{path}: last line has no newline (interrupted writer); resume the job first')
        if mode == 'repair':
            if path.parent.resolve() != OUT.resolve():
                raise ValueError(f'refusing to repair {path}')
            with open(path, 'r+b') as fh:
                fh.truncate(cut)
            print(f'NOTE: {path}: discarded an incomplete last line ({len(data) - cut} bytes)', file=sys.stderr, flush=True)
    out = []
    for i, line in enumerate(data[:cut].decode().split('\n')[:-1]):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f'{path}: malformed line {i + 1}') from exc
    return out


def key_of(r):
    return (r['version'], r['room'], r['noise'], r['scen'], r['seed'])


def records(own=None):
    """All records; own = this shard's file (repaired), other shards skipped mid-write; own None = strict (summary)."""
    out = {}
    files = sorted(OUT.glob('runs_*.jsonl')) + sorted(OUT.glob('runs_*.jsonl.gz'))
    for f in files:
        mode = 'strict' if own is None else ('repair' if f == own else 'skip')
        for r in read_records(f, mode):
            k = key_of(r)
            if k in out and (out[k]['tp'] != r['tp'] or out[k]['up'] != r['up']):
                raise RuntimeError(f'duplicate record with different results: {k}')
            out[k] = r
    return out


def run(si, sn):
    check()
    provenance(f'run{si}of{sn}')
    OUT.mkdir(parents=True, exist_ok=True)
    fn = OUT / f'runs_{si}.jsonl'
    done = set(records(own=fn))
    jobs = [(v, *c, sd) for c in CELLS for sd in SEEDS for v in ('v2', 'v3')]
    with fn.open('a') as fh:
        for j in jobs:
            if zlib.crc32('|'.join(map(str, j[1:])).encode()) % sn != si or j in done:   # both versions of a key: same shard
                continue
            rec = one(*j)
            fh.write(json.dumps(rec) + '\n'); fh.flush()
            print(*j, rec['wall_s'], flush=True)


def same_up(a, b):
    """Uncontrolled power of the two versions of one key: byte-identical on the hops both runs recorded (a run that
    the simulator stopped early records fewer hops; Rule 13 §2.1)."""
    n = min(len(a['up']), len(b['up']))
    return n > 0 and np.asarray(a['up'][:n], float).tobytes() == np.asarray(b['up'][:n], float).tobytes()


def bad(m):
    return bool(m['fail']) or m['A2'] >= 0.0


def summary():
    check_rule()
    sha = {'rule13': sha256(RULE13), **{v: sha256(p) for v, p in CFG.items()}}
    if sha['v2'] != CFG_SHA256['v2'] or sha['v3'] != CFG_SHA256['v3']:
        raise RuntimeError('configuration files differ from the fixed versions')
    recs = records()
    keys = [(c, sd) for c in CELLS for sd in SEEDS]
    miss = [k for k in keys for v in ('v2', 'v3') if (v, *k[0], k[1]) not in recs]
    if miss:
        raise RuntimeError(f'{len(miss)} runs missing, e.g. {miss[:3]}')
    epcg_shas = {r['epcg_py_sha256'] for r in recs.values()}
    if len(epcg_shas) != 1:
        raise RuntimeError(f'records from more than one epcg.py: {epcg_shas}')
    M_, upbad = {}, []
    for c, sd in keys:
        a, b = recs[('v2', *c, sd)], recs[('v3', *c, sd)]
        for r, v in ((a, 'v2'), (b, 'v3')):
            if r['prm'] != flags(v):
                raise RuntimeError(f'record parameters differ from {v}: {c} {sd}')
        if not same_up(a, b):
            upbad.append((c, sd))
        ma, mb = R.metrics_of(a), R.metrics_of(b)
        if not all(np.isfinite([ma['A1'], ma['A2'], mb['A1'], mb['A2']])):
            raise RuntimeError(f'non-finite metric {c} {sd} (stop, Rule 13 §1.4)')
        ratio = b['flops_max'] / a['flops_max']
        if not np.isfinite(ratio):
            raise RuntimeError(f'non-finite cost ratio {c} {sd}')
        M_[(c, sd)] = dict(m2=ma, m3=mb, cost=ratio, rtot=b['flops_mean'] / a['flops_mean'],
                           ev_diff=a['detections'] != b['detections'],
                           short=(len(a['up']) < a['hops_full'], len(b['up']) < b['hops_full']))
    if upbad:
        raise RuntimeError(f'uncontrolled power differs between v2 and v3 in {len(upbad)} runs, e.g. {upbad[:3]} '
                           '(stop, Rule 13 §1.4)')
    rmax = max(m['cost'] for m in M_.values())
    if rmax > COST_MAX:
        raise RuntimeError(f'peak cost ratio {rmax:.3f} > {COST_MAX}: implementation anomaly (stop, Rule 13 §2.3 G-cost)')
    rows = []
    for c in CELLS:
        out = {'stress': c in STRESS}
        for part, seeds in (('600-619', TUNE_NEW), ('300-309', TUNE_OLD)):
            mm = [M_[(c, s)] for s in seeds]
            d1 = np.array([m['m3']['A1'] - m['m2']['A1'] for m in mm])
            d2 = np.array([m['m3']['A2'] - m['m2']['A2'] for m in mm])
            b0 = np.array([bad(m['m2']) for m in mm]); b1 = np.array([bad(m['m3']) for m in mm])
            out[part] = dict(md1=float(np.median(d1)), md2=float(np.median(d2)), mn1=float(d1.min()), mx1=float(d1.max()),
                             mn2=float(d2.min()), mx2=float(d2.max()), n1=int(np.sum(d1 > 1.0)), n2=int(np.sum(d2 > 0.5)),
                             net=int(np.sum(b1 & ~b0) - np.sum(b0 & ~b1)), fail0=int(sum(m['m2']['fail'] for m in mm)),
                             fail1=int(sum(m['m3']['fail'] for m in mm)), pos0=int(sum(m['m2']['A2'] > 0 for m in mm)),
                             pos1=int(sum(m['m3']['A2'] > 0 for m in mm)), ev_diff=int(sum(m['ev_diff'] for m in mm)),
                             short0=int(sum(m['short'][0] for m in mm)), short1=int(sum(m['short'][1] for m in mm)),
                             rtot_med=float(np.median([m['rtot'] for m in mm])), cost_max=float(max(m['cost'] for m in mm)))
        o = out['600-619']
        if c in STRESS:
            out['violations'] = [k for k, ok in (('G-S1', o['net'] <= 1), ('G-S2', o['md2'] <= 0.5)) if not ok]
        else:
            out['violations'] = [k for k, ok in (('G-N1', o['md1'] <= 0.20 and o['md2'] <= 0.10),
                                                 ('G-N2', o['n1'] <= 2 and o['n2'] <= 1), ('G-N3', o['net'] <= 0)) if not ok]
        rows.append((c, out))
    stress_net = sum(o['600-619']['net'] for c, o in rows if c in STRESS)
    v3_fail_A = {p: sum(M_[(c, s)]['m3']['fail'] for c in ROOM_A15 for s in ss)
                 for p, ss in (('300-309', TUNE_OLD), ('600-619', TUNE_NEW))}
    crit = {'G-adm': sum(v3_fail_A.values()) == 0,
            'G-N1': not any('G-N1' in o['violations'] for c, o in rows),
            'G-N2': not any('G-N2' in o['violations'] for c, o in rows),
            'G-N3': not any('G-N3' in o['violations'] for c, o in rows),
            'G-S1': not any('G-S1' in o['violations'] for c, o in rows) and stress_net <= 2,
            'G-S2': not any('G-S2' in o['violations'] for c, o in rows),
            'G-cost': rmax <= COST_MAX}
    passed = all(crit.values())
    L = ['# Rule 13-G: v3 − v2（調整シード。合否は 600–619、G-adm は 30 シード）', '',
         f'判定: **{"合格" if passed else "不合格"}**', '', '| 基準 | 結果 |', '|---|---|']
    L += [f'| {k} | {"満たす" if v else "満たさない"} |' for k, v in crit.items()]
    L += [f'| （G-adm）部屋 A 15 セルの v3 の失敗: 300–309 / 600–619 | {v3_fail_A["300-309"]} / {v3_fail_A["600-619"]} |',
          f'| （G-S1）ストレス 4 セルの純増の合計 | {stress_net} |',
          f'| （G-cost）1 ホップ最大演算量の比の最大 | {rmax:.3f} |',
          f'| 平均演算量の比（v3 / v2）のセル中央値の範囲 | {min(o["600-619"]["rtot_med"] for _, o in rows):.3f}–'
          f'{max(o["600-619"]["rtot_med"] for _, o in rows):.3f} |',
          f'| イベント列が v2 と違う run（600–619） | {sum(o["600-619"]["ev_diff"] for _, o in rows)} / {len(CELLS) * len(TUNE_NEW)} |',
          '', '| room | noise | cell | 区分 | 違反 | d1 中央値 [最小, 最大] | d2 中央値 [最小, 最大] | d1>1 | d2>0.5 | 純増 | '
          '失敗 v2/v3 | A2>0 v2/v3 | 早期停止 v2/v3 | イベント差 | 300–309: d1 / d2 中央値、失敗 v3 |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for c, o in rows:
        a = o['600-619']; b = o['300-309']
        L.append(f"| {c[0]} | {c[1]} | {c[2]} | {'stress' if o['stress'] else 'normal'} | {', '.join(o['violations']) or '—'} | "
                 f"{a['md1']:+.2f} [{a['mn1']:+.2f}, {a['mx1']:+.2f}] | {a['md2']:+.2f} [{a['mn2']:+.2f}, {a['mx2']:+.2f}] | "
                 f"{a['n1']} | {a['n2']} | {a['net']} | {a['fail0']}/{a['fail1']} | {a['pos0']}/{a['pos1']} | "
                 f"{a['short0']}/{a['short1']} | {a['ev_diff']} | {b['md1']:+.2f} / {b['md2']:+.2f}, {b['fail1']} |")
    L += ['', '- λ_j の分布は記録していない（`ns_log` は設定に含めないため）。本評価の計装で報告する（Rule 13 §2.3）。']
    (OUT / 'summary.md').write_text('\n'.join(L) + '\n')
    gate = {'pass': passed, 'criteria': crit, 'cost_ratio_max': rmax, 'stress_net_sum': stress_net,
            'v3_fail_roomA': v3_fail_A, 'sha256': sha, 'code_commit': code_commit(), 'epcg_py_sha256': epcg_shas.pop(),
            'n_runs': 2 * len(keys), 'cells': {f'{c[0]}|{c[1]}|{c[2]}': o for c, o in rows}}
    (OUT / 'gate.json').write_text(json.dumps(gate, indent=1, sort_keys=True) + '\n')
    print('\n'.join(L[:14]))


# ---------------------------------------------------------------- preflight
P1_CELLS = [('A', 'ar1', 'S2 src 30cm'), ('A', 'harmonic', 'S2 src 30cm'), ('A', 'harmonic', 'R2 rig 30cm'),
            ('A', 'ar1', 'S8 stationary')]
P1_CFG = {'main': ROOT / 'results/final_dev/final_config_core_main.json',
          'bank': ROOT / 'results/final_dev/final_config_core_final.json'}


def p1(outfile):
    """E-PCG main and multi-window configurations (the baselines do not import epcg.py, the only file changed in src)."""
    import ffanc_norm.epcg as E
    out = {'epcg_file': E.__file__, 'epcg_sha256': sha256(E.__file__), 'runs': {}}
    for name, path in P1_CFG.items():
        prm = json.loads(path.read_text())['flags']
        for room, nz, sc in P1_CELLS:
            r = D.P.run(R.cfg_for(room, nz, sc), 300, 'E-PCG-F', dict(prm), R.TT, None if sc.startswith('S8') else D.CH)
            h = lambda a: hashlib.sha256(np.asarray(a, float).tobytes()).hexdigest()
            out['runs'][f'{name}|{room}|{nz}|{sc}'] = {'tp': h(r['total_power']), 'up': h(r['uncontrolled_power']),
                                                       'flops': h(r.get('flop_hist') or []),
                                                       'resets': list(map(int, r['reset_hops'])),
                                                       'locs': list(map(int, r['loc_hist']))}
    Path(outfile).write_text(json.dumps(out, indent=1) + '\n')
    print(outfile, out['epcg_file'], len(out['runs']))


def p1cmp(a, b):
    A, B = json.loads(Path(a).read_text()), json.loads(Path(b).read_text())
    ref = hashlib.sha256(subprocess.run(['git', 'show', f'{REF_COMMIT}:src/ffanc_norm/epcg.py'], capture_output=True,
                                        cwd=ROOT, check=True).stdout).hexdigest()
    if A['epcg_sha256'] != ref:
        raise RuntimeError(f'first p1 file was not made with the epcg.py of {REF_COMMIT}')
    if B['epcg_sha256'] != sha256(EPCG_PY):
        raise RuntimeError('second p1 file was not made with the current epcg.py')
    if not A['runs'] or set(A['runs']) != set(B['runs']):
        raise RuntimeError('p1 files cover different or no runs')
    diff = [k for k in A['runs'] if A['runs'][k] != B['runs'][k]]
    print(f"p1: {len(A['runs'])} runs, {len(diff)} differ", diff)
    return not diff


P5_CELLS = [('A', 'ar1', 'S2 src 30cm'), ('A', 'harmonic', 'S2 src 30cm'), ('A', 'harmonic', 'R2 rig 30cm'),
            ('A', 'ar1', 'S8 stationary')]
EXTRA_CELLS = [('A', 'harmonic', 'W60 src 60cm'), ('B', 'harmonic', 'S2 src 30cm'), ('C', 'harmonic', 'R2 rig 30cm'),
               ('A_snr10', 'ar1', 'S2 src 30cm')]           # descriptive only (C R2: v2 fails as well, known)


def smoke():
    rows = []
    for cells, kind in ((P5_CELLS, 'p5'), (EXTRA_CELLS, 'descriptive')):
        for room, nz, sc in cells:
            a, b = one('v2', room, nz, sc, 300), one('v3', room, nz, sc, 300)
            ma, mb = R.metrics_of(a), R.metrics_of(b)
            rows.append({'kind': kind, 'cell': [room, nz, sc], 'up_equal': same_up(a, b), 'hops': [len(a['up']), len(b['up'])],
                         'v2': ma, 'v3': mb, 'finite': bool(np.all(np.isfinite(b['tp']))),
                         'cost_ratio': b['flops_max'] / a['flops_max'], 'events_v2': len(a['detections']),
                         'events_v3': len(b['detections'])})
            print(rows[-1], flush=True)
    p5 = [r for r in rows if r['kind'] == 'p5']
    ok = all(r['up_equal'] and r['finite'] and r['v3']['fail'] == 0 for r in p5)
    PRE.mkdir(parents=True, exist_ok=True)
    (PRE / 'smoke.json').write_text(json.dumps({'p5_pass': ok, 'rows': rows}, indent=1) + '\n')
    print('p5:', 'pass' if ok else 'FAIL')
    return ok


def _walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from _walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v)


def p6():
    """Rule 13 §1.1: no record with a seed in 900-939 anywhere under results/, and no v3 (adapt='nested') record with a
    seed in 480-519, 800-839 or 600-619 (a pre-gate check). Parses every .json, .jsonl and .jsonl.gz file."""
    try:
        one('v3', 'A', 'ar1', 'S8 stationary', 900)
        raise RuntimeError('one() accepted seed 900')
    except ValueError:
        pass
    holdout, forbid = set(range(900, 940)), set(range(480, 520)) | set(range(800, 840)) | set(range(600, 620))
    hits, errors, n = [], [], 0
    for f in sorted((ROOT / 'results').rglob('*')):
        if not f.is_file() or not f.name.endswith(('.json', '.jsonl', '.jsonl.gz')):
            continue
        n += 1
        try:
            raw = gzip.decompress(f.read_bytes()) if f.name.endswith('.gz') else f.read_bytes()
            text = raw.decode()
            objs = ([json.loads(l) for l in text.splitlines() if l.strip()] if '.jsonl' in f.name else [json.loads(text)])
        except Exception as exc:
            errors.append(f'{f}: {exc.__class__.__name__}')
            continue
        for o in objs:
            for d in _walk(o):
                sd = d.get('seed')
                if not isinstance(sd, int) or isinstance(sd, bool):
                    continue
                prm = d.get('prm') or d.get('flags') or {}
                if sd in holdout or (isinstance(prm, dict) and prm.get('adapt') == 'nested' and sd in forbid):
                    hits.append((str(f.relative_to(ROOT)), sd)); break
    print(f'p6: {n} files parsed, {len(errors)} unreadable, hits: {hits[:10] or "none"}')
    for e in errors[:20]:
        print('  unreadable:', e)
    return not hits and not errors


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'p1':
        p1(sys.argv[2])
    elif cmd == 'p1cmp':
        sys.exit(0 if p1cmp(sys.argv[2], sys.argv[3]) else 1)
    elif cmd == 'smoke':
        sys.exit(0 if smoke() else 1)
    elif cmd == 'p6':
        sys.exit(0 if p6() else 1)
    elif cmd == 'check':
        print(check())
    elif cmd == 'run':
        run(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == 'summary':
        summary()
    else:
        raise SystemExit(__doc__)
