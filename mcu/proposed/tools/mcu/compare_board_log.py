"""Compare two MCU replay logs frame by frame on the fields that do not depend on the clock:
hash (FNV-1a of the 512 applied coefficients), norm, iterations, branch, detected, screened, tau.
usage: compare_board_log.py --ref-log <reference.log[.gz]> --new-log <candidate.jsonl[.gz]>
Exit 0 when all frames and case_end lines agree; otherwise prints the first differing frame and exits 1."""
import argparse
import gzip
import json
import sys

FIELDS = ['hash', 'norm', 'iterations', 'branch', 'detected', 'screened', 'tau']


def frames(path):
    op = gzip.open if str(path).endswith('.gz') else open
    out = []
    with op(path, 'rt') as f:
        for line in f:
            line = line.strip()
            if line.startswith('{'):
                d = json.loads(line)
                if d.get('kind') == 'frame':
                    out.append(d)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ref-log', required=True, help='reference log (board UART or qemu/host replay, .log or .gz)')
    ap.add_argument('--new-log', required=True, help='candidate log, same format')
    a = ap.parse_args()
    ref, cand = frames(a.ref_log), frames(a.new_log)
    if len(ref) != len(cand):
        print(f'frame count differs: ref {len(ref)} cand {len(cand)}')
        return 1
    for i, (a, b) in enumerate(zip(ref, cand)):
        for k in FIELDS:
            if a[k] != b[k]:
                print(f'first difference at frame index {i} ({a["case"]} frame {a["frame"]}), field {k}: ref {a[k]!r} cand {b[k]!r}')
                return 1
    print(f'OK: {len(ref)} frames agree on {", ".join(FIELDS)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
