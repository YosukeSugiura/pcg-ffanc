"""Task B: detector timing of the proposed method on the Rule 17 main records (results/r17/shards).

Abrupt change: primary-path step at 1.0 s = sample 8000 (fs 8000 Hz, hop 128 samples = 16 ms; prototype_new_algorithms.run uses
c = round(change_at * fs)). Each detection record is [stop, tau_hat] in samples (revision11_methods.epcg_events): stop is the
sample at which the detection hop ends, tau_hat the estimated change start in samples.
Detection delay = (first stop > 8000 - 8000) / 8000 s. Change-point error = (tau_hat - 8000) / 8000 s, same detection.
Continuous moves (S5, R3, E-SP) have no single change instant; they are reported separately (delay only, plus the
tau_hat offset from the 1.0 s onset under the label 'onset offset'). MM-stair is a six-step staircase from 1.0 s and is
reported separately. S8 stationary has no change and is excluded.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'experiments'), str(ROOT / 'src')]
import revision17_pipeline as r17  # noqa: E402
import revision17_summary as s17  # noqa: E402

FS, CH = 8000, 8000  # sample rate and change sample (1.0 s)
PROP = r17.PROPOSED


def group_of(name, cell):
    scen = cell[2]
    if scen.startswith('S8'):
        return None, None
    if name == 'E-SE':
        return 'E-SE (secondary, room A)', ('continuous' if scen.endswith('cont') else 'abrupt')
    if name == 'E-SP' or scen.endswith('cont'):
        return ('continuous: ' + (cell[0] if name != 'E-SP' else 'E-SP')), 'continuous'
    if name == 'E-MM' or name == 'M_MM':
        return 'M', 'stair' if scen == 'MM-stair' else 'abrupt'
    return cell[0], 'abrupt'


def iqr_stats(values):
    if not values:
        return dict(n=0, median=None, q25=None, q75=None, iqr=None)
    x = np.asarray(values, float)
    q25, med, q75 = np.quantile(x, [.25, .5, .75])
    return dict(n=len(x), median=round(float(med), 3), q25=round(float(q25), 3), q75=round(float(q75), 3),
                iqr=round(float(q75 - q25), 3))


def main():
    entries, progress = s17.intake('main')
    groups = {}
    per_run = []
    for entry in entries:
        name, cell = entry['set'], tuple(entry['cell'])
        label, kind = group_of(name, cell)
        if label is None:
            continue
        rec = next(r for r in entry['records'] if r['method'] == PROP)
        det = [(int(stop), int(tau)) for stop, tau in rec['detections']]
        after = [(stop, tau) for stop, tau in det if stop > CH]
        first = min(after) if after else None
        row = dict(set=name, cell=list(cell), seed=entry['seed'], label=label, kind=kind, fail=bool(rec['fail']),
                   detections_total=len(det), detections_after_change=len(after),
                   delay_ms=None if first is None else round((first[0] - CH) / FS * 1e3, 3),
                   tau_err_ms=None if first is None else round((first[1] - CH) / FS * 1e3, 3))
        per_run.append(row)
        groups.setdefault((label, kind), []).append(row)

    summary = []
    for (label, kind), rows in sorted(groups.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        det_rows = [r for r in rows if r['delay_ms'] is not None]
        ok_rows = [r for r in det_rows if not r['fail']]
        item = dict(group=label, kind=kind, runs=len(rows), detected_runs=len(det_rows),
                    detected_failed_runs=sum(r['fail'] for r in det_rows),
                    detections_before_change=sum(r['detections_total'] - r['detections_after_change'] for r in rows),
                    detection_events_after_change=sum(r['detections_after_change'] for r in rows),
                    delay_ms=iqr_stats([r['delay_ms'] for r in det_rows]),
                    delay_ms_nonfailed_runs=iqr_stats([r['delay_ms'] for r in ok_rows]))
        if kind == 'abrupt':
            item['change_point_error_ms'] = iqr_stats([r['tau_err_ms'] for r in det_rows])
            item['change_point_error_ms_nonfailed_runs'] = iqr_stats([r['tau_err_ms'] for r in ok_rows])
            item['abs_change_point_error_ms'] = iqr_stats([abs(r['tau_err_ms']) for r in det_rows])
        elif kind == 'continuous':
            item['onset_offset_ms_tau_hat_minus_1s'] = iqr_stats([r['tau_err_ms'] for r in det_rows])
            item['change_point_error_ms'] = 'not reported: no single change instant for continuous moves'
        else:
            item['change_point_error_ms'] = iqr_stats([r['tau_err_ms'] for r in det_rows])
        summary.append(item)

    out = dict(
        method=PROP,
        definitions=dict(
            change_sample=CH, fs_hz=FS, hop_samples=128,
            detection_delay='(first detection stop sample > 8000 minus 8000) / 8000 s, in ms',
            change_point_error='(tau_hat of that same detection minus 8000) / 8000 s, in ms',
            abrupt_cells='E-A (R1, R2, S1, S2, S7), E-SW (2, 5, 20, 60 cm), E-B and E-C (R2, S2), E-MM MM-5, MM-10, MM-30',
            continuous_cells='E-A S5, R3; E-B, E-C S5; E-SP (all speeds); reported separately, no change-point error',
            staircase_cells='E-MM MM-stair (six steps from 1.0 s), reported separately',
            excluded='S8 stationary (no change); E-SE reported as its own group (secondary cells, room A)',
            quantiles='np.quantile linear; IQR = q75 - q25; over runs with at least one detection after the change',
        ),
        groups=summary,
        per_run=per_run,
        inputs=len(progress),
    )
    dst = ROOT / 'results/r17_extra/detector_timing.json'
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
    for item in summary:
        print(item)


if __name__ == '__main__':
    main()
