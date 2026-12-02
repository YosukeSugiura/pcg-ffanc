"""Archive the first oracle evaluation and install its corrected proposed rows."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'experiments'))
import revision17d_eval as e
from revision17d_summary import read_new


def git(*args):
    return subprocess.check_output(['git',*args],cwd=e.r17.ROOT)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_commit')
    parser.add_argument('run_id')
    args=parser.parse_args()
    assert git('branch','--show-current').strip()==b'r17d/eval-results'
    root=e.ROOT/'oracle'
    archive=root/'superseded'
    if archive.exists():
        raise FileExistsError(archive)
    layout=e.oracle_cells()
    digest=e.r17.sha(e.SETTINGS.read_bytes())
    original=read_new(root,layout,set(e.ORACLE_METHODS),digest,oracle=True)
    expected={(name,cell,seed) for name,cells in layout.items() for cell in cells for seed in e.r17.SEEDS}
    assert len(expected)==400 and original.keys()==expected
    patches={}
    source_refs={}
    for job in range(4):
        branch=f'r17d-out/oracle-fix-j{job}'
        ref=f'refs/remotes/origin/{branch}'
        git('fetch','origin',f'+refs/heads/{branch}:{ref}')
        msg=git('log','-1','--format=%s',ref).decode().strip()
        if not msg.endswith(f'(run {args.run_id})'):
            raise ValueError(f'{branch}: unexpected source run')
        source_refs[branch]=git('rev-parse',ref).decode().strip()
        for part in (2*job,2*job+1):
            raw=git('show',f'{ref}:results/r17d/oracle_fix/part{part}.jsonl')
            seen=set()
            for line in raw.splitlines():
                row=json.loads(line)
                key=(row['set'],tuple(row['cell']),row['seed'])
                rec,=row['records']
                if (key not in expected or key in patches or row['seed']%8!=part or row['smoke']
                    or not row['oracle'] or row['settings_sha256']!=digest
                    or row['provenance']['commit']!=args.source_commit
                    or rec['method']!=e.r17.PROPOSED
                    or (rec['room'],rec['noise'],rec['scen'],rec['seed'])!=(*key[1],key[2])
                    or (len(rec['tp'])*128>=8064 and rec['detections']!=e.ORACLE_EVENT)):
                    raise ValueError(f'invalid or duplicate {branch} proposal: {key}')
                patches[key]=row
                seen.add(key)
            if seen!={key for key in expected if key[2]%8==part}:
                raise ValueError(f'incomplete part {part}: {len(seen)} rows')
    assert patches.keys()==expected
    outputs={}
    for path in sorted(root.glob('part*.jsonl')):
        merged=[]
        for row in e.r17.read_jsonl(path):
            key=(row['set'],tuple(row['cell']),row['seed'])
            patch=patches[key]
            new,=patch['records']
            before={r['method']:r for r in row['records']}
            assert new['prm']==before[e.r17.PROPOSED]['prm']
            row['records']=[new if r['method']==e.r17.PROPOSED else r for r in row['records']]
            row['proposal_provenance']=patch['provenance']
            assert all(before[r['method']]==r for r in row['records'] if r['method']!=e.r17.PROPOSED)
            merged.append(json.dumps(row,allow_nan=False)+'\n')
        outputs[path]=''.join(merged)
    archive.mkdir()
    for path in [*outputs,root/'summary.json',root/'summary.md']:
        path.rename(archive/path.name)
    for path,data in outputs.items():
        path.write_text(data)
    assert len(read_new(root,layout,set(e.ORACLE_METHODS),digest,oracle=True))==400
    e.r17.write_json(root/'fix_provenance.json',dict(
        run_id=args.run_id,source_commit=args.source_commit,source_refs=source_refs,
        replaced=400,kept_comparison_rows=1600,
        superseded_proposal_failures=sum(next(x['fail'] for x in v if x['method']==e.r17.PROPOSED)
                                         for v in original.values()),
        corrected_proposal_failures=sum(row['records'][0]['fail'] for row in patches.values())))
    print('400 proposal records replaced and 1,600 comparison records retained')


if __name__=='__main__':
    main()
