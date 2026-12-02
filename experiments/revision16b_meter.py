"""Read-only categorization of EPCG's existing FFTCounter (no replay/solver change)."""
import inspect
import sys
from collections import defaultdict
from ffanc_norm.epcg import EPCG, fft_flops


class DetectorMeter:
    def __init__(self):
        lines, first = inspect.getsourcelines(EPCG._update_core)
        self.first = first
        self.lines = {first+i: line.strip() for i, line in enumerate(lines)}
        def find(text):
            return next(n for n, s in self.lines.items() if s.startswith(text))
        self.j = find('sg = self._segment_stats')
        self.stage1 = find('if c.detect and c.screen_fa')
        self.stage2 = find('if run_score:')
        self.end = find("if c.adapt in ('weight', 'nested'):")
        self.states = {}
        self.rows = []

    def tag(self, n):
        text = self.lines.get(n, '')
        if '_localize(start, stop)' in text:
            return 'localization'
        if self.stage2 <= n < self.end:
            return 'stage2'
        if self.stage1 <= n < self.stage2:
            return 'stage1'
        if self.j <= n < self.stage1:
            return 'window'
        return 'other'

    def trace(self, frame, event, arg):
        if frame.f_code is not EPCG._update_core.__code__:
            return None
        obj = frame.f_locals['self']
        if event == 'call':
            self.states[id(frame)] = [obj.fft.flops(), 'other', defaultdict(float)]
        state = self.states[id(frame)]
        value = obj.fft.flops()
        state[2][state[1]] += value-state[0]
        state[0] = value
        if event == 'line':
            state[1] = self.tag(frame.f_lineno)
            # The stage-1 covariance inverse FFT bypasses FFTCounter in the
            # frozen solver. Charge its identical public FFT formula here.
            if self.lines.get(frame.f_lineno,'').startswith('gm = np.fft.irfft'):
                state[2]['stage1'] += fft_flops(2*obj.cfg.H)
        elif event == 'return':
            row = {'stop': obj.stop, **{k: state[2][k] for k in ('window','stage1','stage2','localization')}}
            row['total'] = sum(row[k] for k in ('window','stage1','stage2','localization'))
            self.rows.append(row)
            del self.states[id(frame)]
        return self.trace

    def __enter__(self):
        self.previous = sys.gettrace()
        if self.previous is not None:
            raise RuntimeError('detector meter refuses an existing tracer')
        sys.settrace(self.trace)
        return self

    def __exit__(self, *exc):
        sys.settrace(self.previous)
