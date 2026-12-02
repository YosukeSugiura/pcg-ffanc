"""Missed runs after the 30 cm source move with AR(1) noise in Rooms B and C: did stage 2 run after the change?
Stage-2 frames are identified from the recorded operations per frame (more than three times the median frame).
Reads the Rule 17 shards (default: results/r17/shards of the repository; another path as argument)."""
import glob, json, sys
import numpy as np
root = sys.argv[1] if len(sys.argv) > 1 else str(__import__('pathlib').Path(__file__).resolve().parents[3] / 'results/r17/shards')
out = {}
for S, room in (('E-B', 'B'), ('E-C', 'C')):
    miss = []
    for f in sorted(glob.glob(f'{root}/{S}/*.jsonl')):
        for l in open(f):
            d = json.loads(l)
            if d['cell'][1] != 'ar1' or not d['cell'][2].startswith('S2'): continue
            r = [x for x in d['records'] if x['method'] == 'proposed'][0]
            if not r['detections']: miss.append(np.array(r['adaptation_flops'], float))
    thr = 3 * np.median(np.concatenate(miss))
    after = [int(np.sum(m[62:94] > thr)) for m in miss]   # 32 frames after the change (frame 62)
    out[room] = dict(missed=len(miss), no_stage2_within_32_frames=int(sum(x == 0 for x in after)), stage2_ran=int(sum(x > 0 for x in after)))
print(out); json.dump(out, open(__file__.replace('.py', '.json'), 'w'), indent=1)
