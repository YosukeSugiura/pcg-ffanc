"""Summarize a profiling run of the ABS MCU replay (APCG_PROFILE build, docs/mcu/ABS_MEASURE.md).

Input: the UART/host log of abs_mcu_replay (.log or .gz). Frames are classified as detection, recovery,
screened_normal, or normal_it<k> (normal, unscreened, k iterations). Times are per frame in ms; the
unit is taken from the header (core_clock_hz > 0: cycles; otherwise nanoseconds).
Output: markdown on stdout (and --md), data in --json. Only the standard library is used.

usage: profile_abs_log.py LOG[.gz] [--baseline BASE_LOG[.gz]] [--md OUT.md] [--json OUT.json]
The baseline (default results/c_abs/mcu/board_uart.log.gz) is compared frame by frame when it exists.
"""
import argparse
import gzip
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
F_FIELDS = ['hash', 'iterations', 'branch', 'detected', 'screened', 'tau']


def read_lines(path):
    op = gzip.open if str(path).endswith('.gz') else open
    with op(path, 'rt') as f:
        for line in f:
            line = line.strip()
            if line.startswith('{'):
                yield json.loads(line)


def parse(path):
    header, bench, frames = None, {}, {}
    for d in read_lines(path):
        k = d.get('kind')
        if k == 'header':
            header = d
        elif k == 'bench':
            bench[d['name']] = d
        elif k == 'frame':
            frames[(d['case'], d['frame'])] = d
    if header is None:
        raise SystemExit(f'{path}: no header line')
    hz = header.get('core_clock_hz', 0)
    unit = 'cycles' if hz else 'ns'
    to_ms = (lambda v: v / hz * 1e3) if hz else (lambda v: v / 1e6)
    to_us = (lambda v: v / hz * 1e6) if hz else (lambda v: v / 1e3)
    return dict(header=header, bench=bench, frames=frames, unit=unit, to_ms=to_ms, to_us=to_us)


def label(fr):
    if fr['detected'] == 1:
        return 'detection'
    if fr['branch'] == 'recovery':
        return 'recovery'
    if fr['screened'] == 1:
        return 'screened_normal'
    return f"normal_it{fr['iterations']}"


def summarize(run):
    names = run['header'].get('prof_sections', [])
    groups = defaultdict(list)
    for fr in run['frames'].values():
        groups[label(fr)].append(fr)
    out = {}
    for cls, frs in sorted(groups.items()):
        tot = [run['to_ms'](f['cycles']) for f in frs]
        row = dict(count=len(frs), total_median_ms=st.median(tot), total_mean_ms=st.fmean(tot), sections={})
        if 'prof' in frs[0]:
            for i, nm in enumerate(names):
                if nm == 'fft_len':  # a length sum, not time: reported below
                    continue
                ms = [run['to_ms'](f['prof'][i]) for f in frs]
                calls = [f['pcalls'][i] for f in frs]
                row['sections'][nm] = dict(median_ms=st.median(ms), mean_ms=st.fmean(ms), mean_calls=st.fmean(calls))
            fi = names.index('fft')
            fft_calls = sum(f['pcalls'][fi] for f in frs)
            fft_ms = sum(run['to_ms'](f['prof'][fi]) for f in frs)
            row['fft_ms_per_call'] = fft_ms / fft_calls if fft_calls else 0.0
            # complex (fft) and real (rfft) transforms per frame; the summed length of all transforms per frame
            n_calls = [f['pcalls'][names.index('fft')] + (f['pcalls'][names.index('rfft')] if 'rfft' in names else 0)
                       for f in frs]
            row['mean_fft_calls'] = st.fmean(n_calls)
            if 'fft_len' in names:
                row['mean_fft_len_sum'] = st.fmean(f['prof'][names.index('fft_len')] for f in frs)
                row['mean_rfft_calls'] = st.fmean(f['pcalls'][names.index('rfft')] for f in frs) if 'rfft' in names else 0.0
        out[cls] = row
    return out


def bench_table(run):
    return {n: dict(min_us=run['to_us'](b['min']), median_us=run['to_us'](b['median'])) for n, b in run['bench'].items()}


