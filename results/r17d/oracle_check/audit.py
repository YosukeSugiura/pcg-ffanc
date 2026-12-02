"""Audit saved oracle pairs; --trace adds two diagnostic replays, with no new evaluation."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO/'experiments'))
import revision17d_eval as e
import revision17d_summary as s
from ffanc_norm.epcg import EPCG

OUT = Path(__file__).resolve().parent
R = REPO/'results/r17d'
KEY = 'E-A', ('A', 'ar1', 'S2 src 30cm'), 1000


def key(row):
    return row['set'], tuple(row['cell']), row['seed']


def records(row):
    return {r['method']:r for r in row['records']}


def saved():
    layout = e.oracle_cells()
    old = e.load_donors(REPO/'results/r17/shards', layout)
    regular = {key(r):s.replace(old[key(r)], r['records'])
               for n in layout for p in (R/'eval'/n).glob('part*.jsonl')
               for r in e.r17.read_jsonl(p) if tuple(r['cell']) in layout[n]}
    forced = {key(r):r for p in (R/'oracle').glob('part*.jsonl') for r in e.r17.read_jsonl(p)}
    assert len(regular) == len(forced) == 400 and regular.keys() == forced.keys()
    totals = defaultdict(lambda: [0,0,0,0])
    transitions = []
    for k, row in sorted(forced.items()):
        a, b = records(regular[k]), records(row)
        for m in e.ORACLE_METHODS:
            pre, post = a[m]['fail'], b[m]['fail']
            counts = totals[(*k[:2],m)]
            counts[0] += pre
            counts[1] += post
            counts[2] += int(not pre and post)
            counts[3] += int(pre and not post)
            if pre != post:
                transitions.append(dict(set=k[0],cell=k[1],seed=k[2],method=m,own=pre,oracle=post,
                    own_alarms=a[e.r17.PROPOSED]['detections'],oracle_restart=b[m]['restart_hops'],
                    own_stable=a[m]['flag_stable'],oracle_stable=b[m]['flag_stable'],
                    own_hops=len(a[m]['tp']),oracle_hops=len(b[m]['tp'])))
    flags = [dict(set=n, cell=c, method=m, own=v[0], oracle=v[1], added=v[2], recovered=v[3])
             for (n,c,m),v in totals.items()]
    assert sum(r['oracle'] for r in flags) == 460
    pair = {}
    for mode,row in [('own',regular[KEY]),('oracle',forced[KEY])]:
        rows = records(row)
        events = rows[e.r17.PROPOSED]['detections']
        pair[mode] = dict(events=events, methods={m:dict(
            A1=rows[m]['A1'], A2=rows[m]['A2'], fail=rows[m]['fail'],
            restart_hops=rows[m]['restart_hops'],
            parameters=rows[m]['prm'],
            replay=[dict(stop=stop, tau=tau, warm_as_of=stop-128,
                         replay_samples=stop-tau,
                         hybrid_end=tau+rows[m]['prm']['hybrid'] if 'hybrid' in rows[m]['prm'] else None)
                    for stop,tau in events] if m in e.r17.L2 else None,
        ) for m in (e.r17.PROPOSED,*e.r17.L2)})
    e.r17.write_json(OUT/'saved_audit.json',dict(case=KEY, pair=pair, failure_counts=flags, failure_transitions=transitions))
    return regular[KEY],forced[KEY]


def trace(pair, output_name):
    def digest(x):
        return hashlib.sha256(np.asarray(x,dtype='<f8').tobytes()).hexdigest()

    begin = EPCG._start_event
    nested = EPCG._nested_solve
    output = {}
    for mode, entry in zip(('own','oracle'),pair,strict=True):
        row = records(entry)[e.r17.PROPOSED]
        events, hops = [], []

        def event(self, tau, start, stop):
            pre = [z[1] for z in self.pe if z[0]+self.cfg.H <= tau]
            t0, e0 = self.t0,self.e0
            begin(self,tau,start,stop)
            ev = self.ev
            events.append(dict(tau=tau,start=start,stop=stop,t0_before=t0,t0=self.t0,
                               nA=ev['nA0'],B_start=ev['tauB'],past_hops=len(pre), past_sha256=digest(pre),
                               sA2=ev['sA2'],e0=e0,wA_norm=float(np.linalg.norm(ev['wA'])),
                               wA_sha256=digest(ev['wA']),anchor_prev=self.cfg.anchor_prev,
                               fixes_1028=self.cfg.fixes_1028,sw_refine=self.cfg.sw_refine,
                               detect=self.cfg.detect))

        def solve(self, *args, **kwargs):
            value = nested(self,*args,**kwargs)
            log = self.ns_hist[-1]
            if len(hops) < 9:
                hops.append(dict(log,B_start=self.ev['tauB'],m_top=min(self.cfg.M,log['nB']//2)))
            return value

        with patch.object(EPCG,'_start_event',event), patch.object(EPCG,'_nested_solve',solve):
            raw = e.r17.execute(e.r17.cfg_for(KEY[1]),KEY[2],'E-PCG-F',
                                dict(row['prm'],ns_log=True),KEY[1][2])
        diff = np.asarray(raw['total_power'])-np.asarray(row['tp'])
        output[mode] = dict(events=events,first_nested_hops=hops,
                            diagnostic_events=e.r17.previous.R.epcg_events(raw),
                            saved_events=row['detections'],
                            max_abs_residual_power_difference=float(np.max(np.abs(diff))),
                            diagnostic_provenance=e.r17.environment())
    e.r17.write_json(OUT/output_name,output)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trace',action='store_true')
    parser.add_argument('--trace-output',default='diagnostic_trace.json')
    args=parser.parse_args()
    pair=saved()
    if args.trace:
        trace(pair,args.trace_output)
