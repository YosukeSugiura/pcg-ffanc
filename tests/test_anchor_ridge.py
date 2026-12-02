"""Rule 17c fixed-ridge limits with the same nested PCG as the proposal."""
import numpy as np

from test_v3_nested import CH, M, NSF, run_forced


def test_small_ridge_matches_single_block_without_shrinkage():
    options = dict(NSF, ns_bstart='tau', ns_target='A', ns_grid=(), ns_log=True)
    for stop, atol in ((CH+3, 1e-5), (CH+12, 1e-9)):
        # Fixed-iteration projected PCG can amplify rounding near convergence.
        reference = run_forced(dict(options, ns_no_shrink=True), stop)
        match = run_forced(dict(options, ns_anchor_ridge=0.), stop)
        small = run_forced(dict(options, ns_anchor_ridge=1e-12), stop)
        np.testing.assert_array_equal(match.w, reference.w)
        np.testing.assert_allclose(small.w, reference.w, rtol=0., atol=atol)
        assert len(match.ns_hist[-1]['its']) == 1 and match.ns_hist[-1]['s2'] is None


def test_large_ridge_keeps_anchor_and_uses_mean_zero_lag_power():
    options = dict(NSF, ns_bstart='tau', ns_target='A', ns_log=True)
    exact = run_forced(dict(options, ns_anchor_ridge=0.), CH+3)
    ridge = run_forced(dict(options, ns_anchor_ridge=1e8), CH+3)
    anchor = ridge.ev['w0']
    n = ridge.stop-ridge.ev['tauB']
    top = min(M,n//2)
    assert np.linalg.norm(exact.w-anchor) > 1e-4
    assert np.linalg.norm(ridge.w-anchor) < 1e-6*np.linalg.norm(exact.w-anchor)
    np.testing.assert_array_equal(ridge.w[top:],anchor[top:])
    power = np.mean(ridge.xf[ridge.ev['tauB']:ridge.stop]**2)
    np.testing.assert_allclose(ridge.ev['rB'][0]/n, power, rtol=2e-14)
