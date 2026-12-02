"""Rule 17c fixed anchored-ridge grid, using development seeds only."""
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import time

import numpy as np

import revision17_pipeline as r17

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/r17c'
RULE = ROOT / 'docs/current/REVISION_RULE_17c.md'
RULE_HASH = 'bff76821fc339435208b8b1e75447022f2e39baa85a61d7074e7cb6dd1925cae'
GRID = (.01,.03,.1,.3,1.,3.,10.,30.)
SEEDS = range(600,620)
CELLS = tuple(('A',noise,scenario) for noise in ('ar1','harmonic')
              for scenario in ('S2 src 30cm','S5 src 30cm cont','R2 rig 30cm','S8 stationary'))


def setup():
    fixed = RULE.with_suffix('.md.sha256').read_text().split()[0]
    if fixed != RULE_HASH or hashlib.sha256(RULE.read_bytes()).hexdigest() != RULE_HASH:
        raise ValueError('Rule 17c hash mismatch')
    r17.rules()
    r17.committed(r17.CONFIG)
    r17.cells()
    return r17.environment()


def powers(cfg, seed, cell):
    return np.asarray(r17.execute(cfg,seed,'fixed_binwise',{'mu':0.},cell[2])['uncontrolled_power'],dtype='<f8')


def run(cfg, up, cell, seed, gamma):
    start = time.monotonic()
    kind, base = r17.flags(include_d=False)[r17.PROPOSED]
    name = 'proposed' if gamma is None else 'abl_anchor_ridge'
    params = dict(base) if gamma is None else dict(base, ns_anchor_ridge=gamma)
    with r17.Meter() as meter:
        raw = r17.execute(cfg,seed,kind,params,cell[2])
    rec = r17.measure(raw,name,params,cell,seed,up)
    hops = np.array([r['total'] for r in meter.rows])
    if not len(hops) or len(hops) != len(rec['tp']) or not np.isfinite(hops).all():
        raise ValueError(f'inconsistent FLOP trace: {cell}/{seed}/{gamma}')
    flops = hops+r17.common_fft(cfg,len(hops))
    return dict(rec, detections=r17.previous.R.epcg_events(raw), flops_mean=float(flops.mean()),
                flops_max=float(flops.max()), adaptation_mean=float(hops.mean()),
                adaptation_max=float(hops.max()), wall_s=time.monotonic()-start)


def tune_job(job):
    cell, seed, gammas = job
    if seed not in SEEDS or cell not in CELLS:
        raise ValueError('outside Rule 17c tuning domain')
    start = time.monotonic()
    cfg = r17.cfg_for(cell)
    up = powers(cfg,seed,cell)
    elapsed = time.monotonic()-start
    rows = []
    for gamma in gammas:
        rec = run(cfg,up,cell,seed,gamma)
        keep = ('A1','A2','fail','flag_stable','detections','flops_mean','flops_max',
                'adaptation_mean','adaptation_max','wall_s')
        row = {k:rec[k] for k in keep}
        if cell[2].startswith('S8'):
            del row['A1'],row['A2']
        rows.append(dict(row,cell=list(cell),seed=seed,gamma=gamma,reference_wall_s=elapsed))
    return rows


def complete(pool, gammas, done, path):
    tasks = []
    for seed in SEEDS:
        for cell in CELLS:
            missing = tuple(g for g in gammas if (cell,seed,g) not in done)
            if missing:
                tasks.append((cell,seed,missing))
    with path.open('a') as out:
        for rows in pool.imap_unordered(tune_job,tasks):
            for row in rows:
                key = tuple(row['cell']),row['seed'],row['gamma']
                done[key] = row
                out.write(json.dumps(row,allow_nan=False)+'\n')
            out.flush()
    print(f'completed grid {gammas}: {len(done)} runs',flush=True)


