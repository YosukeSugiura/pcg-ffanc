# Rule 17d 再評価

集計済みセット E-A, E-B, E-C, E-MM, E-SE, E-SP, E-SW

| 手法 | 指標 | 対の数 | 旧設定の中央値 | 新設定の中央値 |
|---|---|---:|---:|---:|
| D2 switching FD-FxNLMS + det | NR_early | 2600 | -9.65162 | -9.67921 |
| D2 switching FD-FxNLMS + det | NR_late | 2600 | -14.96335 | -14.98145 |
| D2 switching FD-FxNLMS + det | Tr_common | 1421 | 0.44800 | 0.44800 |
| D3 FDKF + det | NR_early | 2600 | -3.41326 | -7.53671 |
| D3 FDKF + det | NR_late | 2600 | -11.54590 | -13.57214 |
| D3 FDKF + det | Tr_common | 1421 | 1.61600 | 1.18400 |
| FDKF | NR_early | 2600 | -7.42551 | -7.81498 |
| FDKF | NR_late | 2600 | -14.05614 | -13.95421 |
| FDKF | Tr_common | 1421 | 0.94400 | 0.89600 |
| RLS + CUSUM | NR_early | 2600 | -10.59454 | -10.54571 |
| RLS + CUSUM | NR_late | 2600 | -15.62454 | -15.67413 |
| RLS + CUSUM | Tr_common | 1421 | 0.19200 | 0.19200 |
| RLS + det | NR_early | 2600 | -11.01236 | -11.20816 |
| RLS + det | NR_late | 2600 | -15.64699 | -15.64451 |
| RLS + det | Tr_common | 1421 | 0.17600 | 0.17600 |
| SFTF-H + det | NR_early | 2600 | -11.01643 | -11.21133 |
| SFTF-H + det | NR_late | 2600 | -15.64617 | -15.64309 |
| SFTF-H + det | Tr_common | 1421 | 0.17600 | 0.17600 |
| VFF-RLS | NR_early | 2600 | -8.36499 | -8.47080 |
| VFF-RLS | NR_late | 2600 | -15.36207 | -15.33399 |
| VFF-RLS | Tr_common | 1421 | 0.43200 | 0.41600 |
| convex FD-FxNLMS | NR_early | 2600 | -9.67849 | -9.72152 |
| convex FD-FxNLMS | NR_late | 2600 | -15.03592 | -15.04666 |
| convex FD-FxNLMS | Tr_common | 1421 | 0.41600 | 0.41600 |

| セット | パート | 欠けている run |
|---|---:|---:|

