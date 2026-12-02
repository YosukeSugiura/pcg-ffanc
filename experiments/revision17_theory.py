"""Rule 17 §5: V1 and V2 on the 1000-1039 records (definitions: Rule 16_THEORY, Rule 16d §4).

python experiments/revision17_theory.py run OUT.jsonl SEED0 SEED1   (one JSON line per cell and seed)
python experiments/revision17_theory.py summary OUT1.jsonl [OUT2.jsonl ...]

Cells: E-SW (8 cells of Rule 17) and E-A S1, S2 x 2 noises (4 cells). The proposed method is run
again with the first detection captured; T_d = stop of the detection hop, w0 = the anchor fixed at
the event start. The implementation side calls the nested solve once on B_k = [T_d, T_d + n_k)
with the same w0 (no warm start).
The rerun may differ slightly from the main record when the CPU differs; each run records the largest
per-hop deviation of the residual power from the main record and whether T_d matches its first detection.
"""
import copy
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'experiments')]
import revision17_pipeline as r17                      # noqa: E402
import revision16_theory as t16                        # noqa: E402
from ffanc_norm.epcg import EPCG                       # noqa: E402

M = 512
ORDERS = (64, 128, 256, 512)
DIMS = (64, 64, 128, 256)


def cells():
    c = r17.cells()
    extra = [cell for cell in c['E-A'] if cell[2] in ('S1 src 10cm', 'S2 src 30cm')]
    return list(c['E-SW']) + extra


def intervals(td, w0, x, d, ep0):
    from scipy.linalg import qr
    X = np.lib.stride_tricks.sliding_window_view(np.pad(x, (M - 1, 0)), M)[:, ::-1]
    full, df = X[td:], d[td:]
    wstar = np.linalg.lstsq(full, -df, rcond=None)[0]
    err = df + full @ wstar
    sigma = float(err @ err) / (len(df) - M)
    rows = []
    for k in range(4):
        n = 1024 + 1024 * k
        if td + n > len(d):
            continue
        B, y = X[td:td + n], d[td:td + n]
        r0 = y + B @ w0
        bs = []
        for m in ORDERS:
            v = np.zeros(M); v[:m] = np.linalg.lstsq(B[:, :m], -r0, rcond=None)[0]; bs.append(v)
        res = r0 + B @ bs[-1]; s2 = float(res @ res) / (n - M)
        w, prev = w0.copy(), np.zeros(M)
        for dim, b in zip(DIMS, bs):
            delta = b - prev; power = float(np.linalg.norm(B @ delta) ** 2)
            w += (max(0., 1 - dim * s2 / power) if power > 0 else 0.) * delta; prev = b
        mu = B @ (w0 - wstar)
        Q, _ = qr(B, mode='economic', check_finite=False)
        p = Q.T @ mu
        t = np.array([p[a:b] @ p[a:b] for a, b in ((0, 64), (64, 128), (128, 256), (256, 512))])
        dims = np.array(DIMS, float)
        oracle = float(np.sum(t * dims * sigma / (t + dims * sigma)))
        bound = oracle + sigma * (4 * len(DIMS) + 2 * M / (n - M - 2))
        loss = float(np.linalg.norm(B @ (w - wstar)) ** 2)
        # implementation: same w0 and B_k, one nested solve without warm start
        ep = EPCG(copy.deepcopy(ep0.cfg))
        ep.xf = x[:td + n].copy(); ep.dh = d[:td + n].copy(); ep.stop = td + n
        _, rB, pB, eB = ep._segment_stats(td, td + n)
        ev = copy.deepcopy(ep0.ev_start)
        ev.update(tauB=td, w0=w0.copy(), rB=rB, pB=pB, eB=eB, b={}, mtop_prev=None, wBf=None)
        ep.ev = ev
        wi = ep._nested_solve()
        li = float(np.linalg.norm(B @ (wi - wstar)) ** 2)
        rows.append(dict(k=k, n=n, L=loss, R_star=oracle, U=bound, sigma2=sigma, nu=n - M, L_impl=li,
                         implementation_db=float(10 * np.log10(li / loss))))
    return rows


