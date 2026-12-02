"""Opt-in Rule 16b rows; no parameter is selected by this module."""
import numpy as np
from revision9_cusum import CUSUM


def secondary_model(s, seed, epsilon):
    epsilon = float(epsilon)
    if not np.isfinite(epsilon) or epsilon < 0:
        raise ValueError('epsilon must be finite and nonnegative')
    if epsilon == 0:
        return s.copy()
    n = np.random.Generator(np.random.PCG64(int(seed) + 52711)).standard_normal(len(s))
    return s + epsilon * np.linalg.norm(s) * n / np.linalg.norm(n)


class DetectorRow:
    def __init__(self, params, m, hop):
        self.kind = int(params['r16b_d'])
        if self.kind not in (1, 2, 3, 4):
            raise ValueError('unknown D row')
        self.mu = float(params.get('mu', 0))
        self.hi = float(params.get('mu_hi', self.mu))
        self.k = int(params.get('K', 0))
        if self.kind != 3 and (self.k <= 0 or self.hi < self.mu):
            raise ValueError('explicit mu_hi >= mu and K > 0 required')
        self.until = -1
        self.slow = np.zeros(m)
        self.fast = np.zeros(m)
        self.was_fast = False
        self.log = []
        self.alarm = False
        self.cusum = CUSUM(float(params.get('cusum_h',5.)), int(params.get('cusum_k',32)), hop) if self.kind == 4 else None

    def observe(self, b, stop, residual, events):
        self.alarm = False
        if self.kind == 4:
            tau = self.cusum.update(float(residual @ residual), len(residual), b)
            self.alarm = tau is not None
        else:
            self.alarm = any(int(st) == stop for st, tau in events)
        if self.alarm:
            self.until = b + self.k
        active = b < self.until
        if self.kind == 2 and self.was_fast and not active:
            self.slow = self.fast.copy()
        self.was_fast = active
        self.log.append({'hop': b, 'alarm': self.alarm, 'boost': active})

    def update(self, w, b, xf, history, dhat, error, start, stop, den, gradient, fir):
        if self.kind == 2:
            slow_error = dhat[start:stop] + fir(xf, self.slow, start, stop)
            fast_error = dhat[start:stop] + fir(xf, self.fast, start, stop)
            self.slow = self.slow - self.mu * gradient(history, slow_error, den, len(w))
            self.fast = self.fast - self.hi * gradient(history, fast_error, den, len(w))
            return (self.fast if b < self.until else self.slow).copy()
        mu = self.hi if b < self.until else self.mu
        return w - mu * gradient(history, error, den, len(w))