def summarize(gammas, done):
    table = []
    for gamma in [None,*sorted(gammas)]:
        rows = [done[c,s,gamma] for c in CELLS for s in SEEDS]
        by_cell = []
        for cell in CELLS:
            group = [r for r in rows if tuple(r['cell']) == cell]
            stationary = cell[2].startswith('S8')
            item = dict(cell=list(cell),failures=sum(r['fail'] for r in group),
                        flops_mean=float(np.mean([r['flops_mean'] for r in group])),
                        flops_max=max(r['flops_max'] for r in group))
            if stationary:
                item['alarms'] = sum(len(r['detections']) for r in group)
            else:
                item.update({k:float(np.median([r[k] for r in group])) for k in ('A1','A2')})
            by_cell.append(item)
        changing = [r for r in by_cell if 'A1' in r]
        table.append(dict(gamma=gamma, cells=by_cell,
                          A1=float(np.mean([r['A1'] for r in changing])),
                          A2=float(np.mean([r['A2'] for r in changing])),
                          failures=sum(r['fail'] for r in rows),
                          s8_alarms=sum(r.get('alarms',0) for r in by_cell),
                          flops_mean=float(np.mean([r['flops_mean'] for r in rows])),
                          flops_max=max(r['flops_max'] for r in rows)))
    return table


def pick(table, metric='A1'):
    eligible = [r for r in table if r['gamma'] is not None]
    minimum = min(r[metric] for r in eligible)
    return max(r['gamma'] for r in eligible if r[metric]-minimum < .02)


def write_summary(payload):
    r17.write_json(OUT/'tune_summary.json',payload)
    lines = ['# Rule 17c 固定リッジ調整', '',
             '部屋 A、seed 600–619。A1/A2 は急変・連続移動の6セルで中央値を求め、セルを等重みで平均。失敗は既存の規則で 0 dB。S8 は警報数を記録し、選定指標には含めない。',
             '演算量は Rule 17 の統一計数（適応＋共通）の run 平均と観測最大。', '',
             f"選択 γ = {payload['selected_gamma']:g}。拡張 = {payload['expanded']}。最終端点 = {payload['final_boundary']}。", '',
             '| γ | A1 [dB] | A2 [dB] | 失敗 | S8 警報 | 平均 FLOP | 最大 FLOP |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for r in payload['table']:
        name = '提案法' if r['gamma'] is None else f"{r['gamma']:g}"
        lines.append(f"| {name} | {r['A1']:.5f} | {r['A2']:.5f} | {r['failures']} | {r['s8_alarms']} | "
                     f"{r['flops_mean']:.0f} | {r['flops_max']:.0f} |")
    lines += ['', '## セル別', '',
              '| γ | 雑音 | シナリオ | A1 [dB] | A2 [dB] | 失敗 | 警報（S8） | 平均 FLOP | 最大 FLOP |',
              '|---|---|---|---:|---:|---:|---:|---:|---:|']
    for r in payload['table']:
        name = '提案法' if r['gamma'] is None else f"{r['gamma']:g}"
        for c in r['cells']:
            a1,a2 = (f"{c[k]:.5f}" if k in c else '—' for k in ('A1','A2'))
            lines.append(f"| {name} | {c['cell'][1]} | {c['cell'][2]} | {a1} | {a2} | {c['failures']} | "
                         f"{c.get('alarms','—')} | {c['flops_mean']:.0f} | {c['flops_max']:.0f} |")
    (OUT/'tune_summary.md').write_text('\n'.join(lines)+'\n')


def main():
    meta = setup()
    OUT.mkdir(parents=True,exist_ok=True)
    log = OUT/'tune.jsonl'
    done = {}
    for row in r17.read_jsonl(log) if log.exists() else ():
        key = tuple(row['cell']),row['seed'],row['gamma']
        if key in done or key[0] not in CELLS or key[1] not in SEEDS:
            raise ValueError(f'invalid tuning cache row: {key}')
        done[key] = row
    gammas = list(GRID)
    expanded = []
    r17.clear_numba()
    with Pool(2) as pool:
        complete(pool,[None,*gammas],done,log)
        table = summarize(gammas,done)
        initial = chosen = pick(table)
        for _ in range(3):
            if chosen == min(gammas):
                neighbor = chosen/3
            elif chosen == max(gammas):
                neighbor = chosen*3
            else:
                break
            expanded.append(neighbor)
            gammas.append(neighbor)
            complete(pool,[neighbor],done,log)
            table = summarize(gammas,done)
            chosen = pick(table)
    if len(done) != len(CELLS)*len(SEEDS)*(1+len(gammas)):
        raise ValueError('tuning log includes unapproved candidates')
    write_summary(dict(rule_sha256=RULE_HASH,provenance=meta,selected_gamma=chosen,
                       initial_selected=initial,expanded=expanded,
                       final_boundary=chosen in (min(gammas),max(gammas)),table=table))


if __name__ == '__main__':
    main()
