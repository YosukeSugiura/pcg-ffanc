#!/usr/bin/env python3
"""Build the two Zenodo archives of v2.0.0 and their manifest.

Usage: python make_zenodo_archive.py OUTPUT_DIR
  pcg-ffanc-v2.0.0-records.tar.gz  all per-run records results/**/*.jsonl
  pcg-ffanc-v2.0.0-lab-ir.tar.gz   data/lab_ir/raw/* and data/lab_ir/README.md
  ZENODO_MANIFEST.txt              path, bytes and SHA-256 of every archived file (written to the repository root)
Run from the repository root of a working tree that holds the records and the measurements.
"""
import hashlib, pathlib, sys, tarfile

ROOT = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path(sys.argv[1])
SETS = {
    'pcg-ffanc-v2.0.0-records.tar.gz': sorted(p for p in (ROOT / 'results').rglob('*.jsonl')),
    'pcg-ffanc-v2.0.0-lab-ir.tar.gz': sorted((ROOT / 'data/lab_ir/raw').iterdir()) + [ROOT / 'data/lab_ir/README.md'],
}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def info(tar, p):
    t = tar.gettarinfo(p, arcname=str(p.relative_to(ROOT)))
    t.uid = t.gid = 0
    t.uname = t.gname = ''
    t.mtime = 0
    return t


OUT.mkdir(parents=True, exist_ok=True)
lines = ['# Files of the Zenodo archives of v2.0.0: archive, path, bytes, SHA-256.']
for name, files in SETS.items():
    with tarfile.open(OUT / name, 'w:gz', compresslevel=6) as tar:
        for p in files:
            with open(p, 'rb') as f:
                tar.addfile(info(tar, p), f)
            lines.append(f'{name}\t{p.relative_to(ROOT)}\t{p.stat().st_size}\t{sha(p)}')
    print(name, (OUT / name).stat().st_size)
(ROOT / 'ZENODO_MANIFEST.txt').write_text('\n'.join(lines) + '\n')