def compare(run, base):
    keys = [k for k in run['frames'] if k in base['frames']]
    eq = sum(1 for k in keys if run['frames'][k]['hash'] == base['frames'][k]['hash'])
    diffs = {f: sum(1 for k in keys if run['frames'][k].get(f) != base['frames'][k].get(f)) for f in F_FIELDS[1:]}
    ratio = {}
    lab_p, lab_b = defaultdict(list), defaultdict(list)
    for k in keys:
        lab_p[label(run['frames'][k])].append(run['to_ms'](run['frames'][k]['cycles']))
        lab_b[label(base['frames'][k])].append(base['to_ms'](base['frames'][k]['cycles']))
    for cls in sorted(lab_p):
        if cls in lab_b:
            ratio[cls] = st.median(lab_b[cls]) / st.median(lab_p[cls])
    return dict(compared=len(keys), hash_equal=eq, hash_different=len(keys) - eq, field_differences=diffs,
                baseline_over_profile_median_ratio=ratio, baseline_unit=base['unit'])


def fmt(x, nd=3):
    return f'{x:.{nd}f}'


def markdown(run, summary, benches, cmp_):
    h = run['header']
    L = [f"# ABS MCU replay profile ({h.get('board')}, {h.get('firmware')})", '',
         f"- clock: {h.get('clock')} ({run['unit']}), core_clock_hz: {h.get('core_clock_hz')}",
         f"- profile: {h.get('profile', 0)}, sdram_cache: {h.get('sdram_cache', 'n/a')}, git_commit: {h.get('git_commit')}",
         f"- frames: {len(run['frames'])}", '', '## Benchmarks (us)', '', '| name | min | median |', '|---|---:|---:|']
    for n, b in benches.items():
        L.append(f"| {n} | {fmt(b['min_us'])} | {fmt(b['median_us'])} |")
    L += ['', '## Frame classes (ms)', '', '| class | count | total median | total mean | FFT ms per call |', '|---|---:|---:|---:|---:|']
    for cls, r in summary.items():
        L.append(f"| {cls} | {r['count']} | {fmt(r['total_median_ms'])} | {fmt(r['total_mean_ms'])} | {fmt(r.get('fft_ms_per_call', 0.0), 6)} |")
    if any('mean_fft_calls' in r for r in summary.values()):
        L += ['', '## FFT calls per frame (mean over frames of each class)', '',
              '| class | count | FFT calls (complex + real) | real calls | summed FFT length |', '|---|---:|---:|---:|---:|']
        for cls, r in summary.items():
            if 'mean_fft_calls' in r:
                L.append(f"| {cls} | {r['count']} | {fmt(r['mean_fft_calls'], 2)} | {fmt(r.get('mean_rfft_calls', 0.0), 2)} | {fmt(r.get('mean_fft_len_sum', 0.0), 1)} |")
    for cls, r in summary.items():
        if not r['sections']:
            continue
        L += ['', f'### {cls} (per section: median ms / mean ms / mean calls)', '', '| section | median ms | mean ms | mean calls |', '|---|---:|---:|---:|']
        for nm, s in r['sections'].items():
            L.append(f"| {nm} | {fmt(s['median_ms'], 4)} | {fmt(s['mean_ms'], 4)} | {fmt(s['mean_calls'], 2)} |")
    if cmp_:
        L += ['', '## Comparison with baseline', '', f"- compared frames: {cmp_['compared']}",
              f"- equal hashes: {cmp_['hash_equal']}, different: {cmp_['hash_different']}",
              f"- field differences: {cmp_['field_differences']}",
              '- baseline/profile median ratio per class: ' + ', '.join(f'{k} {fmt(v, 3)}' for k, v in cmp_['baseline_over_profile_median_ratio'].items())]
    return '\n'.join(L) + '\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('log', type=Path)
    ap.add_argument('--baseline', type=Path, default=ROOT / 'results/c_abs/mcu/board_uart.log.gz')
    ap.add_argument('--md', type=Path)
    ap.add_argument('--json', type=Path)
    a = ap.parse_args()
    run = parse(a.log)
    summary = summarize(run)
    benches = bench_table(run)
    cmp_ = None
    if a.baseline and a.baseline.exists():
        cmp_ = compare(run, parse(a.baseline))
    text = markdown(run, summary, benches, cmp_)
    print(text, end='')
    if a.md:
        a.md.write_text(text)
    if a.json:
        a.json.write_text(json.dumps(dict(unit=run['unit'], header=run['header'], classes=summary, bench=benches,
                                          comparison=cmp_), indent=1) + '\n')


if __name__ == '__main__':
    main()
