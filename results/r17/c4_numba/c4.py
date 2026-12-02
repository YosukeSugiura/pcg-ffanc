"""python c4.py OUT.jsonl -> seed-300 check of 5 rows on 8 fixed cells, wt_m tree (pipeline imports from its own ROOT)."""
import sys, json, time
sys.path[:0] = ['src', 'experiments']  # run from the repository root
import revision16_pipeline as P
P.guard = lambda *a, **k: None
out = sys.argv[1]
SEED = 300
CELLS = [('A', 'ar1', 'S2 src 30cm'), ('A', 'harmonic', 'S2 src 30cm'),
         ('B', 'ar1', 'S2 src 30cm'), ('B', 'harmonic', 'S2 src 30cm'),
         ('C', 'ar1', 'S2 src 30cm'), ('C', 'harmonic', 'S2 src 30cm'),
         ('A', 'harmonic', 'S8 stationary'), ('C', 'harmonic', 'R2 rig 30cm')]
ROWS = ['RLS', 'VFF-RLS', 'RLS + CUSUM', 'RLS + det', 'SFTF-H + det']
P.cells()
fl = P.flags()
kind0, prm0 = fl['shrink_from_start']
prop_prm = dict(prm0); prop_prm.update({"sw_cv_short": True, "fft_reuse": True})
with open(out, 'a') as f:
    for cell in CELLS:
        room, nz, sc = cell
        up = P.uncontrolled(cell, SEED)
        prop, events = P.with_flops('shrink_from_start', cell,
                                    lambda: P.R.run_record('shrink_from_start', kind0, prop_prm, room, nz, sc, SEED))
        for name in ROWS:
            kind, prm = fl[name]
            ev = events if name in ('RLS + det', 'SFTF-H + det') else None
            r, _ = P.with_flops(name, cell, lambda: P.R.run_record(name, kind, prm, room, nz, sc, SEED, events=ev))
            m = P.measure(r, up)
            rec = dict(cell=list(cell), row=name, seed=SEED, fail=m['fail'], A1=m['A1'], A2=m['A2'],
                       restart_hops=r.get('restart_hops'), flag_stable=r.get('flag_stable'))
            f.write(json.dumps(rec) + '\n'); f.flush()
            print(json.dumps(rec), flush=True)
