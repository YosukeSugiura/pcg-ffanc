# Rule 17d hosted evaluation

Actions run https://github.com/YosukeSugiura/feedforwardanc-fast-algorithm/actions/runs/46258462706

Elapsed 00:47:41. Evaluation job time 11:45:32. Longest shard (E-MM, 1) at 00:46:36. Run attempt 1. All 32 evaluation jobs succeeded without retries. Algorithm failure flags were recorded for 765 of 20,800 retuned method runs and 460 of 2,000 oracle method runs.

## Reconvergence time, Table 4 definition

Median of abrupt-condition medians for the common target. Parentheses give the number of unrecovered runs. E-SE is shown independently.

| Room | A-PCG | RLS + det | SFTF-H + det | RLS | FD-FxNLMS |
|---|---:|---:|---:|---:|---:|
| Room A | 0.080 (6) | 0.160 (6) | 0.160 (6) | 0.336 (6) | 0.392 (18) |
| Room B | 0.280 (19) | 0.312 (6) | 0.312 (7) | 0.540 (26) | 0.604 (32) |
| Room C | 2.084 (31) | 0.288 (5) | 0.288 (5) | 1.664 (38) | 2.392 (35) |
| Measured | 0.196 (1) | 0.212 (2) | 0.212 (1) | 0.436 (3) | 1.056 (33) |
| E-SE | 0.080 (0) | 0.216 (0) | 0.216 (0) | 0.440 (0) | 0.504 (11) |

## Paired effects by comparison method

Values are the median of the cell-level Hodges–Lehmann estimates for A-PCG minus the comparison method. A1 and A2 are in dB. T_r is in seconds. Condition-level estimates and confidence intervals are in summary.json.

| Method | A1 | A2 | T_r common |
|---|---:|---:|---:|
| FD-FxNLMS | -1.7682 | -0.7722 | -0.3120 |
| MFBLMS | -5.8599 | -3.2053 | -2.1040 |
| convex FD-FxNLMS | -1.3828 | -0.5984 | -0.1920 |
| FDKF | -2.5160 | -1.7248 | -0.6400 |
| D1 FD-FxNLMS + det | -1.4382 | -0.8183 | -0.2400 |
| D2 switching FD-FxNLMS + det | -1.3771 | -0.7058 | -0.1920 |
| D3 FDKF + det | -4.3790 | -2.2008 | -0.8240 |
| RLS | -1.4886 | -0.2579 | -0.1840 |
| VFF-RLS | -2.3401 | -0.2251 | -0.1920 |
| RLS + CUSUM | -1.0502 | 0.1122 | -0.0560 |
| RLS + det | -0.6114 | 0.1338 | -0.0400 |
| SFTF-H + det | -0.6113 | 0.1296 | -0.0400 |
| abl_old_apcg | -0.1583 | 0.0000 | -0.0080 |
| abl_tailgain | 0.0000 | 0.0000 | 0.0000 |
| abl_restart | -1.1186 | -0.0110 | -0.0160 |
| abl_no_detector | -1.6024 | -0.0657 | -0.3360 |

## Non-inferiority margin counts

| Layer | Metric | Scope | Within margin | Tested | Bonferroni within margin |
|---|---|---|---:|---:|---:|
| L2 | A1 | all | 126 | 130 | 123 |
| L2 | A1 | excluding_all_failed | 124 | 128 | 121 |
| L2 | A2 | all | 124 | 130 | 122 |
| L2 | A2 | excluding_all_failed | 122 | 128 | 122 |
| RLS | A1 | all | 195 | 195 | — |
| RLS | A1 | excluding_all_failed | 192 | 192 | — |
| RLS | A2 | all | 192 | 195 | — |
| RLS | A2 | excluding_all_failed | 189 | 192 | — |

## True change time after the estimator correction

Proposal-only Actions rerun https://github.com/YosukeSugiura/feedforwardanc-fast-algorithm/actions/runs/46274537975

Elapsed 00:11:32. Total shard time 00:29:40. Longest shard (oracle-fix, 3) at 00:09:47.
Proposal failure flags were 94 in the superseded oracle run and 95 after the correction, out of 400 runs. The four comparison rows were retained from the first evaluation.

Values are medians of the condition-level medians over the 10 abrupt conditions. Paired contrasts and confidence intervals for each condition are in [the oracle summary](../oracle/summary.md).

| Method | A1 own → oracle [dB] | A2 own → oracle [dB] | T_r own → oracle [s] |
|---|---:|---:|---:|
| proposed | -7.192 → -7.132 | -8.946 → -9.022 | 0.192 → 0.204 |
| RLS + det | -6.592 → -5.413 | -9.858 → -9.765 | 0.236 → 0.296 |
| SFTF-H + det | -6.587 → -5.388 | -9.872 → -9.772 | 0.236 → 0.292 |
| D1 FD-FxNLMS + det | -6.667 → -6.655 | -7.899 → -7.878 | 0.756 → 0.752 |
| D2 switching FD-FxNLMS + det | -6.617 → -6.419 | -8.021 → -7.950 | 0.652 → 0.668 |

The next table gives the median of the cell-level HL estimates for the proposal minus the comparison method.

| Method | A1 own → oracle [dB] | A2 own → oracle [dB] | T_r own → oracle [s] |
|---|---:|---:|---:|
| RLS + det | -0.340 → -1.372 | +0.135 → +0.145 | +0.000 → -0.028 |
| SFTF-H + det | -0.352 → -1.378 | +0.131 → +0.141 | +0.000 → -0.044 |
| D1 FD-FxNLMS + det | -1.517 → -1.687 | -0.894 → -0.896 | -0.140 → -0.156 |
| D2 switching FD-FxNLMS + det | -1.405 → -1.778 | -0.818 → -0.839 | -0.124 → -0.192 |
