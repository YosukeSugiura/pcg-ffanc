"""R1 (docs/current/OPT_PLAN_2026-11-23.md): the order-m operator on a short FFT equals the masked 2M operator."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from ffanc_norm.epcg import EPCG, EPCGConfig


def _model(seed=1, nh=60):
    rng = np.random.default_rng(seed)
    ep = EPCG(EPCGConfig(M=512, H=128))
    x = np.convolve(rng.standard_normal(nh * 128 + 600), [1.0, 0.9, 0.5], 'same')[:nh * 128]
    ep.xf = x; ep.dh = rng.standard_normal(x.size); ep.stop = x.size
    return ep, rng


def test_order_operator_matches_masked_full_operator():
    ep, rng = _model()
    M, n2 = 512, 1024
    for tB in (0, 640, 3000, 5000):
        _, rB, _, _ = ep._segment_stats(tB, ep.stop)
        CB = ep._circ(rB); edges = [(1.0, tB)]
        for m in (5, 64, 100, 128, 256, 333, 511):
            u = np.zeros(M); u[:m] = rng.standard_normal(m)
            full = ep.fft.irfft(ep._apply(CB, edges, ep.fft.rfft(u, n2)), n2)[:m]
            ctx = ep._ord_ctx(m, rB, edges)
            short = ep._ord_apply(ctx, u[:m])
            rel = np.max(np.abs(short - full)) / np.max(np.abs(full))
            assert rel < 1e-10, (tB, m, rel)


def test_stage2_short_cv_matches():
    ep, rng = _model(2)
    M = 512
    ep.tJ = ep.stop - 6 * 128
    _, rJ, _, _ = ep._segment_stats(ep.tJ, ep.stop)
    lag = np.arange(128); gam = 0.8 ** lag * (1.0 - lag / 128.0)       # Bartlett-tapered AR(1) autocovariance (PSD)
    g = rng.standard_normal(M)
    q = []
    for flag in (False, True):
        ep.cfg.sw_cv_short = flag
        q.append(ep._sandwich_q(g, gam, ep._circ(rJ), 16))
    # the product C v agrees to ~1e-15; 16 CG iterations on the weakly regularized system amplify it to ~1e-8
    assert abs(q[1] - q[0]) / abs(q[0]) < 1e-6, q
