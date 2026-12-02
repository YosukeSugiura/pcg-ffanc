"""Method v3 (adapt='nested', docs/current/V3_SPEC_2026-11-12.md §5).

t1: with the default adapt the controller trajectories are bit-identical to the code before v3 (fixture recorded from
    commit 32821e4 by `python tests/test_v3_nested.py make-ref`, BEFORE epcg.py was changed). Synthetic data, M = 64:
    main configuration, forced events (incl. a detection inside an event), no detector, adapt='weight' defaults,
    stationary.
t2: with solver='exact' the nested solution (D_j, lambda_j, sigma^2, w) equals a dense computation from the raw rows
    (both segment modes, the extra full-order branch M + H < n_B < 2M, the full-order top, a detection inside an event).
t3: segment B statistics; degenerate case lambda = 1 (s2 = 0) gives the order-m_top LS with the tail at w0.
t4: with ns_bstart='detect' the controller after T_d does not depend on d_hat in [tau_hat, T_d) (exact solver).
t5: on the detection hop (n_B = 0, 'detect') the controller is w0; 'hyb' target = nested estimate on [tau_hat, T_d).
t6: ns_log on/off gives bit-identical trajectories and flops.
t7: invalid combinations raise ValueError.
"""
import json, sys
from pathlib import Path
import numpy as np
import pytest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from ffanc_norm.epcg import EPCG, EPCGConfig  # noqa: E402

REF = ROOT / 'tests' / 'data' / 'v3_ref_32821e4.npz'
MAIN = json.loads((ROOT / 'results/final_dev/final_config_core_main.json').read_text())['flags']
M, H, NH, CH = 64, 16, 160, 80          # taps, hop, hops, change hop


def data(seed=0, change=True, gain=1.0):
    rng = np.random.default_rng(seed)
    n = NH * H
    e = rng.standard_normal(n + 500)
    x = np.zeros_like(e)
    for t in range(1, len(e)):
        x[t] = 0.9 * x[t - 1] + e[t]
    x = x[500:]
    env = np.exp(-np.arange(M) / 12.0)
    wA = rng.standard_normal(M) * env
    wB = wA + gain * rng.standard_normal(M) * env if change else wA.copy()
    xp = np.concatenate([np.zeros(M - 1), x])
    X = np.lib.stride_tricks.sliding_window_view(xp, M)[:, ::-1]
    d = np.where(np.arange(n) < CH * H, -X @ wA, -X @ wB) + 0.05 * rng.standard_normal(n)
    return x, d


def traj(kw, seed=0, change=True, force=None):
    """Run hop by hop; force = (hop index, tau) forces an external event in that hop."""
    x, d = data(seed, change)
    ep = EPCG(EPCGConfig(M=M, H=H, **kw))
    W, F = [], []
    for h in range(NH):
        if force is not None and h == force[0]:
            ep.force_tau = force[1]
        f0 = ep.fft.flops()
        W.append(ep.update(x[h * H:(h + 1) * H], d[h * H:(h + 1) * H]).copy())
        F.append(ep.fft.flops() - f0)
    return {'w': np.array(W), 'flops': np.array(F), 'resets': np.array(ep.resets, float),
            'locs': np.array(ep.locs, float), 'scores': np.array(ep.scores, float)}, ep


def cases():
    return {'main': (dict(MAIN), {}), 'main_forced': (dict(MAIN), {'force': (CH + 2, CH * H)}),
            'nodet': (dict(MAIN, detect=False), {}), 'weight_raw': (dict(adapt='weight', detect=True), {}),
            'stationary': (dict(MAIN), {'change': False})}


def make_ref():
    out = {}
    for name, (kw, opt) in cases().items():
        r, _ = traj(kw, **opt)
        for k, v in r.items():
            out[f'{name}/{k}'] = v
    REF.parent.mkdir(parents=True, exist_ok=True)
    np.savez(REF, **out)
    print('wrote', REF, len(out))


@pytest.mark.parametrize('name', list(cases()))
def test_t1_default_bit_identical(name):
    ref = np.load(REF)
    kw, opt = cases()[name]
    r, _ = traj(kw, **opt)
    for k, v in r.items():
        assert np.array_equal(v, ref[f'{name}/{k}']), (name, k)


NS = dict(MAIN, adapt='nested')
NSF = dict(NS, det_fa=1e-300)       # forced events only (no natural detection), for the algebra tests


