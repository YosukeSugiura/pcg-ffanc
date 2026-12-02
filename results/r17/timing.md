# Rule 17 smoke の所要時間と外挿

各セットの1セルで計測した時間を外挿。各シャードに CPU 照合を加え、E-MM は計測行の外側の時間を初回準備として扱う。セルやマシンの違い、同時実行の競合は見積もりに含まない。

| セット | smoke 秒 | 各偶奇シャードの時間 [h] |
|---|---:|---:|
| E-A | 41.87 | 3.59 |
| E-SW | 46.27 | 2.16 |
| E-SP | 36.69 | 1.32 |
| E-B | 32.95 | 1.57 |
| E-C | 44.44 | 2.08 |
| E-MM | 95.05 | 1.47 |
| E-SE | 24.81 | 1.76 |

| 同時実行枠 | 全シャードの所要時間 [h] |
|---:|---:|
| 1 | 27.88 |
| 2 | 13.94 |
| 4 | 7.13 |
| 7 | 4.92 |
| 14 | 3.59 |

| セット | 行 | 秒 |
|---|---|---:|
| E-A | proposed | 2.701 |
| E-A | FD-FxNLMS | 0.120 |
| E-A | MFBLMS | 0.122 |
| E-A | convex FD-FxNLMS | 0.231 |
| E-A | FDKF | 0.145 |
| E-A | D1 FD-FxNLMS + det | 0.122 |
| E-A | D2 switching FD-FxNLMS + det | 0.233 |
| E-A | D3 FDKF + det | 0.216 |
| E-A | RLS | 6.659 |
| E-A | VFF-RLS | 5.171 |
| E-A | RLS + CUSUM | 6.249 |
| E-A | RLS + det | 5.928 |
| E-A | SFTF-H + det | 3.702 |
| E-A | abl_old_apcg | 2.234 |
| E-A | abl_tailgain | 3.852 |
| E-A | abl_restart | 2.292 |
| E-A | abl_no_detector | 1.640 |
| E-SW | proposed | 2.255 |
| E-SW | FD-FxNLMS | 0.175 |
| E-SW | MFBLMS | 0.181 |
| E-SW | convex FD-FxNLMS | 0.310 |
| E-SW | FDKF | 0.217 |
| E-SW | D1 FD-FxNLMS + det | 0.167 |
| E-SW | D2 switching FD-FxNLMS + det | 0.269 |
| E-SW | D3 FDKF + det | 0.225 |
| E-SW | RLS | 5.924 |
| E-SW | VFF-RLS | 6.292 |
| E-SW | RLS + CUSUM | 12.090 |
| E-SW | RLS + det | 7.558 |
| E-SW | SFTF-H + det | 1.557 |
| E-SW | abl_old_apcg | 2.416 |
| E-SW | abl_tailgain | 2.816 |
| E-SW | abl_restart | 2.173 |
| E-SW | abl_no_detector | 1.428 |
| E-SP | proposed | 4.549 |
| E-SP | FD-FxNLMS | 0.279 |
| E-SP | MFBLMS | 0.313 |
| E-SP | convex FD-FxNLMS | 0.464 |
| E-SP | FDKF | 0.492 |
| E-SP | D1 FD-FxNLMS + det | 0.338 |
| E-SP | D2 switching FD-FxNLMS + det | 0.414 |
| E-SP | D3 FDKF + det | 0.379 |
| E-SP | RLS | 6.444 |
| E-SP | VFF-RLS | 6.258 |
| E-SP | RLS + CUSUM | 5.215 |
| E-SP | RLS + det | 4.999 |
| E-SP | SFTF-H + det | 6.235 |
| E-B | proposed | 2.125 |
| E-B | FD-FxNLMS | 0.202 |
| E-B | MFBLMS | 0.201 |
| E-B | convex FD-FxNLMS | 0.295 |
| E-B | FDKF | 0.237 |
| E-B | D1 FD-FxNLMS + det | 0.189 |
| E-B | D2 switching FD-FxNLMS + det | 0.250 |
| E-B | D3 FDKF + det | 0.217 |
| E-B | RLS | 4.402 |
| E-B | VFF-RLS | 4.635 |
| E-B | RLS + CUSUM | 5.586 |
| E-B | RLS + det | 4.445 |
| E-B | SFTF-H + det | 1.363 |
| E-B | abl_old_apcg | 2.457 |
| E-B | abl_tailgain | 2.594 |
| E-B | abl_restart | 2.003 |
| E-B | abl_no_detector | 1.473 |
| E-C | proposed | 3.076 |
| E-C | FD-FxNLMS | 0.305 |
| E-C | MFBLMS | 0.301 |
| E-C | convex FD-FxNLMS | 0.392 |
| E-C | FDKF | 0.319 |
| E-C | D1 FD-FxNLMS + det | 0.284 |
| E-C | D2 switching FD-FxNLMS + det | 0.344 |
| E-C | D3 FDKF + det | 0.326 |
| E-C | RLS | 6.098 |
| E-C | VFF-RLS | 5.320 |
| E-C | RLS + CUSUM | 6.646 |
| E-C | RLS + det | 5.980 |
| E-C | SFTF-H + det | 3.945 |
| E-C | abl_old_apcg | 2.763 |
| E-C | abl_tailgain | 3.650 |
| E-C | abl_restart | 2.470 |
| E-C | abl_no_detector | 1.887 |
| E-MM | proposed | 2.819 |
| E-MM | FD-FxNLMS | 0.127 |
| E-MM | MFBLMS | 0.158 |
| E-MM | convex FD-FxNLMS | 0.205 |
| E-MM | FDKF | 0.188 |
| E-MM | D1 FD-FxNLMS + det | 0.145 |
| E-MM | D2 switching FD-FxNLMS + det | 0.287 |
| E-MM | D3 FDKF + det | 0.212 |
| E-MM | RLS | 5.355 |
| E-MM | VFF-RLS | 5.588 |
| E-MM | RLS + CUSUM | 5.847 |
| E-MM | RLS + det | 5.458 |
| E-MM | SFTF-H + det | 3.883 |
| E-SE | proposed | 2.735 |
| E-SE | FD-FxNLMS | 0.112 |
| E-SE | MFBLMS | 0.132 |
| E-SE | convex FD-FxNLMS | 0.193 |
| E-SE | FDKF | 0.158 |
| E-SE | D1 FD-FxNLMS + det | 0.128 |
| E-SE | D2 switching FD-FxNLMS + det | 0.194 |
| E-SE | D3 FDKF + det | 0.159 |
| E-SE | RLS | 4.179 |
| E-SE | VFF-RLS | 4.281 |
| E-SE | RLS + CUSUM | 4.401 |
| E-SE | RLS + det | 4.225 |
| E-SE | SFTF-H + det | 3.762 |
