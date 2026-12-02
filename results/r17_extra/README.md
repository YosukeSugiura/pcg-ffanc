# Rule 17 extra analyses (r17c/anchored-ridge)

Read-only analyses of the committed Rule 17 main records (`results/r17/shards`, `results/r17/summary.json`). No tracked file was changed.

## Scripts
- `reproduce_summary_check.py`: reruns `revision17_summary.summarize()` on the validated shards. All compared keys of `results/r17/summary.json` match exactly (`counts`, `margin_counts`, `comparisons`, `tests`, `detections`, `failures`, and others).
- `noninf_excl.py`: Task A. Reads `results/r17/summary.json` and writes `results/r17_extra/noninf_excl.json`.
- `detector_timing.py`: Task B. Reads the shards through `revision17_summary.intake('main')` and writes `results/r17_extra/detector_timing.json`.

## Task A (non-inferiority, `noninf_excl.json`)
- All conditions: 252/260 (A1 128/130, A2 124/130), as reported in the paper.
- Variant 1, excluding conditions where all 40 proposed runs failed: only `E-C / C / harmonic / R2 rig 30cm`. Result 248/256 (A1 126/128, A2 122/128).
- Variant 2, excluding conditions where all runs failed for both the proposed method and the baseline: no condition qualifies (the baselines RLS + det and SFTF-H + det each fail 35/40 in that condition). Result 252/260.
- Non-inferiority margins: 1 dB (A1), 0.5 dB (A2), on the upper 95% bootstrap CI bound of the paired difference (failed runs at 0 dB).

## Task B (detector timing, `detector_timing.json`)
- Abrupt change: sample 8000 (1.0 s, fs 8000 Hz). Hop 128 samples (16 ms).
- Detection delay: first detection with stop sample > 8000, minus 8000, in ms. Change-point error: tau_hat of that detection minus 8000, in ms.
- Abrupt groups: room A (E-A R1/R2/S1/S2/S7 and E-SW 2/5/20/60 cm), B, C, measured paths M (MM-5/10/30), and E-SE (secondary, room A).
- Continuous moves (S5, R3, E-SP) have no single change instant. They are reported separately with delay only; the tau_hat offset from 1.0 s is given as an onset offset, not as a change-point error.
- MM-stair (six steps from 1.0 s) is reported separately.
- S8 stationary is excluded.
- Failed runs are kept in the main rows, and the JSON also gives the statistics without them.