def run(out, s0, s1):
    meta = r17.environment(); r17.rules()
    fixed = r17.flags(include_d=False)
    kind, prm = fixed[r17.PROPOSED]
    main = {}
    for path in sorted((r17.OUT / 'shards').glob('*/*.jsonl')):
        if path.parent.name not in ('E-SW', 'E-A'):
            continue
        for entry in r17.read_jsonl(path):
            rec = next(r for r in entry['records'] if r['method'] == r17.PROPOSED)
            main[(tuple(entry['cell']), entry['seed'])] = rec
    with open(out, 'a') as stream:
        for seed in range(s0, s1):
            r17.guard(seed, evaluation=True)
            for cell in cells():
                captures = []
                old = EPCG._start_event

                def capture(self, tau, start, stop):
                    old(self, tau, start, stop)
                    if not captures:
                        self.ev_start = copy.deepcopy(self.ev)
                        captures.append((self, int(stop), self.ev['w0'].copy()))
                EPCG._start_event = capture
                try:
                    raw = r17.execute(r17.cfg_for(cell), seed, kind, prm, cell[2])
                finally:
                    EPCG._start_event = old
                tp = np.asarray(raw['total_power'], float)
                ref = np.asarray([np.nan if v is None else v for v in main[(cell, seed)]['tp']], float)
                with np.errstate(divide='ignore', invalid='ignore'):
                    dev = float(np.nanmax(np.abs(10 * np.log10(tp / ref)))) if len(tp) == len(ref) else None
                det = main[(cell, seed)].get('detections') or []
                row = dict(cell=list(cell), seed=seed, trace_max_abs_db_vs_main=dev, cpu=meta['cpu'],
                           main_first_stop=int(det[0][0]) if det else None)
                if not captures:
                    row.update(detected=False, T_d=None, intervals=[])
                else:
                    ep, td, w0 = captures[0]
                    row.update(detected=True, T_d=td, intervals=intervals(td, w0, ep.xf.copy(), ep.dh.copy(), ep))
                stream.write(json.dumps(row) + '\n'); stream.flush()


def summary(paths):
    rows = [json.loads(l) for p in paths for l in open(p)]
    by = {}
    for r in rows:
        for iv in r['intervals']:
            by.setdefault((tuple(r['cell']), iv['k']), []).append(iv)
    out = []
    for (cell, k), ivs in sorted(by.items()):
        L, R, U = (np.array([iv[a] for iv in ivs]) for a in ('L', 'R_star', 'U'))
        diff = L - U; se = float(diff.std(ddof=1) / np.sqrt(len(diff))) if len(diff) > 1 else float('nan')
        seL = float(L.std(ddof=1) / np.sqrt(len(L))) if len(L) > 1 else float('nan')
        imp = np.array([iv['implementation_db'] for iv in ivs])
        out.append(dict(cell=list(cell), k=k, n_runs=len(ivs), mean_L=float(L.mean()), mean_R_star=float(R.mean()),
                        mean_U=float(U.mean()), ratio=float((L.mean() - R.mean()) / (U.mean() - R.mean())),
                        exceed_L_se=bool(L.mean() > U.mean() + 3 * seL), mean_L_minus_U=float(diff.mean()),
                        se_L_minus_U=se, exceed_paired_3se=bool(diff.mean() > 3 * se), mean_positive=bool(diff.mean() > 0),
                        v2_median_db=float(np.median(imp)), v2_min_db=float(imp.min()), v2_max_db=float(imp.max())))
    detected = sum(r['detected'] for r in rows)
    devs = [r['trace_max_abs_db_vs_main'] for r in rows if r['trace_max_abs_db_vs_main'] is not None]
    same_td = sum(r['detected'] and r['main_first_stop'] == r['T_d'] for r in rows)
    return dict(runs=len(rows), detected=detected, undetected=len(rows) - detected, first_detection_same_as_main=same_td,
                main_detected=sum(r['main_first_stop'] is not None for r in rows),
                trace_max_abs_db_vs_main=max(devs) if devs else None,
                counts=dict(cells_k=len(out), exceed_L_se=sum(o['exceed_L_se'] for o in out),
                            exceed_paired_3se=sum(o['exceed_paired_3se'] for o in out),
                            mean_positive=sum(o['mean_positive'] for o in out)),
                table=out)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    else:
        s = summary(sys.argv[2:])
        print(json.dumps({k: v for k, v in s.items() if k != 'table'}, indent=2))
        Path(r17.OUT / 'theory').mkdir(parents=True, exist_ok=True)
        r17.write_json(r17.OUT / 'theory' / 'summary.json', s)
