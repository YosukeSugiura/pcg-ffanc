"""Compare the hosted Rule 17d proposal smoke with its frozen Rule 17 record."""
import json
from pathlib import Path
import sys

from revision17d_eval import ROOT, load_donors
import revision17_pipeline as r17


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/'smoke/actions_proposed.jsonl'
    row, = r17.read_jsonl(path)
    key = 'E-A', ('A','ar1','S2 src 30cm'), 1000
    if (row['set'],tuple(row['cell']),row['seed']) != key or not row['smoke'] or row['oracle']:
        raise ValueError('unexpected Actions comparison run')
    new, = row['records']
    if new['method'] != r17.PROPOSED:
        raise ValueError('expected only proposed')
    old_row = load_donors(r17.OUT/'shards',('E-A',))[key]
    old = next(r for r in old_row['records'] if r['method'] == r17.PROPOSED)
    fields = ('tp','up','detections','adaptation_flops','common_flops','restart_hops','fail','flag_stable','prm')
    same = {k:json.dumps(new[k]) == json.dumps(old[k]) for k in fields}
    differences = {k:new[k]-old[k] for k in ('A1','A2')}
    success = all(same[k] for k in fields[2:]) and max(map(abs,differences.values())) <= .01
    result = dict(set=key[0],cell=key[1],seed=key[2],bitwise=all(same.values()),
                  fields_match=same,difference_db=differences,tolerance_db=.01,passed=success,
                  new_provenance=row['provenance'],old_provenance=json.loads(
                      (r17.OUT/'shards/E-A/part-0-of-8.provenance.json').read_text()))
    r17.write_json(path.with_name('actions_check.json'),result)
    print(json.dumps(dict(passed=success,bitwise=result['bitwise'],differences=differences,fields_match=same)))
    if not success:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