| 部屋 | 層 | 区分 | 指標 | better | worse | mixed | no decision |
|---|---|---|---|---:|---:|---:|---:|
| A | FD | at_least_20 | A1 | 144 | 0 | 0 | 31 |
| A | FD | at_least_20 | A1+A2 | 146 | 0 | 0 | 29 |
| A | FD | at_least_20 | A2 | 124 | 0 | 0 | 51 |
| A | FD | at_least_20 | Tr_common | 92 | 0 | 0 | 13 |
| A | FD | at_least_20 | Tr_own | 67 | 1 | 0 | 37 |
| A | FD | at_least_20 | Tr_sensitivity | 69 | 0 | 0 | 36 |
| A | FD | stationary | A1+A2 | 14 | 0 | 0 | 0 |
| A | FD | stationary | A2 | 9 | 0 | 0 | 5 |
| A | FD | under_20 | A1 | 6 | 0 | 0 | 8 |
| A | FD | under_20 | A1+A2 | 9 | 0 | 0 | 5 |
| A | FD | under_20 | A2 | 9 | 0 | 0 | 5 |
| A | FD | under_20 | Tr_common | 6 | 0 | 0 | 8 |
| A | FD | under_20 | Tr_own | 0 | 0 | 0 | 14 |
| A | FD | under_20 | Tr_sensitivity | 2 | 0 | 0 | 12 |
| A | RLS | at_least_20 | A1 | 45 | 0 | 0 | 30 |
| A | RLS | at_least_20 | A1+A2 | 46 | 0 | 0 | 29 |
| A | RLS | at_least_20 | A2 | 9 | 0 | 0 | 66 |
| A | RLS | at_least_20 | Tr_common | 24 | 0 | 0 | 21 |
| A | RLS | at_least_20 | Tr_own | 24 | 0 | 0 | 21 |
| A | RLS | at_least_20 | Tr_sensitivity | 20 | 0 | 0 | 25 |
| A | RLS | stationary | A1+A2 | 4 | 0 | 0 | 2 |
| A | RLS | stationary | A2 | 0 | 0 | 0 | 6 |
| A | RLS | under_20 | A1 | 0 | 0 | 0 | 6 |
| A | RLS | under_20 | A1+A2 | 0 | 0 | 0 | 6 |
| A | RLS | under_20 | A2 | 0 | 0 | 0 | 6 |
| A | RLS | under_20 | Tr_common | 0 | 0 | 0 | 6 |
| A | RLS | under_20 | Tr_own | 0 | 0 | 0 | 6 |
| A | RLS | under_20 | Tr_sensitivity | 0 | 0 | 0 | 6 |
| B | FD | at_least_20 | A1 | 17 | 0 | 0 | 11 |
| B | FD | at_least_20 | A1+A2 | 19 | 0 | 0 | 9 |
| B | FD | at_least_20 | A2 | 18 | 0 | 0 | 10 |
| B | FD | at_least_20 | Tr_common | 9 | 0 | 0 | 12 |
| B | FD | at_least_20 | Tr_own | 3 | 2 | 0 | 16 |
| B | FD | at_least_20 | Tr_sensitivity | 10 | 0 | 0 | 11 |
| B | FD | stationary | A1+A2 | 12 | 0 | 1 | 1 |
| B | FD | stationary | A2 | 11 | 0 | 0 | 3 |
| B | FD | under_20 | A1 | 4 | 0 | 0 | 10 |
| B | FD | under_20 | A1+A2 | 12 | 0 | 0 | 2 |
| B | FD | under_20 | A2 | 12 | 0 | 0 | 2 |
| B | FD | under_20 | Tr_common | 3 | 0 | 0 | 4 |
| B | FD | under_20 | Tr_own | 0 | 0 | 0 | 7 |
| B | FD | under_20 | Tr_sensitivity | 0 | 0 | 0 | 7 |
| B | RLS | at_least_20 | A1 | 5 | 0 | 0 | 7 |
| B | RLS | at_least_20 | A1+A2 | 5 | 0 | 0 | 7 |
| B | RLS | at_least_20 | A2 | 2 | 0 | 0 | 10 |
| B | RLS | at_least_20 | Tr_common | 3 | 0 | 0 | 6 |
| B | RLS | at_least_20 | Tr_own | 2 | 1 | 0 | 6 |
| B | RLS | at_least_20 | Tr_sensitivity | 1 | 0 | 0 | 8 |
| B | RLS | stationary | A1+A2 | 4 | 0 | 0 | 2 |
| B | RLS | stationary | A2 | 0 | 0 | 0 | 6 |
| B | RLS | under_20 | A1 | 0 | 0 | 0 | 6 |
| B | RLS | under_20 | A1+A2 | 1 | 0 | 0 | 5 |
| B | RLS | under_20 | A2 | 1 | 0 | 0 | 5 |
| B | RLS | under_20 | Tr_common | 0 | 0 | 0 | 3 |
| B | RLS | under_20 | Tr_own | 0 | 0 | 0 | 3 |
| B | RLS | under_20 | Tr_sensitivity | 0 | 0 | 0 | 3 |
| C | FD | at_least_20 | A1 | 10 | 0 | 0 | 11 |
| C | FD | at_least_20 | A1+A2 | 14 | 0 | 0 | 7 |
| C | FD | at_least_20 | A2 | 14 | 0 | 0 | 7 |
| C | FD | at_least_20 | Tr_common | 7 | 0 | 0 | 7 |
| C | FD | at_least_20 | Tr_own | 2 | 5 | 0 | 7 |
| C | FD | at_least_20 | Tr_sensitivity | 4 | 0 | 0 | 10 |
| C | FD | stationary | A1+A2 | 14 | 0 | 0 | 0 |
| C | FD | stationary | A2 | 12 | 0 | 0 | 2 |
| C | FD | under_20 | A1 | 12 | 1 | 0 | 8 |
| C | FD | under_20 | A1+A2 | 14 | 1 | 0 | 6 |
| C | FD | under_20 | A2 | 14 | 1 | 0 | 6 |
| C | FD | under_20 | Tr_common | 3 | 1 | 0 | 10 |
| C | FD | under_20 | Tr_own | 0 | 3 | 0 | 11 |
| C | FD | under_20 | Tr_sensitivity | 0 | 2 | 0 | 12 |
| C | RLS | at_least_20 | A1 | 0 | 0 | 0 | 9 |
| C | RLS | at_least_20 | A1+A2 | 0 | 0 | 0 | 9 |
| C | RLS | at_least_20 | A2 | 0 | 0 | 0 | 9 |
| C | RLS | at_least_20 | Tr_common | 0 | 0 | 0 | 6 |
| C | RLS | at_least_20 | Tr_own | 0 | 3 | 0 | 3 |
| C | RLS | at_least_20 | Tr_sensitivity | 0 | 0 | 0 | 6 |
| C | RLS | stationary | A1+A2 | 6 | 0 | 0 | 0 |
| C | RLS | stationary | A2 | 1 | 0 | 0 | 5 |
| C | RLS | under_20 | A1 | 0 | 0 | 0 | 9 |
| C | RLS | under_20 | A1+A2 | 2 | 0 | 0 | 7 |
| C | RLS | under_20 | A2 | 2 | 0 | 0 | 7 |
| C | RLS | under_20 | Tr_common | 0 | 1 | 0 | 5 |
| C | RLS | under_20 | Tr_own | 0 | 3 | 0 | 3 |
| C | RLS | under_20 | Tr_sensitivity | 0 | 1 | 0 | 5 |
| E-SE | FD | at_least_20 | A1 | 50 | 0 | 0 | 6 |
| E-SE | FD | at_least_20 | A1+A2 | 50 | 0 | 0 | 6 |
| E-SE | FD | at_least_20 | A2 | 40 | 0 | 0 | 16 |
| E-SE | FD | at_least_20 | Tr_common | 28 | 0 | 0 | 0 |
| E-SE | FD | at_least_20 | Tr_own | 26 | 0 | 0 | 2 |
| E-SE | FD | at_least_20 | Tr_sensitivity | 21 | 0 | 0 | 7 |
| E-SE | FD | stationary | A1+A2 | 24 | 0 | 0 | 4 |
| E-SE | FD | stationary | A2 | 19 | 0 | 0 | 9 |
| E-SE | RLS | at_least_20 | A1 | 17 | 0 | 0 | 7 |
| E-SE | RLS | at_least_20 | A1+A2 | 17 | 0 | 0 | 7 |
| E-SE | RLS | at_least_20 | A2 | 5 | 0 | 0 | 19 |
| E-SE | RLS | at_least_20 | Tr_common | 11 | 0 | 0 | 1 |
| E-SE | RLS | at_least_20 | Tr_own | 11 | 0 | 0 | 1 |
| E-SE | RLS | at_least_20 | Tr_sensitivity | 6 | 0 | 0 | 6 |
| E-SE | RLS | stationary | A1+A2 | 10 | 0 | 0 | 2 |
| E-SE | RLS | stationary | A2 | 0 | 0 | 0 | 12 |
| M_MM | FD | at_least_20 | A1 | 43 | 0 | 0 | 13 |
| M_MM | FD | at_least_20 | A1+A2 | 54 | 0 | 0 | 2 |
| M_MM | FD | at_least_20 | A2 | 54 | 0 | 0 | 2 |
| M_MM | FD | at_least_20 | Tr_common | 45 | 0 | 0 | 11 |
| M_MM | FD | at_least_20 | Tr_own | 23 | 4 | 0 | 29 |
| M_MM | FD | at_least_20 | Tr_sensitivity | 34 | 0 | 0 | 22 |
| M_MM | RLS | at_least_20 | A1 | 15 | 0 | 0 | 9 |
| M_MM | RLS | at_least_20 | A1+A2 | 15 | 0 | 0 | 9 |
| M_MM | RLS | at_least_20 | A2 | 2 | 0 | 0 | 22 |
| M_MM | RLS | at_least_20 | Tr_common | 8 | 2 | 0 | 14 |
| M_MM | RLS | at_least_20 | Tr_own | 8 | 4 | 0 | 12 |
| M_MM | RLS | at_least_20 | Tr_sensitivity | 6 | 0 | 0 | 18 |
