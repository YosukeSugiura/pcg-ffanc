#!/usr/bin/env python3
"""Check the UART log of the proposed-method replay firmware (firmware/mcu/abs_mcu_replay.c) and tabulate frame times.

(a) Per frame, compares the board log with the host run of the same main (default
    results/c_abs/firmware/host_reference.jsonl.gz): coefficient hash (FNV-1a 64 of the 512 float64 values, bit exact),
    relative difference of the coefficient norm, branch, detection, tau. Reports every difference; changes no criterion.
(b) Frame time in ms = cycles / core_clock_hz * 1e3 (host log: nanoseconds / 1e6). Per case and pooled: median,
    99th percentile (numpy linear interpolation), maximum, share of frames above 16 ms (the 16 ms frame period),
    maximum of the detection frame, of the other recovery frames and of the normal frames. Writes a markdown table.
Optional --weights-dir: also checks the hashes of a log against apcg_abs_replay weight dumps (<case>_w.bin).

usage: python3 tools/mcu/check_abs_log.py board_uart.log --output board_check.md [--json board_check.json]
"""
import argparse
import gzip
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REF = ROOT / 'results/c_abs/firmware/host_reference.jsonl.gz'
PERIOD_MS = 16.0


def read_log(path):
    data = path.read_bytes()
    if path.suffix == '.gz':
        data = gzip.decompress(data)
    rows, junk = [], 0
    for line in data.decode('utf-8', 'replace').splitlines():
        line = line.strip().strip('\x00')
        i = line.find('{')
        if i < 0:
            junk += bool(line)
            continue
        try:
            rows.append(json.loads(line[i:]))
        except json.JSONDecodeError:
            junk += 1
    header = [r for r in rows if r.get('kind') == 'header']
    frames = {}
    for r in rows:
        if r.get('kind') == 'frame':
            frames.setdefault(r['case'], {})[r['frame']] = r
    return dict(header=header[-1] if header else None, frames=frames, junk=junk,
                errors=[r for r in rows if r.get('kind') == 'error'],
                complete=any(r.get('kind') == 'complete' for r in rows))