def dense_nested(ep, info):
    """Dense recomputation of V3_SPEC §1.2 from the raw rows of B (ridge as in _exact_solve)."""
    c = ep.cfg; ev = ep.ev; tB, stop = ev['tauB'], ep.stop
    xp = np.concatenate([np.zeros(M - 1), ep.xf])
    X = np.lib.stride_tricks.sliding_window_view(xp, M)[:, ::-1][tB:stop]
    d = ep.dh[tB:stop]
    G = X.T @ X; p = X.T @ d; nB = stop - tB
    ridge = c.ridge * ev['rB'][0] + 1e-30
    w0 = ev['w0']; g0 = p + G @ w0
    mtop = min(M, nB // 2); ords = info['ords']
    assert ords[-1] == mtop
    bs = [np.zeros(M)]
    for m in ords:
        b = np.zeros(M); b[:m] = np.linalg.solve(G[:m, :m] + ridge * np.eye(m), -g0[:m]); bs.append(b)
    if info['src'] == 'B':
        # full-order LS of B; when the top order is M the implementation reuses w0 + b_J (ridge on the deviation)
        wB = w0 + bs[-1] if mtop >= M else np.linalg.solve(G + ridge * np.eye(M), -p)
        s2 = float(d @ d + 2 * wB @ p + wB @ G @ wB) / (nB - M)
    else:
        s2 = ev['sA2']
    w = w0.copy(); lam = []; Ds = []
    for j in range(1, len(bs)):
        dl = bs[j] - bs[j - 1]; D = float(dl @ G @ dl); dj = ords[j - 1] - (ords[j - 2] if j >= 2 else 0)
        la = 1.0 - min(1.0, dj * s2 / D) if D > 0 else 0.0
        w += la * dl; lam.append(la); Ds.append(D)
    assert all(d >= 5 for d in np.diff([0] + list(ords)))
    return w, lam, s2, Ds


T2 = [(CH + 4, 'detect', ()), (CH + 8, 'detect', ()), (CH + 9, 'detect', ()), (CH + 20, 'detect', ()),
      (CH + 3, 'tau', ()), (CH + 7, 'tau', ()), (CH + 16, 'detect', (CH + 10,))]


def run_forced(kw, stop_hop, extra=(), x=None, d=None):
    if x is None:
        x, d = data(0, True, 0.05)          # small change: not detected naturally, intermediate lambda_j
    ep = EPCG(EPCGConfig(M=M, H=H, **kw))
    for h in range(stop_hop):
        if h == CH + 2:
            ep.force_tau = CH * H
        if h in extra:
            ep.force_tau = (h - 1) * H + 5      # a later event, not on a hop boundary
        ep.update(x[h * H:(h + 1) * H], d[h * H:(h + 1) * H])
    return ep


@pytest.mark.parametrize('stop_hop,bstart,extra', T2)
def test_t2_exact_matches_dense(stop_hop, bstart, extra):
    ep = run_forced(dict(NSF, solver='exact', ns_log=True, ns_bstart=bstart), stop_hop, extra)
    assert ep.ev is not None and len(ep.resets) == 1 + len(extra)
    info = ep.ns_hist[-1]
    assert info['stop'] == ep.stop and len(info['ords']) >= 1
    w, lam, s2, Ds = dense_nested(ep, info)
    assert np.allclose(ep.w, w, rtol=1e-8, atol=1e-10 * np.max(np.abs(w)))
    assert np.allclose(info['lam'], lam, rtol=1e-8, atol=1e-10)
    assert np.allclose(info['D'], Ds, rtol=1e-8, atol=1e-12 * max(Ds))
    assert abs(info['s2'] - s2) <= 1e-8 * abs(s2)


def test_t2_covers_branches():
    srcs = set()
    for stop_hop, bstart, extra in T2:
        ep = run_forced(dict(NSF, solver='exact', ns_log=True, ns_bstart=bstart), stop_hop, extra)
        i = ep.ns_hist[-1]; srcs.add((i['src'], i['ords'][-1] == M))
    assert ('pre', False) in srcs and ('B', False) in srcs and ('B', True) in srcs


def test_t3_degenerate_lambda_one():
    ep = run_forced(dict(NSF, solver='exact', ns_var='pre'), CH + 4)
    ep.ev['sA2'] = 0.0                      # s2 = 0 -> lambda_j = 1: w = w0 + b_top
    x, d = data(0, True, 0.05); h = CH + 4
    ep.update(x[h * H:(h + 1) * H], d[h * H:(h + 1) * H])
    ev = ep.ev; tB = ev['tauB']
    xp = np.concatenate([np.zeros(M - 1), ep.xf])
    X = np.lib.stride_tricks.sliding_window_view(xp, M)[:, ::-1][tB:ep.stop]; dd = ep.dh[tB:ep.stop]
    G = X.T @ X; m = min(M, (ep.stop - tB) // 2); ridge = ep.cfg.ridge * ev['rB'][0] + 1e-30
    b = np.zeros(M); b[:m] = np.linalg.solve(G[:m, :m] + ridge * np.eye(m), -(X.T @ (dd + X @ ev['w0']))[:m])
    assert np.allclose(ep.w, ev['w0'] + b, rtol=1e-8, atol=1e-12)


def test_t4_independent_of_detection_samples():
    x, d = data(0, True, 0.05)
    d2 = d.copy(); d2[CH * H:(CH + 3) * H] += 0.3 * np.random.default_rng(5).standard_normal(3 * H)   # [tau_hat, T_d)
    kw = dict(NSF, solver='exact')
    a = [run_forced(kw, CH + k, x=x, d=d).w for k in (4, 6, 9)]
    b = [run_forced(kw, CH + k, x=x, d=d2).w for k in (4, 6, 9)]
    for u, v in zip(a, b):
        assert np.allclose(u, v, rtol=1e-10, atol=1e-12)
    c_ = run_forced(dict(kw, ns_bstart='tau'), CH + 6, x=x, d=d2).w        # control: 'tau' does depend on them
    assert not np.allclose(a[1], c_, rtol=1e-6)


def test_t5_hyb_target():
    ep = run_forced(dict(NSF, solver='exact', ns_log=True, ns_target='hyb'), CH + 3)
    tgt = [i for i in ep.ns_hist if i['kind'] == 'target'][-1]
    assert tgt['nB'] == 3 * H and np.array_equal(ep.w, ep.ev['w0'])
    ep2 = run_forced(dict(NSF, solver='exact', ns_bstart='tau'), CH + 3)     # same estimate, computed as a 'tau' hop
    assert np.allclose(ep.ev['w0'], ep2.w, rtol=1e-10, atol=1e-12)


@pytest.mark.parametrize('bstart', ['detect', 'tau'])
def test_t3_segment_b(bstart):
    x, d = data(0, True, 0.05)
    ep = EPCG(EPCGConfig(M=M, H=H, **dict(NSF, ns_bstart=bstart)))
    for h in range(CH + 6):
        if h == CH + 2:
            ep.force_tau = CH * H
        ep.update(x[h * H:(h + 1) * H], d[h * H:(h + 1) * H])
    ev = ep.ev
    assert ev['tauB'] == ((CH + 3) * H if bstart == 'detect' else CH * H)
    tB = ev['tauB']
    assert np.isclose(ev['eB'], float(ep.dh[tB:ep.stop] @ ep.dh[tB:ep.stop]), rtol=1e-10)
    xp = np.concatenate([np.zeros(M - 1), ep.xf])
    X = np.lib.stride_tricks.sliding_window_view(xp, M)[:, ::-1][tB:ep.stop]
    assert np.allclose(ev['pB'], X.T @ ep.dh[tB:ep.stop], rtol=1e-9, atol=1e-9)
    r = [float(ep.xf[tB:ep.stop] @ np.concatenate([np.zeros(max(0, l - tB)), ep.xf[max(tB - l, 0):ep.stop - l]])) for l in range(M)]
    assert np.allclose(ev['rB'], r, rtol=1e-9, atol=1e-9)


def test_t5_detection_hop_is_w0():
    x, d = data(0, True, 0.05)
    ep = EPCG(EPCGConfig(M=M, H=H, **NSF))
    for h in range(CH + 3):
        if h == CH + 2:
            ep.force_tau = CH * H
        w = ep.update(x[h * H:(h + 1) * H], d[h * H:(h + 1) * H])
    assert ep.ev is not None and ep.stop == ep.ev['tauB']
    assert np.array_equal(w, ep.ev['w0'])


def test_t6_log_does_not_change_trajectory():
    a, _ = traj(dict(NS), force=(CH + 2, CH * H))
    b, ep = traj(dict(NS, ns_log=True), force=(CH + 2, CH * H))
    for k in a:
        assert np.array_equal(a[k], b[k]), k
    assert len(ep.ns_hist) > 0


@pytest.mark.parametrize('bad', [dict(cg_auto=True), dict(fixes_1028=False), dict(branch_hops=4), dict(band='tree'),
                                 dict(ns_bstart='x'), dict(ns_target='x'), dict(ns_var='x'), dict(reg_eps=0.1),
                                 dict(ns_target='hyb', ns_bstart='tau'), dict(ns_grid=(8, 10)), dict(ns_grid=(3, 32)),
                                 dict(ns_grid=(32, 16)), dict(ns_grid=(32, 128))])
def test_t7_invalid(bad):
    with pytest.raises(ValueError):
        EPCG(EPCGConfig(M=M, H=H, **dict(NS, **bad)))


@pytest.mark.parametrize('kw', [dict(), dict(ns_grid=()), dict(ns_target='hyb'), dict(ns_bstart='tau'),
                                dict(ns_target='window', ns_var='pre')])
def test_nested_runs_with_detection(kw):
    r, ep = traj(dict(NS, **kw))
    assert np.all(np.isfinite(r['w']))
    assert len(ep.resets) >= 1                    # the synthetic change is detected


if __name__ == '__main__' and sys.argv[1:] == ['make-ref']:
    make_ref()
