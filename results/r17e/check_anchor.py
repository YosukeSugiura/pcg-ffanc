"""Verify the Rule 17e anchor on the single prescribed diagnostic case."""
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments'))
from revision17c_tune import powers, r17, run
from ffanc_norm.epcg import EPCG

CASE = ('A','ar1','S2 src 30cm')


def digest(w):
    return hashlib.sha256(np.asarray(w,dtype='<f8').tobytes()).hexdigest()


def main():
    r17.environment()
    r17.guard(1000,evaluation=True)
    cfg = r17.cfg_for(CASE)
    up = powers(cfg,1000,CASE)
    proposed = run(cfg,up,CASE,1000,None)
    old = next(row for row in r17.read_jsonl(ROOT/'results/r17c/eval_1000_1019.jsonl')
               if row['set']=='E-A' and tuple(row['cell'])==CASE and row['seed']==1000)['records'][0]
    fields = sorted((old.keys()|proposed.keys())-{'wall_s'})
    matches = {k:json.dumps(old[k])==json.dumps(proposed[k]) for k in fields}
    deltas = {k:proposed[k]-old[k] for k in ('A1','A2')}
    repeated = None
    if not all(matches.values()):
        repeated = run(cfg,up,CASE,1000,None)
        assert all(json.dumps(repeated[k])==json.dumps(proposed[k]) for k in fields)
        assert max(map(abs,deltas.values()))<=.01 and all(matches[k] for k in (
            'detections','fail','flag_stable','restart_hops','flops_mean','flops_max','adaptation_mean','adaptation_max'))

    output = {}
    for variant in (False,True):
        controls = {}
        events = []
        begin, fir = EPCG._start_event, r17.SIM.fir_window

        def capture_fir(x,w,start,stop):
            controls.setdefault((start,stop),np.array(w,copy=True))
            return fir(x,w,start,stop)

        def capture_event(self,tau,start,stop):
            begin(self,tau,start,stop)
            used = controls[(tau//128*128,tau//128*128+128)]
            events.append(dict(tau=tau,start=start,stop=stop,nA=self.ev['nA0'],
                               tauB=self.ev['tauB'],sA2=self.ev['sA2'],
                               anchor=digest(self.ev['wA']),applied=digest(used)))

        params = dict(proposed['prm'],anchor_prev=True) if variant else proposed['prm']
        with patch.object(EPCG,'_start_event',capture_event), patch.object(r17.SIM,'fir_window',capture_fir):
            raw = r17.execute(cfg,1000,'E-PCG-F',params,CASE[2])
        rec = r17.measure(raw,'abl_anchor_prev' if variant else 'proposed',params,CASE,1000,up)
        output['abl_anchor_prev' if variant else 'proposed'] = dict(
            events=events, A1=rec['A1'],A2=rec['A2'],fail=rec['fail'],
            pre_hop_power=rec['tp'][:63],parameters=params)
    a,b = output['proposed'],output['abl_anchor_prev']
    first, = b['events']
    assert (first['tau'],first['start'],first['stop'])==(7996,7936,8064)
    assert first['anchor']==first['applied'] and first['anchor']!=a['events'][0]['anchor']
    assert a['pre_hop_power']==b['pre_hop_power']
    for field in ('tau','start','stop','nA','tauB','sA2'):
        assert first[field]==a['events'][0][field],field
    r17.write_json(Path(__file__).with_name('check_anchor.json'),dict(
        case=CASE,seed=1000,historical_fields_match=matches,historical_db_difference=deltas,
        same_machine_repeat=True if repeated is not None else None,records=output,
        environment=r17.environment()))
    print('historical fields',matches,'differences',deltas)
    print('anchor trace',a['events'],b['events'])


if __name__=='__main__':
    main()