def fnv1a(b):
    h = 1469598103934665603
    for x in b:
        h = ((h ^ x) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return f'{h:016x}'


def compare(log, ref):
    out, total = [], dict(frames=0, hash_equal=0, missing=0, mismatch_fields=0, max_norm_rel=0.0)
    for case, rf in ref['frames'].items():
        lf = log['frames'].get(case, {})
        c = dict(case=case, frames=len(rf), present=0, hash_equal=0, first_hash_diff=None, max_norm_rel=0.0,
                 field_diffs=[])
        for k in sorted(rf):
            r = rf[k]; l = lf.get(k)
            if l is None:
                continue
            c['present'] += 1
            if l['hash'] == r['hash']:
                c['hash_equal'] += 1
            elif c['first_hash_diff'] is None:
                c['first_hash_diff'] = k
            rel = abs(l['norm'] - r['norm']) / max(abs(r['norm']), 1e-300)
            c['max_norm_rel'] = max(c['max_norm_rel'], rel)
            for f in ('branch', 'detected', 'tau'):
                if l[f] != r[f]:
                    c['field_diffs'].append(dict(frame=k, field=f, board=l[f], host=r[f]))
        total['frames'] += c['frames']; total['hash_equal'] += c['hash_equal']
        total['missing'] += c['frames'] - c['present']; total['mismatch_fields'] += len(c['field_diffs'])
        total['max_norm_rel'] = max(total['max_norm_rel'], c['max_norm_rel'])
        out.append(c)
    return out, total


def stats(rows, scale):
    t = np.array([r['cycles'] for r in rows], dtype=float) * scale
    det = [r['cycles'] * scale for r in rows if r['detected']]
    rec = [r['cycles'] * scale for r in rows if r['branch'] == 'recovery' and not r['detected']]
    nor = [r['cycles'] * scale for r in rows if r['branch'] == 'normal' and not r['detected']]
    mx = lambda v: max(v) if v else None
    return dict(frames=len(t), median=float(np.median(t)), p99=float(np.percentile(t, 99)), max=float(t.max()),
                over=int((t > PERIOD_MS).sum()), share_over=float((t > PERIOD_MS).mean()),
                max_detection=mx(det), max_recovery=mx(rec), max_normal=mx(nor),
                n_detection=len(det), n_recovery=len(rec), n_normal=len(nor),
                argmax=rows[int(t.argmax())]['frame'])


def fmt(v, d=3):
    return '–' if v is None else f'{v:.{d}f}'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('log', type=Path)
    ap.add_argument('--reference', type=Path, default=DEFAULT_REF)
    ap.add_argument('--output', type=Path, required=True, help='markdown table')
    ap.add_argument('--json', type=Path)
    ap.add_argument('--weights-dir', type=Path)
    a = ap.parse_args()
    log = read_log(a.log); ref = read_log(a.reference)
    h = log['header']
    if h is None:
        sys.exit('no header line in the log')
    clock = h.get('core_clock_hz') or 0
    scale = 1e3 / clock if clock else 1e-6
    unit = f"cycles / {clock} Hz" if clock else 'host nanoseconds (NOT MCU cycles)'
    cmp_rows, cmp_total = compare(log, ref)
    weights = None
    if a.weights_dir:
        weights = {}
        for case, lf in log['frames'].items():
            p = a.weights_dir / f'{case}_w.bin'
            if p.exists():
                w = p.read_bytes(); n = len(w) // 4096
                eq = sum(lf.get(k + 1, {}).get('hash') == fnv1a(w[k * 4096:(k + 1) * 4096]) for k in range(n))
                weights[case] = dict(frames=n, hash_equal=int(eq))
    per_case = {c: stats([f[k] for k in sorted(f)], scale) for c, f in log['frames'].items()}
    pooled = stats([r for f in log['frames'].values() for r in f.values()], scale) if log['frames'] else None
    L = [f"# 提案法 MCU 再生ログの確認", '',
         f"- ログ: `{a.log.name}`、基準: `{a.reference.name}`",
         f"- header: board={h.get('board')}, core_clock_hz={clock}, compiler={h.get('compiler')}, "
         f"build_type={h.get('build_type')}, git_commit={h.get('git_commit')}, cache_ccr_ic_dc={h.get('cache_ccr_ic_dc')}",
         f"- flags: `{h.get('flags')}`",
         f"- 時間の単位: {unit}。timer_overhead={h.get('timer_overhead')}（差し引いていない）",
         f"- complete 行: {'あり' if log['complete'] else 'なし（ログが途中で切れている）'}、error 行: {len(log['errors'])}、"
         f"JSON でない行: {log['junk']}", '',
         '## (a) ホスト実行との照合', '',
         '| ケース | フレーム（ログ/基準） | 係数ハッシュ一致 | 最初の不一致 | ノルム相対差 最大 | branch/detected/tau の差 |',
         '|---|---:|---:|---:|---:|---:|']
    for c in cmp_rows:
        L.append(f"| {c['case']} | {c['present']}/{c['frames']} | {c['hash_equal']} | {c['first_hash_diff'] or '–'} | "
                 f"{c['max_norm_rel']:.3e} | {len(c['field_diffs'])} |")
    L += ['', f"合計: ハッシュ一致 {cmp_total['hash_equal']}/{cmp_total['frames']}、欠けたフレーム {cmp_total['missing']}、"
          f"branch/detected/tau の差 {cmp_total['mismatch_fields']}、ノルム相対差 最大 {cmp_total['max_norm_rel']:.3e}。",
          'ハッシュの不一致は libm（newlib と glibc）の最終桁の差でも起こりうる。不一致があれば差の出たフレームを記録するだけで、'
          'ここでは合否を付けない。', '']
    if weights is not None:
        L += ['PC 実行（apcg_abs_replay の係数ダンプ）とのハッシュ照合: ' +
              ', '.join(f"{c} {v['hash_equal']}/{v['frames']}" for c, v in sorted(weights.items())), '']
    L += ['## (b) フレームあたりの処理時間 [ms]', '',
          f'周期 {PERIOD_MS:g} ms。検出 = 検出が成立したフレーム、回復 = それ以外の回復フェーズ（入れ子縮小）、通常 = 定常の解法。', '',
          '| ケース | フレーム数 | 中央値 | 99 パーセンタイル | 最大（フレーム） | 16 ms 超の割合 | 検出 最大 | 回復 最大 | 通常 最大 |',
          '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for c, s in list(per_case.items()) + ([('全ケース', pooled)] if pooled else []):
        L.append(f"| {c} | {s['frames']} | {fmt(s['median'])} | {fmt(s['p99'])} | {fmt(s['max'])} ({s['argmax'] if c != '全ケース' else '–'}) | "
                 f"{s['over']}/{s['frames']} ({100 * s['share_over']:.1f}%) | {fmt(s['max_detection'])} | "
                 f"{fmt(s['max_recovery'])} | {fmt(s['max_normal'])} |")
    a.output.write_text('\n'.join(L) + '\n')
    print('\n'.join(L))
    if a.json:
        a.json.write_text(json.dumps(dict(header=h, comparison=cmp_rows, comparison_total=cmp_total, weights=weights,
                                          timing=per_case, pooled=pooled, complete=log['complete'],
                                          errors=log['errors']), indent=1) + '\n')


if __name__ == '__main__':
    main()
