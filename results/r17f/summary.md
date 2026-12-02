# Rule 17f E-LAB

18 条件 × 40 シード × 13 手法。減衰量は正方向で表示。
対差は提案法 − 比較法。L2 は記述と非劣性。Holm と Bonferroni は E-LAB セット単位。

| 集計 | L2 の非劣性 | Bonferroni | 比較数 |
|---|---:|---:|---:|
| f | 21 | 20 | 32 |
| t | 16 | 16 | 16 |
| main_changes | 37 | 36 | 48 |
| main_all | 41 | 40 | 56 |
| supplement | 16 | 16 | 16 |

## 主条件

| 条件 | 雑音 | 手法 | A_early [dB] | A_late [dB] | T_r [s] | 未再収束 |
|---|---|---|---:|---:|---:|---:|
| LAB R02_f | ar1 | proposed | 7.37455 | 8.47824 | 0.07200 | 0/40 |
| LAB R02_f | ar1 | FD-FxNLMS | 3.72198 | 4.45396 | 1.08800 | 6/40 |
| LAB R02_f | ar1 | MFBLMS | 4.02248 | 5.78686 | 1.36000 | 2/40 |
| LAB R02_f | ar1 | convex FD-FxNLMS | 4.10976 | 4.66681 | 1.20800 | 3/40 |
| LAB R02_f | ar1 | FDKF | 3.15907 | 3.01907 | 1.75200 | 11/40 |
| LAB R02_f | ar1 | D1 FD-FxNLMS + det | 3.87149 | 4.45396 | 1.07200 | 5/40 |
| LAB R02_f | ar1 | D2 switching FD-FxNLMS + det | 3.90652 | 4.40095 | 1.08800 | 4/40 |
| LAB R02_f | ar1 | D3 FDKF + det | 2.28554 | 2.86622 | 2.07200 | 11/40 |
| LAB R02_f | ar1 | RLS | 7.57593 | 7.72087 | 0.06400 | 0/40 |
| LAB R02_f | ar1 | VFF-RLS | 7.22731 | 7.79656 | 0.07200 | 0/40 |
| LAB R02_f | ar1 | RLS + CUSUM | 7.91363 | 8.16318 | 0.00000 | 0/40 |
| LAB R02_f | ar1 | RLS + det | 7.84727 | 9.03873 | 0.00000 | 0/40 |
| LAB R02_f | ar1 | SFTF-H + det | 7.84561 | 9.02503 | 0.00000 | 0/40 |
| LAB R05_f | ar1 | proposed | 7.51964 | 11.88680 | 0.12800 | 0/40 |
| LAB R05_f | ar1 | FD-FxNLMS | 3.00869 | 5.66712 | 0.87200 | 0/40 |
| LAB R05_f | ar1 | MFBLMS | 3.20362 | 6.73315 | 1.36000 | 0/40 |
| LAB R05_f | ar1 | convex FD-FxNLMS | 3.62759 | 6.21943 | 0.62400 | 0/40 |
| LAB R05_f | ar1 | FDKF | 2.58240 | 4.59265 | 0.93600 | 1/40 |
| LAB R05_f | ar1 | D1 FD-FxNLMS + det | 3.37402 | 5.84203 | 0.80800 | 1/40 |
| LAB R05_f | ar1 | D2 switching FD-FxNLMS + det | 3.74143 | 6.55321 | 0.58400 | 0/40 |
| LAB R05_f | ar1 | D3 FDKF + det | -0.40222 | 4.14233 | 1.65600 | 3/40 |
| LAB R05_f | ar1 | RLS | 6.71467 | 10.93314 | 0.18400 | 0/40 |
| LAB R05_f | ar1 | VFF-RLS | 6.25814 | 11.00887 | 0.19200 | 0/40 |
| LAB R05_f | ar1 | RLS + CUSUM | 7.35412 | 12.24808 | 0.15200 | 0/40 |
| LAB R05_f | ar1 | RLS + det | 6.88159 | 12.34475 | 0.16000 | 0/40 |
| LAB R05_f | ar1 | SFTF-H + det | 6.89742 | 12.25529 | 0.16000 | 0/40 |
| LAB R10_f | ar1 | proposed | 5.72582 | 12.29104 | 0.14400 | 0/40 |
| LAB R10_f | ar1 | FD-FxNLMS | 1.75328 | 5.74452 | 0.87200 | 2/40 |
| LAB R10_f | ar1 | MFBLMS | 1.94614 | 6.35154 | 1.64000 | 0/40 |
| LAB R10_f | ar1 | convex FD-FxNLMS | 2.65031 | 6.08008 | 0.63200 | 0/40 |
| LAB R10_f | ar1 | FDKF | 0.72076 | 4.14356 | 1.41600 | 2/40 |
| LAB R10_f | ar1 | D1 FD-FxNLMS + det | 2.71405 | 5.77248 | 0.72800 | 2/40 |
| LAB R10_f | ar1 | D2 switching FD-FxNLMS + det | 3.02779 | 6.40050 | 0.49600 | 0/40 |
| LAB R10_f | ar1 | D3 FDKF + det | -2.84891 | 3.20408 | 1.80000 | 3/40 |
| LAB R10_f | ar1 | RLS | 3.90672 | 10.95117 | 0.24800 | 0/40 |
| LAB R10_f | ar1 | VFF-RLS | 3.15479 | 11.09582 | 0.27200 | 0/40 |
| LAB R10_f | ar1 | RLS + CUSUM | 5.03298 | 12.52740 | 0.16000 | 0/40 |
| LAB R10_f | ar1 | RLS + det | 5.35672 | 12.70718 | 0.16000 | 0/40 |
| LAB R10_f | ar1 | SFTF-H + det | 5.37345 | 12.60632 | 0.16000 | 0/40 |
| LAB R10_t | ar1 | proposed | 5.98042 | 9.15324 | 0.09600 | 0/40 |
| LAB R10_t | ar1 | FD-FxNLMS | 3.32962 | 6.40791 | 0.37600 | 0/40 |
| LAB R10_t | ar1 | MFBLMS | 4.11026 | 6.84512 | 0.25600 | 0/40 |
| LAB R10_t | ar1 | convex FD-FxNLMS | 3.69038 | 6.29151 | 0.22400 | 0/40 |
| LAB R10_t | ar1 | FDKF | 3.12415 | 5.19783 | 0.33600 | 0/40 |
| LAB R10_t | ar1 | D1 FD-FxNLMS + det | 3.49534 | 6.42531 | 0.39200 | 0/40 |
| LAB R10_t | ar1 | D2 switching FD-FxNLMS + det | 3.39704 | 6.42765 | 0.46400 | 0/40 |
| LAB R10_t | ar1 | D3 FDKF + det | 2.41534 | 5.18567 | 0.46400 | 0/40 |
| LAB R10_t | ar1 | RLS | 5.99562 | 7.10702 | 0.08000 | 0/40 |
| LAB R10_t | ar1 | VFF-RLS | 5.83014 | 7.20695 | 0.08800 | 0/40 |
| LAB R10_t | ar1 | RLS + CUSUM | 5.81092 | 7.42789 | 0.07200 | 0/40 |
| LAB R10_t | ar1 | RLS + det | 5.67680 | 9.00217 | 0.07200 | 0/40 |
| LAB R10_t | ar1 | SFTF-H + det | 5.68189 | 9.00252 | 0.07200 | 0/40 |
| LAB R20_f | ar1 | proposed | -0.39166 | 13.29043 | 0.23200 | 0/40 |
| LAB R20_f | ar1 | FD-FxNLMS | -3.21968 | 8.93113 | 0.78400 | 0/40 |
| LAB R20_f | ar1 | MFBLMS | -2.29804 | 4.22006 | 2.41600 | 1/40 |
| LAB R20_f | ar1 | convex FD-FxNLMS | -2.75422 | 10.26075 | 0.67200 | 0/40 |
| LAB R20_f | ar1 | FDKF | -4.94973 | 5.89144 | 0.90400 | 1/40 |
| LAB R20_f | ar1 | D1 FD-FxNLMS + det | -3.63856 | 8.29936 | 0.81600 | 0/40 |
| LAB R20_f | ar1 | D2 switching FD-FxNLMS + det | -3.69508 | 8.82235 | 0.78400 | 0/40 |
| LAB R20_f | ar1 | D3 FDKF + det | -10.07128 | 2.32445 | 1.63200 | 4/40 |
| LAB R20_f | ar1 | RLS | -5.35374 | 15.33111 | 0.19200 | 0/40 |
| LAB R20_f | ar1 | VFF-RLS | -7.27498 | 15.56663 | 0.20800 | 0/40 |
| LAB R20_f | ar1 | RLS + CUSUM | -4.69638 | 16.79018 | 0.17600 | 0/40 |
| LAB R20_f | ar1 | RLS + det | -5.08577 | 16.79923 | 0.17600 | 0/40 |
| LAB R20_f | ar1 | SFTF-H + det | -5.05238 | 16.76792 | 0.17600 | 0/40 |
| LAB R20_t | ar1 | proposed | 5.14388 | 8.13763 | 0.16000 | 0/40 |
| LAB R20_t | ar1 | FD-FxNLMS | 2.37288 | 5.95338 | 0.48800 | 0/40 |
| LAB R20_t | ar1 | MFBLMS | 2.26069 | 5.68441 | 0.90400 | 0/40 |
| LAB R20_t | ar1 | convex FD-FxNLMS | 2.56254 | 5.91609 | 0.40800 | 0/40 |
| LAB R20_t | ar1 | FDKF | 1.51440 | 4.99161 | 0.60000 | 0/40 |
| LAB R20_t | ar1 | D1 FD-FxNLMS + det | 2.61757 | 5.96537 | 0.39200 | 0/40 |
| LAB R20_t | ar1 | D2 switching FD-FxNLMS + det | 2.88898 | 6.05232 | 0.32000 | 0/40 |
| LAB R20_t | ar1 | D3 FDKF + det | 0.15072 | 4.72161 | 0.76000 | 0/40 |
| LAB R20_t | ar1 | RLS | 3.85116 | 5.86082 | 0.23200 | 0/40 |
| LAB R20_t | ar1 | VFF-RLS | 3.70667 | 5.93779 | 0.24000 | 0/40 |
| LAB R20_t | ar1 | RLS + CUSUM | 3.79998 | 5.94990 | 0.20800 | 0/40 |
| LAB R20_t | ar1 | RLS + det | 4.08324 | 8.15637 | 0.24000 | 0/40 |
| LAB R20_t | ar1 | SFTF-H + det | 4.13672 | 8.18969 | 0.24000 | 0/40 |
| S8 stationary | ar1 | proposed | 3.67255 | 8.35570 | — | — |
| S8 stationary | ar1 | FD-FxNLMS | 2.45890 | 5.19778 | — | — |
| S8 stationary | ar1 | MFBLMS | 1.52679 | 6.04833 | — | — |
| S8 stationary | ar1 | convex FD-FxNLMS | 2.09073 | 5.03433 | — | — |
| S8 stationary | ar1 | FDKF | -0.51612 | 3.38088 | — | — |
| S8 stationary | ar1 | D1 FD-FxNLMS + det | 2.45890 | 5.19778 | — | — |
| S8 stationary | ar1 | D2 switching FD-FxNLMS + det | 2.76621 | 5.08691 | — | — |
| S8 stationary | ar1 | D3 FDKF + det | -0.51612 | 3.38088 | — | — |
| S8 stationary | ar1 | RLS | 2.28595 | 7.18988 | — | — |
| S8 stationary | ar1 | VFF-RLS | 0.47126 | 7.30943 | — | — |
| S8 stationary | ar1 | RLS + CUSUM | 2.42191 | 8.51678 | — | — |
| S8 stationary | ar1 | RLS + det | 2.72678 | 9.02165 | — | — |
| S8 stationary | ar1 | SFTF-H + det | 2.76619 | 9.02155 | — | — |
| LAB R02_f | harmonic | proposed | 14.45321 | 15.84650 | 0.12800 | 0/40 |
| LAB R02_f | harmonic | FD-FxNLMS | 10.70063 | 13.09125 | 1.16000 | 0/40 |
| LAB R02_f | harmonic | MFBLMS | 10.14826 | 12.63890 | 1.90400 | 5/40 |
| LAB R02_f | harmonic | convex FD-FxNLMS | 10.65416 | 12.94067 | 1.06400 | 0/40 |
| LAB R02_f | harmonic | FDKF | 9.19140 | 11.76209 | 2.08000 | 9/40 |
| LAB R02_f | harmonic | D1 FD-FxNLMS + det | 10.64555 | 13.01052 | 1.23200 | 0/40 |
| LAB R02_f | harmonic | D2 switching FD-FxNLMS + det | 10.66048 | 13.38415 | 0.70400 | 0/40 |
| LAB R02_f | harmonic | D3 FDKF + det | 3.24456 | 10.29153 | 3.00000 | 14/40 |
| LAB R02_f | harmonic | RLS | 14.15458 | 15.60244 | 0.12800 | 0/40 |
| LAB R02_f | harmonic | VFF-RLS | 13.98652 | 15.70119 | 0.14400 | 0/40 |
| LAB R02_f | harmonic | RLS + CUSUM | 14.05576 | 16.49394 | 0.16800 | 0/40 |
| LAB R02_f | harmonic | RLS + det | 13.83793 | 16.43591 | 0.20000 | 0/40 |
| LAB R02_f | harmonic | SFTF-H + det | 13.82286 | 16.28109 | 0.20000 | 0/40 |
| LAB R05_f | harmonic | proposed | 13.23998 | 17.42840 | 0.11200 | 0/40 |
| LAB R05_f | harmonic | FD-FxNLMS | 7.09916 | 14.14634 | 0.63200 | 0/40 |
| LAB R05_f | harmonic | MFBLMS | 5.59983 | 12.64238 | 1.87200 | 3/40 |
| LAB R05_f | harmonic | convex FD-FxNLMS | 8.30359 | 14.00543 | 0.73600 | 0/40 |
| LAB R05_f | harmonic | FDKF | 6.24585 | 12.93180 | 1.41600 | 8/40 |
| LAB R05_f | harmonic | D1 FD-FxNLMS + det | 8.24762 | 14.06429 | 0.95200 | 0/40 |
| LAB R05_f | harmonic | D2 switching FD-FxNLMS + det | 8.61503 | 14.54645 | 0.48800 | 0/40 |
| LAB R05_f | harmonic | D3 FDKF + det | 1.79822 | 10.51676 | 2.49600 | 11/40 |
| LAB R05_f | harmonic | RLS | 7.54135 | 17.29247 | 0.36800 | 0/40 |
| LAB R05_f | harmonic | VFF-RLS | 7.23345 | 17.38942 | 0.40000 | 0/40 |
| LAB R05_f | harmonic | RLS + CUSUM | 10.49708 | 18.06824 | 0.13600 | 0/40 |
| LAB R05_f | harmonic | RLS + det | 12.01745 | 17.94573 | 0.12800 | 0/40 |
| LAB R05_f | harmonic | SFTF-H + det | 12.00049 | 17.83705 | 0.12800 | 0/40 |
| LAB R10_f | harmonic | proposed | 11.61799 | 17.85060 | 0.14400 | 0/40 |
| LAB R10_f | harmonic | FD-FxNLMS | 3.28841 | 14.92033 | 0.81600 | 0/40 |
| LAB R10_f | harmonic | MFBLMS | 0.59613 | 11.44580 | 2.16800 | 3/40 |
| LAB R10_f | harmonic | convex FD-FxNLMS | 5.10179 | 14.93469 | 0.68000 | 0/40 |
| LAB R10_f | harmonic | FDKF | 1.27916 | 12.66626 | 1.80000 | 7/40 |
| LAB R10_f | harmonic | D1 FD-FxNLMS + det | 5.27221 | 14.84293 | 0.84000 | 0/40 |
| LAB R10_f | harmonic | D2 switching FD-FxNLMS + det | 5.36997 | 15.03535 | 0.69600 | 0/40 |
| LAB R10_f | harmonic | D3 FDKF + det | -0.65429 | 9.34743 | 2.50400 | 10/40 |
| LAB R10_f | harmonic | RLS | 3.01516 | 17.45604 | 0.43200 | 0/40 |
| LAB R10_f | harmonic | VFF-RLS | 2.37349 | 17.54265 | 0.45600 | 0/40 |
| LAB R10_f | harmonic | RLS + CUSUM | 6.68095 | 18.37803 | 0.14400 | 0/40 |
| LAB R10_f | harmonic | RLS + det | 7.56463 | 18.35114 | 0.14400 | 0/40 |
| LAB R10_f | harmonic | SFTF-H + det | 7.56307 | 18.29773 | 0.14400 | 0/40 |
| LAB R10_t | harmonic | proposed | 13.37578 | 16.83294 | 0.09600 | 0/40 |
| LAB R10_t | harmonic | FD-FxNLMS | 6.09875 | 14.58007 | 0.76800 | 0/40 |
| LAB R10_t | harmonic | MFBLMS | 8.18305 | 13.66004 | 0.97600 | 3/40 |
| LAB R10_t | harmonic | convex FD-FxNLMS | 8.92191 | 14.85653 | 0.35200 | 0/40 |
| LAB R10_t | harmonic | FDKF | 8.27578 | 13.56283 | 0.77600 | 0/40 |
| LAB R10_t | harmonic | D1 FD-FxNLMS + det | 7.52562 | 14.67940 | 0.50400 | 0/40 |
| LAB R10_t | harmonic | D2 switching FD-FxNLMS + det | 8.01609 | 14.21690 | 0.94400 | 0/40 |
| LAB R10_t | harmonic | D3 FDKF + det | 2.52679 | 11.37364 | 1.71200 | 3/40 |
| LAB R10_t | harmonic | RLS | 9.49569 | 15.80120 | 0.28800 | 0/40 |
| LAB R10_t | harmonic | VFF-RLS | 9.26111 | 15.94044 | 0.30400 | 0/40 |
| LAB R10_t | harmonic | RLS + CUSUM | 11.51757 | 17.01022 | 0.12800 | 0/40 |
| LAB R10_t | harmonic | RLS + det | 13.02806 | 17.06798 | 0.12000 | 0/40 |
| LAB R10_t | harmonic | SFTF-H + det | 13.03626 | 17.04453 | 0.12000 | 0/40 |
| LAB R20_f | harmonic | proposed | 1.50312 | 18.23987 | 0.19200 | 0/40 |
| LAB R20_f | harmonic | FD-FxNLMS | -3.71806 | 5.83222 | 2.94400 | 4/40 |
| LAB R20_f | harmonic | MFBLMS | -4.60850 | 7.09759 | 3.96800 | 30/40 |
| LAB R20_f | harmonic | convex FD-FxNLMS | -3.21894 | 8.64304 | 2.03200 | 0/40 |
| LAB R20_f | harmonic | FDKF | -5.71643 | 4.36342 | 3.96800 | 28/40 |
| LAB R20_f | harmonic | D1 FD-FxNLMS + det | -7.16969 | 1.53936 | 3.96800 | 21/40 |
| LAB R20_f | harmonic | D2 switching FD-FxNLMS + det | -4.37532 | 6.50513 | 3.00000 | 6/40 |
| LAB R20_f | harmonic | D3 FDKF + det | -9.14901 | 0.41951 | 3.96800 | 36/40 |
| LAB R20_f | harmonic | RLS | -5.54783 | 18.52499 | 0.31200 | 0/40 |
| LAB R20_f | harmonic | VFF-RLS | -7.60634 | 18.63705 | 0.33600 | 0/40 |
| LAB R20_f | harmonic | RLS + CUSUM | -3.10725 | 19.15831 | 0.19200 | 0/40 |
| LAB R20_f | harmonic | RLS + det | -2.09730 | 19.11019 | 0.17600 | 0/40 |
| LAB R20_f | harmonic | SFTF-H + det | -2.08108 | 19.07805 | 0.17600 | 0/40 |
| LAB R20_t | harmonic | proposed | 12.57186 | 16.27077 | 0.11200 | 0/40 |
| LAB R20_t | harmonic | FD-FxNLMS | 3.01366 | 13.18469 | 1.09600 | 0/40 |
| LAB R20_t | harmonic | MFBLMS | 2.30472 | 11.99825 | 1.52800 | 3/40 |
| LAB R20_t | harmonic | convex FD-FxNLMS | 5.22876 | 13.49967 | 0.73600 | 0/40 |
| LAB R20_t | harmonic | FDKF | 3.08487 | 13.06177 | 0.94400 | 0/40 |
| LAB R20_t | harmonic | D1 FD-FxNLMS + det | 4.58655 | 13.29116 | 0.98400 | 0/40 |
| LAB R20_t | harmonic | D2 switching FD-FxNLMS + det | 5.49624 | 12.72503 | 1.24800 | 0/40 |
| LAB R20_t | harmonic | D3 FDKF + det | 2.45789 | 11.66878 | 1.65600 | 0/40 |
| LAB R20_t | harmonic | RLS | 4.31606 | 14.99683 | 0.48000 | 0/40 |
| LAB R20_t | harmonic | VFF-RLS | 4.08667 | 15.11098 | 0.50400 | 0/40 |
| LAB R20_t | harmonic | RLS + CUSUM | 8.35431 | 16.29579 | 0.15200 | 0/40 |
| LAB R20_t | harmonic | RLS + det | 9.18085 | 16.44481 | 0.16000 | 0/40 |
| LAB R20_t | harmonic | SFTF-H + det | 9.17835 | 16.42997 | 0.16000 | 0/40 |
| S8 stationary | harmonic | proposed | 9.12773 | 15.89281 | — | — |
| S8 stationary | harmonic | FD-FxNLMS | 8.09473 | 13.60155 | — | — |
| S8 stationary | harmonic | MFBLMS | 4.29369 | 13.31659 | — | — |
| S8 stationary | harmonic | convex FD-FxNLMS | 7.04479 | 13.53812 | — | — |
| S8 stationary | harmonic | FDKF | 2.94693 | 12.17544 | — | — |
| S8 stationary | harmonic | D1 FD-FxNLMS + det | 8.09473 | 13.60155 | — | — |
| S8 stationary | harmonic | D2 switching FD-FxNLMS + det | 8.25882 | 13.63273 | — | — |
| S8 stationary | harmonic | D3 FDKF + det | 2.94693 | 12.17544 | — | — |
| S8 stationary | harmonic | RLS | 7.47552 | 15.35540 | — | — |
| S8 stationary | harmonic | VFF-RLS | 4.19530 | 15.54125 | — | — |
| S8 stationary | harmonic | RLS + CUSUM | 7.55591 | 16.59029 | — | — |
| S8 stationary | harmonic | RLS + det | 8.42974 | 16.63619 | — | — |
| S8 stationary | harmonic | SFTF-H + det | 8.45501 | 16.63502 | — | — |

| 条件 | 雑音 | 比較法 | 指標 | HL | 95% CI | 判定 | 非劣性 |
|---|---|---|---|---:|---|---|---|
| LAB R02_f | ar1 | FD-FxNLMS | A_early | 3.79527 | [3.12852, 4.44672] | better | — |
| LAB R02_f | ar1 | FD-FxNLMS | A_late | 4.04535 | [3.82193, 4.25556] | better | — |
| LAB R02_f | ar1 | FD-FxNLMS | T_r | -1.28800 | [-1.85600, -0.85600] | better | — |
| LAB R02_f | ar1 | MFBLMS | A_early | 3.26261 | [2.93087, 3.58384] | better | — |
| LAB R02_f | ar1 | MFBLMS | A_late | 2.67530 | [2.56733, 2.79295] | better | — |
| LAB R02_f | ar1 | MFBLMS | T_r | -1.32400 | [-1.66400, -0.95600] | better | — |
| LAB R02_f | ar1 | convex FD-FxNLMS | A_early | 3.31431 | [2.76162, 3.87562] | better | — |
| LAB R02_f | ar1 | convex FD-FxNLMS | A_late | 3.84831 | [3.61714, 4.06027] | better | — |
| LAB R02_f | ar1 | convex FD-FxNLMS | T_r | -1.29200 | [-1.77200, -0.91590] | better | — |
| LAB R02_f | ar1 | FDKF | A_early | 4.42323 | [3.75693, 5.19068] | better | — |
| LAB R02_f | ar1 | FDKF | A_late | 5.43073 | [5.09954, 5.81725] | better | — |
| LAB R02_f | ar1 | FDKF | T_r | -2.02400 | [-2.37210, -1.56800] | better | — |
| LAB R02_f | ar1 | D1 FD-FxNLMS + det | A_early | 3.78943 | [3.12161, 4.45452] | better | — |
| LAB R02_f | ar1 | D1 FD-FxNLMS + det | A_late | 4.03367 | [3.82485, 4.25338] | better | — |
| LAB R02_f | ar1 | D1 FD-FxNLMS + det | T_r | -1.22400 | [-1.76000, -0.81600] | better | — |
| LAB R02_f | ar1 | D2 switching FD-FxNLMS + det | A_early | 3.89994 | [3.26146, 4.59411] | better | — |
| LAB R02_f | ar1 | D2 switching FD-FxNLMS + det | A_late | 4.07858 | [3.84494, 4.32358] | better | — |
| LAB R02_f | ar1 | D2 switching FD-FxNLMS + det | T_r | -1.21600 | [-1.75600, -0.83200] | better | — |
| LAB R02_f | ar1 | D3 FDKF + det | A_early | 5.06483 | [4.41708, 5.65592] | better | — |
| LAB R02_f | ar1 | D3 FDKF + det | A_late | 5.58229 | [5.21522, 5.99053] | better | — |
| LAB R02_f | ar1 | D3 FDKF + det | T_r | -2.06400 | [-2.52800, -1.70000] | better | — |
| LAB R02_f | ar1 | RLS | A_early | -0.40679 | [-0.58706, -0.24785] | no decision | 成立 |
| LAB R02_f | ar1 | RLS | A_late | 0.73557 | [0.66044, 0.80375] | better | 成立 |
| LAB R02_f | ar1 | RLS | T_r | 0.00000 | [0.00000, 0.03200] | no decision | — |
| LAB R02_f | ar1 | VFF-RLS | A_early | -0.08103 | [-0.26964, 0.07399] | no decision | 成立 |
| LAB R02_f | ar1 | VFF-RLS | A_late | 0.67615 | [0.59974, 0.74242] | better | 成立 |
| LAB R02_f | ar1 | VFF-RLS | T_r | 0.00000 | [-0.01600, 0.01600] | no decision | — |
| LAB R02_f | ar1 | RLS + CUSUM | A_early | -0.54376 | [-0.71376, -0.39349] | no decision | 成立 |
| LAB R02_f | ar1 | RLS + CUSUM | A_late | 0.28722 | [0.08434, 0.56355] | no decision | 成立 |
| LAB R02_f | ar1 | RLS + CUSUM | T_r | 0.01600 | [0.00000, 0.06400] | no decision | — |
| LAB R02_f | ar1 | RLS + det | A_early | -0.39880 | [-0.51368, -0.26563] | — | 成立 |
| LAB R02_f | ar1 | RLS + det | A_late | -0.56903 | [-0.62406, -0.51301] | — | 未成立 |
| LAB R02_f | ar1 | RLS + det | T_r | 0.00000 | [0.00000, 0.03200] | — | — |
| LAB R02_f | ar1 | SFTF-H + det | A_early | -0.39528 | [-0.51375, -0.26515] | — | 成立 |
| LAB R02_f | ar1 | SFTF-H + det | A_late | -0.55599 | [-0.61447, -0.49140] | — | 未成立 |
| LAB R02_f | ar1 | SFTF-H + det | T_r | 0.00000 | [0.00000, 0.03200] | — | — |
| LAB R05_f | ar1 | FD-FxNLMS | A_early | 4.71797 | [4.14246, 5.23567] | better | — |
| LAB R05_f | ar1 | FD-FxNLMS | A_late | 6.06456 | [5.78505, 6.31434] | better | — |
| LAB R05_f | ar1 | FD-FxNLMS | T_r | -0.76800 | [-0.98800, -0.60800] | better | — |
| LAB R05_f | ar1 | MFBLMS | A_early | 4.18756 | [3.71818, 4.65888] | better | — |
| LAB R05_f | ar1 | MFBLMS | A_late | 5.05438 | [4.94859, 5.18994] | better | — |
| LAB R05_f | ar1 | MFBLMS | T_r | -1.22400 | [-1.40800, -1.04000] | better | — |
| LAB R05_f | ar1 | convex FD-FxNLMS | A_early | 4.01592 | [3.45958, 4.58173] | better | — |
| LAB R05_f | ar1 | convex FD-FxNLMS | A_late | 5.46596 | [5.18163, 5.75448] | better | — |
| LAB R05_f | ar1 | convex FD-FxNLMS | T_r | -0.50800 | [-0.86400, -0.37200] | better | — |
| LAB R05_f | ar1 | FDKF | A_early | 4.97900 | [4.39425, 5.61659] | better | — |
| LAB R05_f | ar1 | FDKF | A_late | 7.24472 | [6.87430, 7.64766] | better | — |
| LAB R05_f | ar1 | FDKF | T_r | -1.04000 | [-1.46400, -0.66400] | better | — |
| LAB R05_f | ar1 | D1 FD-FxNLMS + det | A_early | 4.34636 | [3.79808, 4.94233] | better | — |
| LAB R05_f | ar1 | D1 FD-FxNLMS + det | A_late | 5.99420 | [5.70606, 6.24071] | better | — |
| LAB R05_f | ar1 | D1 FD-FxNLMS + det | T_r | -0.69600 | [-0.99200, -0.50400] | better | — |
| LAB R05_f | ar1 | D2 switching FD-FxNLMS + det | A_early | 4.00092 | [3.40990, 4.77159] | better | — |
| LAB R05_f | ar1 | D2 switching FD-FxNLMS + det | A_late | 5.29873 | [4.99280, 5.60180] | better | — |
| LAB R05_f | ar1 | D2 switching FD-FxNLMS + det | T_r | -0.44800 | [-0.68800, -0.32000] | better | — |
| LAB R05_f | ar1 | D3 FDKF + det | A_early | 8.02769 | [7.38863, 8.65310] | better | — |
| LAB R05_f | ar1 | D3 FDKF + det | A_late | 7.82446 | [7.32671, 8.39136] | better | — |
| LAB R05_f | ar1 | D3 FDKF + det | T_r | -1.66400 | [-2.02010, -1.39200] | better | — |
| LAB R05_f | ar1 | RLS | A_early | 0.71162 | [0.30048, 1.04573] | no decision | 成立 |
| LAB R05_f | ar1 | RLS | A_late | 0.89963 | [0.80904, 0.98648] | better | 成立 |
| LAB R05_f | ar1 | RLS | T_r | -0.04000 | [-0.06400, -0.01600] | no decision | — |
| LAB R05_f | ar1 | VFF-RLS | A_early | 1.13172 | [0.78023, 1.46524] | better | 成立 |
| LAB R05_f | ar1 | VFF-RLS | A_late | 0.80686 | [0.72102, 0.89006] | better | 成立 |
| LAB R05_f | ar1 | VFF-RLS | T_r | -0.05600 | [-0.08000, -0.03200] | no decision | — |
| LAB R05_f | ar1 | RLS + CUSUM | A_early | 0.16063 | [-0.22034, 0.44852] | no decision | 成立 |
| LAB R05_f | ar1 | RLS + CUSUM | A_late | -0.38676 | [-0.45854, -0.31550] | no decision | 成立 |
| LAB R05_f | ar1 | RLS + CUSUM | T_r | -0.01600 | [-0.03200, -0.00800] | no decision | — |
| LAB R05_f | ar1 | RLS + det | A_early | 0.60004 | [0.39514, 0.88897] | — | 成立 |
| LAB R05_f | ar1 | RLS + det | A_late | -0.49399 | [-0.56059, -0.43466] | — | 未成立 |
| LAB R05_f | ar1 | RLS + det | T_r | -0.02400 | [-0.04000, -0.01600] | — | — |
| LAB R05_f | ar1 | SFTF-H + det | A_early | 0.61855 | [0.40916, 0.89376] | — | 成立 |
| LAB R05_f | ar1 | SFTF-H + det | A_late | -0.41896 | [-0.47800, -0.36387] | — | 成立 |
| LAB R05_f | ar1 | SFTF-H + det | T_r | -0.02400 | [-0.04000, -0.01600] | — | — |
| LAB R10_f | ar1 | FD-FxNLMS | A_early | 4.30167 | [3.70574, 4.87970] | better | — |
| LAB R10_f | ar1 | FD-FxNLMS | A_late | 6.57384 | [6.24223, 6.95096] | better | — |
| LAB R10_f | ar1 | FD-FxNLMS | T_r | -0.73600 | [-0.96800, -0.59200] | better | — |
| LAB R10_f | ar1 | MFBLMS | A_early | 3.96477 | [3.46259, 4.43965] | better | — |
| LAB R10_f | ar1 | MFBLMS | A_late | 5.92324 | [5.80421, 6.04308] | better | — |
| LAB R10_f | ar1 | MFBLMS | T_r | -1.49200 | [-1.66800, -1.34400] | better | — |
| LAB R10_f | ar1 | convex FD-FxNLMS | A_early | 3.39111 | [2.75111, 4.02457] | better | — |
| LAB R10_f | ar1 | convex FD-FxNLMS | A_late | 6.20178 | [5.85782, 6.59339] | better | — |
| LAB R10_f | ar1 | convex FD-FxNLMS | T_r | -0.51200 | [-0.72000, -0.36800] | better | — |
| LAB R10_f | ar1 | FDKF | A_early | 5.17649 | [4.63763, 5.66921] | better | — |
| LAB R10_f | ar1 | FDKF | A_late | 8.30836 | [7.84766, 8.73179] | better | — |
| LAB R10_f | ar1 | FDKF | T_r | -1.30800 | [-1.68000, -1.01600] | better | — |
| LAB R10_f | ar1 | D1 FD-FxNLMS + det | A_early | 3.26443 | [2.71853, 3.92579] | better | — |
| LAB R10_f | ar1 | D1 FD-FxNLMS + det | A_late | 6.51116 | [6.10927, 6.91182] | better | — |
| LAB R10_f | ar1 | D1 FD-FxNLMS + det | T_r | -0.56800 | [-0.75200, -0.43200] | better | — |
| LAB R10_f | ar1 | D2 switching FD-FxNLMS + det | A_early | 3.31494 | [2.59125, 4.11323] | better | — |
| LAB R10_f | ar1 | D2 switching FD-FxNLMS + det | A_late | 5.91214 | [5.48112, 6.29695] | better | — |
| LAB R10_f | ar1 | D2 switching FD-FxNLMS + det | T_r | -0.42400 | [-0.60800, -0.24000] | better | — |
| LAB R10_f | ar1 | D3 FDKF + det | A_early | 8.52907 | [7.98474, 9.04601] | better | — |
| LAB R10_f | ar1 | D3 FDKF + det | A_late | 9.11615 | [8.60257, 9.62181] | better | — |
| LAB R10_f | ar1 | D3 FDKF + det | T_r | -1.70800 | [-2.03200, -1.39200] | better | — |
| LAB R10_f | ar1 | RLS | A_early | 2.00077 | [1.55942, 2.35658] | better | 成立 |
| LAB R10_f | ar1 | RLS | A_late | 1.36425 | [1.29010, 1.43441] | better | 成立 |
| LAB R10_f | ar1 | RLS | T_r | -0.09600 | [-0.12800, -0.07200] | no decision | — |
| LAB R10_f | ar1 | VFF-RLS | A_early | 2.72933 | [2.27865, 3.18520] | better | 成立 |
| LAB R10_f | ar1 | VFF-RLS | A_late | 1.23051 | [1.16280, 1.29697] | better | 成立 |
| LAB R10_f | ar1 | VFF-RLS | T_r | -0.12800 | [-0.16000, -0.09600] | better | — |
| LAB R10_f | ar1 | RLS + CUSUM | A_early | 0.99369 | [0.60366, 1.33950] | no decision | 成立 |
| LAB R10_f | ar1 | RLS + CUSUM | A_late | -0.22706 | [-0.27686, -0.17274] | no decision | 成立 |
| LAB R10_f | ar1 | RLS + CUSUM | T_r | -0.00800 | [-0.01600, 0.00000] | no decision | — |
| LAB R10_f | ar1 | RLS + det | A_early | 0.75107 | [0.23830, 1.31699] | — | 成立 |
| LAB R10_f | ar1 | RLS + det | A_late | -0.36921 | [-0.40639, -0.32771] | — | 成立 |
| LAB R10_f | ar1 | RLS + det | T_r | 0.00000 | [-0.00800, 0.00800] | — | — |
| LAB R10_f | ar1 | SFTF-H + det | A_early | 0.73398 | [0.23582, 1.30257] | — | 成立 |
| LAB R10_f | ar1 | SFTF-H + det | A_late | -0.31166 | [-0.35250, -0.26945] | — | 成立 |
| LAB R10_f | ar1 | SFTF-H + det | T_r | 0.00000 | [-0.00800, 0.00800] | — | — |
| LAB R10_t | ar1 | FD-FxNLMS | A_early | 2.59731 | [1.96267, 3.41574] | better | — |
| LAB R10_t | ar1 | FD-FxNLMS | A_late | 2.88085 | [2.60372, 3.18801] | better | — |
| LAB R10_t | ar1 | FD-FxNLMS | T_r | -0.32400 | [-0.52800, -0.13600] | better | — |
| LAB R10_t | ar1 | MFBLMS | A_early | 1.81656 | [1.51800, 2.15695] | better | — |
| LAB R10_t | ar1 | MFBLMS | A_late | 2.24308 | [2.12872, 2.38662] | better | — |
| LAB R10_t | ar1 | MFBLMS | T_r | -0.16000 | [-0.27200, -0.05600] | no decision | — |
| LAB R10_t | ar1 | convex FD-FxNLMS | A_early | 2.18589 | [1.66732, 2.82188] | better | — |
| LAB R10_t | ar1 | convex FD-FxNLMS | A_late | 2.85140 | [2.57955, 3.12865] | better | — |
| LAB R10_t | ar1 | convex FD-FxNLMS | T_r | -0.22400 | [-0.39200, -0.08800] | better | — |
| LAB R10_t | ar1 | FDKF | A_early | 2.55371 | [1.94469, 3.08167] | better | — |
| LAB R10_t | ar1 | FDKF | A_late | 3.90049 | [3.53150, 4.39383] | better | — |
| LAB R10_t | ar1 | FDKF | T_r | -0.24400 | [-0.50400, -0.08800] | better | — |
| LAB R10_t | ar1 | D1 FD-FxNLMS + det | A_early | 2.61515 | [1.96584, 3.43716] | better | — |
| LAB R10_t | ar1 | D1 FD-FxNLMS + det | A_late | 2.84523 | [2.56118, 3.14713] | better | — |
| LAB R10_t | ar1 | D1 FD-FxNLMS + det | T_r | -0.29600 | [-0.49600, -0.14400] | better | — |
| LAB R10_t | ar1 | D2 switching FD-FxNLMS + det | A_early | 2.73774 | [2.05305, 3.54042] | better | — |
| LAB R10_t | ar1 | D2 switching FD-FxNLMS + det | A_late | 2.79354 | [2.52191, 3.10661] | better | — |
| LAB R10_t | ar1 | D2 switching FD-FxNLMS + det | T_r | -0.36800 | [-0.52800, -0.24000] | better | — |
| LAB R10_t | ar1 | D3 FDKF + det | A_early | 3.52008 | [2.67555, 4.34063] | better | — |
| LAB R10_t | ar1 | D3 FDKF + det | A_late | 3.91030 | [3.53661, 4.33414] | better | — |
| LAB R10_t | ar1 | D3 FDKF + det | T_r | -0.49600 | [-0.71200, -0.28800] | better | — |
| LAB R10_t | ar1 | RLS | A_early | -0.04055 | [-0.21955, 0.18465] | no decision | 成立 |
| LAB R10_t | ar1 | RLS | A_late | 2.10902 | [2.02639, 2.17591] | better | 成立 |
| LAB R10_t | ar1 | RLS | T_r | 0.00000 | [-0.01600, 0.00800] | no decision | — |
| LAB R10_t | ar1 | VFF-RLS | A_early | 0.18981 | [-0.01071, 0.42415] | no decision | 成立 |
| LAB R10_t | ar1 | VFF-RLS | A_late | 2.00425 | [1.92130, 2.07720] | better | 成立 |
| LAB R10_t | ar1 | VFF-RLS | T_r | -0.00800 | [-0.02400, 0.00800] | no decision | — |
| LAB R10_t | ar1 | RLS + CUSUM | A_early | 0.06361 | [-0.11334, 0.26559] | no decision | 成立 |
| LAB R10_t | ar1 | RLS + CUSUM | A_late | 1.57290 | [1.31141, 1.80526] | better | 成立 |
| LAB R10_t | ar1 | RLS + CUSUM | T_r | 0.00000 | [-0.04000, 0.00000] | no decision | — |
| LAB R10_t | ar1 | RLS + det | A_early | 0.20524 | [0.09477, 0.38946] | — | 成立 |
| LAB R10_t | ar1 | RLS + det | A_late | 0.07504 | [0.01424, 0.13566] | — | 成立 |
| LAB R10_t | ar1 | RLS + det | T_r | 0.00000 | [-0.00800, 0.00000] | — | — |
| LAB R10_t | ar1 | SFTF-H + det | A_early | 0.20280 | [0.09352, 0.36457] | — | 成立 |
| LAB R10_t | ar1 | SFTF-H + det | A_late | 0.06924 | [0.00916, 0.13259] | — | 成立 |
| LAB R10_t | ar1 | SFTF-H + det | T_r | 0.00000 | [-0.00800, 0.00000] | — | — |
| LAB R20_f | ar1 | FD-FxNLMS | A_early | 2.88972 | [2.25644, 3.54662] | better | — |
| LAB R20_f | ar1 | FD-FxNLMS | A_late | 4.20874 | [3.65524, 4.83749] | better | — |
| LAB R20_f | ar1 | FD-FxNLMS | T_r | -0.54400 | [-0.68000, -0.44800] | better | — |
| LAB R20_f | ar1 | MFBLMS | A_early | 2.22748 | [1.54782, 2.95401] | better | — |
| LAB R20_f | ar1 | MFBLMS | A_late | 9.38464 | [8.91698, 9.87897] | better | — |
| LAB R20_f | ar1 | MFBLMS | T_r | -2.16800 | [-2.28800, -2.01600] | better | — |
| LAB R20_f | ar1 | convex FD-FxNLMS | A_early | 2.09976 | [1.39920, 2.82500] | better | — |
| LAB R20_f | ar1 | convex FD-FxNLMS | A_late | 3.21350 | [2.64629, 3.81553] | better | — |
| LAB R20_f | ar1 | convex FD-FxNLMS | T_r | -0.40800 | [-0.51200, -0.30400] | better | — |
| LAB R20_f | ar1 | FDKF | A_early | 4.88228 | [4.15614, 5.56261] | better | — |
| LAB R20_f | ar1 | FDKF | A_late | 7.92663 | [7.07748, 8.72000] | better | — |
| LAB R20_f | ar1 | FDKF | T_r | -0.68800 | [-0.84800, -0.57600] | better | — |
| LAB R20_f | ar1 | D1 FD-FxNLMS + det | A_early | 3.45166 | [2.50444, 4.34320] | better | — |
| LAB R20_f | ar1 | D1 FD-FxNLMS + det | A_late | 4.56587 | [3.98936, 5.13330] | better | — |
| LAB R20_f | ar1 | D1 FD-FxNLMS + det | T_r | -0.55200 | [-0.66400, -0.44000] | better | — |
| LAB R20_f | ar1 | D2 switching FD-FxNLMS + det | A_early | 3.54493 | [2.73178, 4.60918] | better | — |
| LAB R20_f | ar1 | D2 switching FD-FxNLMS + det | A_late | 4.71354 | [3.86731, 5.89313] | better | — |
| LAB R20_f | ar1 | D2 switching FD-FxNLMS + det | T_r | -0.57600 | [-0.80400, -0.37600] | better | — |
| LAB R20_f | ar1 | D3 FDKF + det | A_early | 9.68674 | [8.71318, 10.49937] | better | — |
| LAB R20_f | ar1 | D3 FDKF + det | A_late | 11.10040 | [10.32493, 11.89692] | better | — |
| LAB R20_f | ar1 | D3 FDKF + det | T_r | -1.37200 | [-1.59200, -1.20000] | better | — |
| LAB R20_f | ar1 | RLS | A_early | 5.33241 | [4.34670, 6.39111] | better | 成立 |
| LAB R20_f | ar1 | RLS | A_late | -2.08584 | [-2.45780, -1.71086] | worse | 未成立 |
| LAB R20_f | ar1 | RLS | T_r | 0.04800 | [0.01600, 0.10400] | no decision | — |
| LAB R20_f | ar1 | VFF-RLS | A_early | 7.05309 | [5.90693, 8.32962] | better | 成立 |
| LAB R20_f | ar1 | VFF-RLS | A_late | -2.32245 | [-2.68802, -1.94055] | worse | 未成立 |
| LAB R20_f | ar1 | VFF-RLS | T_r | 0.04000 | [0.01600, 0.10400] | no decision | — |
| LAB R20_f | ar1 | RLS + CUSUM | A_early | 4.51148 | [3.74401, 5.43052] | better | 成立 |
| LAB R20_f | ar1 | RLS + CUSUM | A_late | -3.50689 | [-3.88174, -3.12754] | worse | 未成立 |
| LAB R20_f | ar1 | RLS + CUSUM | T_r | 0.07200 | [0.03200, 0.12010] | no decision | — |
| LAB R20_f | ar1 | RLS + det | A_early | 4.67324 | [3.85358, 5.59352] | — | 成立 |
| LAB R20_f | ar1 | RLS + det | A_late | -3.52484 | [-3.90000, -3.14266] | — | 未成立 |
| LAB R20_f | ar1 | RLS + det | T_r | 0.08000 | [0.04800, 0.13600] | — | — |
| LAB R20_f | ar1 | SFTF-H + det | A_early | 4.63552 | [3.83197, 5.56637] | — | 成立 |
| LAB R20_f | ar1 | SFTF-H + det | A_late | -3.48493 | [-3.86449, -3.10703] | — | 未成立 |
| LAB R20_f | ar1 | SFTF-H + det | T_r | 0.08000 | [0.04800, 0.13600] | — | — |
| LAB R20_t | ar1 | FD-FxNLMS | A_early | 2.94151 | [2.38526, 3.58389] | better | — |
| LAB R20_t | ar1 | FD-FxNLMS | A_late | 2.16308 | [1.93047, 2.43593] | better | — |
| LAB R20_t | ar1 | FD-FxNLMS | T_r | -0.32800 | [-0.44000, -0.23990] | better | — |
| LAB R20_t | ar1 | MFBLMS | A_early | 2.85195 | [2.34600, 3.26058] | better | — |
| LAB R20_t | ar1 | MFBLMS | A_late | 2.35643 | [2.23941, 2.46419] | better | — |
| LAB R20_t | ar1 | MFBLMS | T_r | -0.68800 | [-0.84800, -0.53600] | better | — |
| LAB R20_t | ar1 | convex FD-FxNLMS | A_early | 2.51276 | [1.95537, 3.17205] | better | — |
| LAB R20_t | ar1 | convex FD-FxNLMS | A_late | 2.16887 | [1.92157, 2.41291] | better | — |
| LAB R20_t | ar1 | convex FD-FxNLMS | T_r | -0.24800 | [-0.35200, -0.13990] | better | — |
| LAB R20_t | ar1 | FDKF | A_early | 3.59707 | [2.97042, 3.98775] | better | — |
| LAB R20_t | ar1 | FDKF | A_late | 3.13232 | [2.82528, 3.51103] | better | — |
| LAB R20_t | ar1 | FDKF | T_r | -0.53600 | [-0.76410, -0.38400] | better | — |
| LAB R20_t | ar1 | D1 FD-FxNLMS + det | A_early | 2.60091 | [1.96545, 3.33234] | better | — |
| LAB R20_t | ar1 | D1 FD-FxNLMS + det | A_late | 2.17697 | [1.91160, 2.41973] | better | — |
| LAB R20_t | ar1 | D1 FD-FxNLMS + det | T_r | -0.24800 | [-0.36800, -0.14400] | better | — |
| LAB R20_t | ar1 | D2 switching FD-FxNLMS + det | A_early | 2.66657 | [1.92670, 3.51235] | better | — |
| LAB R20_t | ar1 | D2 switching FD-FxNLMS + det | A_late | 2.06540 | [1.80607, 2.29919] | better | — |
| LAB R20_t | ar1 | D2 switching FD-FxNLMS + det | T_r | -0.24000 | [-0.34400, -0.08800] | better | — |
| LAB R20_t | ar1 | D3 FDKF + det | A_early | 4.92124 | [4.28438, 5.53060] | better | — |
| LAB R20_t | ar1 | D3 FDKF + det | A_late | 3.36241 | [2.98601, 3.71112] | better | — |
| LAB R20_t | ar1 | D3 FDKF + det | T_r | -0.65600 | [-0.84800, -0.51200] | better | — |
| LAB R20_t | ar1 | RLS | A_early | 1.25619 | [0.77388, 1.61880] | better | 成立 |
| LAB R20_t | ar1 | RLS | A_late | 2.23581 | [2.16488, 2.30890] | better | 成立 |
| LAB R20_t | ar1 | RLS | T_r | -0.06800 | [-0.11200, -0.02400] | no decision | — |
| LAB R20_t | ar1 | VFF-RLS | A_early | 1.45106 | [0.99481, 1.81496] | better | 成立 |
| LAB R20_t | ar1 | VFF-RLS | A_late | 2.14320 | [2.07226, 2.21316] | better | 成立 |
| LAB R20_t | ar1 | VFF-RLS | T_r | -0.07200 | [-0.12000, -0.03200] | no decision | — |
| LAB R20_t | ar1 | RLS + CUSUM | A_early | 1.09086 | [0.70577, 1.39460] | better | 成立 |
| LAB R20_t | ar1 | RLS + CUSUM | A_late | 2.05589 | [1.78090, 2.30883] | better | 成立 |
| LAB R20_t | ar1 | RLS + CUSUM | T_r | -0.04800 | [-0.07200, -0.02400] | no decision | — |
| LAB R20_t | ar1 | RLS + det | A_early | 0.90153 | [0.69370, 1.09968] | — | 成立 |
| LAB R20_t | ar1 | RLS + det | A_late | -0.09748 | [-0.13041, -0.06236] | — | 成立 |
| LAB R20_t | ar1 | RLS + det | T_r | -0.04800 | [-0.07200, -0.02400] | — | — |
| LAB R20_t | ar1 | SFTF-H + det | A_early | 0.87204 | [0.65763, 1.07453] | — | 成立 |
| LAB R20_t | ar1 | SFTF-H + det | A_late | -0.10536 | [-0.13463, -0.06927] | — | 成立 |
| LAB R20_t | ar1 | SFTF-H + det | T_r | -0.04800 | [-0.07200, -0.02400] | — | — |
| S8 stationary | ar1 | FD-FxNLMS | A_early | 1.15555 | [0.63482, 1.63584] | better | — |
| S8 stationary | ar1 | FD-FxNLMS | A_late | 3.21013 | [2.83509, 3.55627] | better | — |
| S8 stationary | ar1 | MFBLMS | A_early | 2.28735 | [1.95596, 2.68425] | better | — |
| S8 stationary | ar1 | MFBLMS | A_late | 2.27931 | [2.14367, 2.42165] | better | — |
| S8 stationary | ar1 | convex FD-FxNLMS | A_early | 1.70637 | [1.12454, 2.26990] | better | — |
| S8 stationary | ar1 | convex FD-FxNLMS | A_late | 3.22143 | [2.88130, 3.59746] | better | — |
| S8 stationary | ar1 | FDKF | A_early | 4.20154 | [3.68835, 4.75644] | better | — |
| S8 stationary | ar1 | FDKF | A_late | 5.48507 | [4.74990, 6.11356] | better | — |
| S8 stationary | ar1 | D1 FD-FxNLMS + det | A_early | 1.15555 | [0.63482, 1.63584] | better | — |
| S8 stationary | ar1 | D1 FD-FxNLMS + det | A_late | 3.21013 | [2.83509, 3.55627] | better | — |
| S8 stationary | ar1 | D2 switching FD-FxNLMS + det | A_early | 1.06237 | [0.58945, 1.54585] | better | — |
| S8 stationary | ar1 | D2 switching FD-FxNLMS + det | A_late | 3.32848 | [2.92931, 3.74440] | better | — |
| S8 stationary | ar1 | D3 FDKF + det | A_early | 4.20154 | [3.68835, 4.75644] | better | — |
| S8 stationary | ar1 | D3 FDKF + det | A_late | 5.48507 | [4.74990, 6.11356] | better | — |
| S8 stationary | ar1 | RLS | A_early | 1.45048 | [1.09883, 1.81279] | better | 成立 |
| S8 stationary | ar1 | RLS | A_late | 1.18229 | [1.01165, 1.35915] | better | 成立 |
| S8 stationary | ar1 | VFF-RLS | A_early | 3.63705 | [2.93811, 4.40761] | better | 成立 |
| S8 stationary | ar1 | VFF-RLS | A_late | 1.06281 | [0.90572, 1.23568] | better | 成立 |
| S8 stationary | ar1 | RLS + CUSUM | A_early | 1.32834 | [1.00104, 1.67948] | better | 成立 |
| S8 stationary | ar1 | RLS + CUSUM | A_late | -0.14084 | [-0.29317, 0.14687] | no decision | 成立 |
| S8 stationary | ar1 | RLS + det | A_early | 0.82959 | [0.59049, 1.06971] | — | 成立 |
| S8 stationary | ar1 | RLS + det | A_late | -0.68584 | [-0.76423, -0.60430] | — | 未成立 |
| S8 stationary | ar1 | SFTF-H + det | A_early | 0.80793 | [0.57245, 1.04211] | — | 成立 |
| S8 stationary | ar1 | SFTF-H + det | A_late | -0.68539 | [-0.76435, -0.60408] | — | 未成立 |
| LAB R02_f | harmonic | FD-FxNLMS | A_early | 3.91236 | [3.56382, 4.26343] | better | — |
| LAB R02_f | harmonic | FD-FxNLMS | A_late | 2.89781 | [2.75375, 3.03245] | better | — |
| LAB R02_f | harmonic | FD-FxNLMS | T_r | -1.06400 | [-1.29600, -0.85600] | better | — |
| LAB R02_f | harmonic | MFBLMS | A_early | 4.38009 | [4.18397, 4.68967] | better | — |
| LAB R02_f | harmonic | MFBLMS | A_late | 3.24390 | [3.08770, 3.57734] | better | — |
| LAB R02_f | harmonic | MFBLMS | T_r | -1.84800 | [-2.25600, -1.56000] | better | — |
| LAB R02_f | harmonic | convex FD-FxNLMS | A_early | 3.78574 | [3.38572, 4.19142] | better | — |
| LAB R02_f | harmonic | convex FD-FxNLMS | A_late | 2.96639 | [2.80787, 3.12386] | better | — |
| LAB R02_f | harmonic | convex FD-FxNLMS | T_r | -0.96000 | [-1.17600, -0.69600] | better | — |
| LAB R02_f | harmonic | FDKF | A_early | 5.24247 | [4.86798, 5.67202] | better | — |
| LAB R02_f | harmonic | FDKF | A_late | 4.11473 | [3.86305, 4.40616] | better | — |
| LAB R02_f | harmonic | FDKF | T_r | -2.20800 | [-2.59200, -1.76000] | better | — |
| LAB R02_f | harmonic | D1 FD-FxNLMS + det | A_early | 3.79351 | [3.41684, 4.15846] | better | — |
| LAB R02_f | harmonic | D1 FD-FxNLMS + det | A_late | 2.91463 | [2.76954, 3.05167] | better | — |
| LAB R02_f | harmonic | D1 FD-FxNLMS + det | T_r | -1.03200 | [-1.24000, -0.79200] | better | — |
| LAB R02_f | harmonic | D2 switching FD-FxNLMS + det | A_early | 3.72591 | [3.37504, 4.10101] | better | — |
| LAB R02_f | harmonic | D2 switching FD-FxNLMS + det | A_late | 2.57819 | [2.42304, 2.75740] | better | — |
| LAB R02_f | harmonic | D2 switching FD-FxNLMS + det | T_r | -0.70400 | [-0.93600, -0.49600] | better | — |
| LAB R02_f | harmonic | D3 FDKF + det | A_early | 11.18120 | [10.82274, 11.44623] | better | — |
| LAB R02_f | harmonic | D3 FDKF + det | A_late | 5.66482 | [5.34966, 5.98562] | better | — |
| LAB R02_f | harmonic | D3 FDKF + det | T_r | -2.81600 | [-3.13600, -2.57600] | better | — |
| LAB R02_f | harmonic | RLS | A_early | 0.32149 | [0.20078, 0.39719] | no decision | 成立 |
| LAB R02_f | harmonic | RLS | A_late | 0.28438 | [0.22872, 0.33497] | no decision | 成立 |
| LAB R02_f | harmonic | RLS | T_r | -0.00800 | [-0.02400, 0.00800] | no decision | — |
| LAB R02_f | harmonic | VFF-RLS | A_early | 0.48724 | [0.35891, 0.57378] | no decision | 成立 |
| LAB R02_f | harmonic | VFF-RLS | A_late | 0.17162 | [0.11307, 0.22174] | no decision | 成立 |
| LAB R02_f | harmonic | VFF-RLS | T_r | -0.01600 | [-0.03200, 0.00000] | no decision | — |
| LAB R02_f | harmonic | RLS + CUSUM | A_early | 0.38983 | [0.25496, 0.47429] | no decision | 成立 |
| LAB R02_f | harmonic | RLS + CUSUM | A_late | -0.63213 | [-0.68404, -0.58768] | worse | 未成立 |
| LAB R02_f | harmonic | RLS + CUSUM | T_r | -0.03200 | [-0.04800, -0.00800] | no decision | — |
| LAB R02_f | harmonic | RLS + det | A_early | 0.67277 | [0.55338, 0.82479] | — | 成立 |
| LAB R02_f | harmonic | RLS + det | A_late | -0.56398 | [-0.60048, -0.52163] | — | 未成立 |
| LAB R02_f | harmonic | RLS + det | T_r | -0.04800 | [-0.07200, -0.03200] | — | — |
| LAB R02_f | harmonic | SFTF-H + det | A_early | 0.69965 | [0.57792, 0.85377] | — | 成立 |
| LAB R02_f | harmonic | SFTF-H + det | A_late | -0.40272 | [-0.45361, -0.36694] | — | 成立 |
| LAB R02_f | harmonic | SFTF-H + det | T_r | -0.04800 | [-0.07200, -0.03200] | — | — |
| LAB R05_f | harmonic | FD-FxNLMS | A_early | 6.36257 | [6.07997, 6.65301] | better | — |
| LAB R05_f | harmonic | FD-FxNLMS | A_late | 3.40812 | [3.23469, 3.56826] | better | — |
| LAB R05_f | harmonic | FD-FxNLMS | T_r | -0.79600 | [-0.96000, -0.54400] | better | — |
| LAB R05_f | harmonic | MFBLMS | A_early | 7.93380 | [7.69411, 8.27124] | better | — |
| LAB R05_f | harmonic | MFBLMS | A_late | 4.81358 | [4.67438, 5.45621] | better | — |
| LAB R05_f | harmonic | MFBLMS | T_r | -1.87200 | [-2.17600, -1.64400] | better | — |
| LAB R05_f | harmonic | convex FD-FxNLMS | A_early | 5.18826 | [4.86325, 5.67735] | better | — |
| LAB R05_f | harmonic | convex FD-FxNLMS | A_late | 3.40219 | [3.22453, 3.56070] | better | — |
| LAB R05_f | harmonic | convex FD-FxNLMS | T_r | -0.64800 | [-0.86400, -0.50400] | better | — |
| LAB R05_f | harmonic | FDKF | A_early | 7.06485 | [6.73446, 7.57847] | better | — |
| LAB R05_f | harmonic | FDKF | A_late | 4.87417 | [4.47315, 5.67482] | better | — |
| LAB R05_f | harmonic | FDKF | T_r | -1.65200 | [-2.32810, -1.26800] | better | — |
| LAB R05_f | harmonic | D1 FD-FxNLMS + det | A_early | 5.14166 | [4.84392, 5.42681] | better | — |
| LAB R05_f | harmonic | D1 FD-FxNLMS + det | A_late | 3.41569 | [3.25508, 3.59718] | better | — |
| LAB R05_f | harmonic | D1 FD-FxNLMS + det | T_r | -0.82400 | [-1.00000, -0.64000] | better | — |
| LAB R05_f | harmonic | D2 switching FD-FxNLMS + det | A_early | 4.76201 | [4.51439, 5.12355] | better | — |
| LAB R05_f | harmonic | D2 switching FD-FxNLMS + det | A_late | 2.95065 | [2.73067, 3.15075] | better | — |
| LAB R05_f | harmonic | D2 switching FD-FxNLMS + det | T_r | -0.59600 | [-0.85200, -0.36000] | better | — |
| LAB R05_f | harmonic | D3 FDKF + det | A_early | 11.50526 | [11.24458, 11.83118] | better | — |
| LAB R05_f | harmonic | D3 FDKF + det | A_late | 7.11046 | [6.77322, 7.68954] | better | — |
| LAB R05_f | harmonic | D3 FDKF + det | T_r | -2.66400 | [-2.87200, -2.22400] | better | — |
| LAB R05_f | harmonic | RLS | A_early | 5.73583 | [5.58880, 5.91992] | better | 成立 |
| LAB R05_f | harmonic | RLS | A_late | 0.14271 | [0.08624, 0.19594] | no decision | 成立 |
| LAB R05_f | harmonic | RLS | T_r | -0.25600 | [-0.27200, -0.24000] | better | — |
| LAB R05_f | harmonic | VFF-RLS | A_early | 6.06602 | [5.91272, 6.25502] | better | 成立 |
| LAB R05_f | harmonic | VFF-RLS | A_late | 0.04807 | [-0.00448, 0.10037] | no decision | 成立 |
| LAB R05_f | harmonic | VFF-RLS | T_r | -0.28000 | [-0.29600, -0.26400] | better | — |
| LAB R05_f | harmonic | RLS + CUSUM | A_early | 2.80076 | [2.64929, 2.96640] | better | 成立 |
| LAB R05_f | harmonic | RLS + CUSUM | A_late | -0.64961 | [-0.69890, -0.60916] | worse | 未成立 |
| LAB R05_f | harmonic | RLS + CUSUM | T_r | -0.02400 | [-0.03200, -0.01600] | no decision | — |
| LAB R05_f | harmonic | RLS + det | A_early | 1.22398 | [1.10501, 1.38952] | — | 成立 |
| LAB R05_f | harmonic | RLS + det | A_late | -0.53788 | [-0.57946, -0.49953] | — | 未成立 |
| LAB R05_f | harmonic | RLS + det | T_r | -0.02000 | [-0.03200, -0.01600] | — | — |
| LAB R05_f | harmonic | SFTF-H + det | A_early | 1.23612 | [1.11485, 1.40068] | — | 成立 |
| LAB R05_f | harmonic | SFTF-H + det | A_late | -0.38517 | [-0.43339, -0.34613] | — | 成立 |
| LAB R05_f | harmonic | SFTF-H + det | T_r | -0.02000 | [-0.03200, -0.01600] | — | — |
| LAB R10_f | harmonic | FD-FxNLMS | A_early | 8.47123 | [8.13085, 8.81477] | better | — |
| LAB R10_f | harmonic | FD-FxNLMS | A_late | 2.99781 | [2.78828, 3.22582] | better | — |
| LAB R10_f | harmonic | FD-FxNLMS | T_r | -0.67600 | [-0.83200, -0.57600] | better | — |
| LAB R10_f | harmonic | MFBLMS | A_early | 11.24555 | [10.93809, 11.54307] | better | — |
| LAB R10_f | harmonic | MFBLMS | A_late | 6.52347 | [6.35401, 7.20900] | better | — |
| LAB R10_f | harmonic | MFBLMS | T_r | -2.20800 | [-2.48000, -1.93190] | better | — |
| LAB R10_f | harmonic | convex FD-FxNLMS | A_early | 6.71823 | [6.29716, 7.15186] | better | — |
| LAB R10_f | harmonic | convex FD-FxNLMS | A_late | 2.91196 | [2.77867, 3.04060] | better | — |
| LAB R10_f | harmonic | convex FD-FxNLMS | T_r | -0.54400 | [-0.67200, -0.44000] | better | — |
| LAB R10_f | harmonic | FDKF | A_early | 10.54874 | [10.20047, 10.87765] | better | — |
| LAB R10_f | harmonic | FDKF | A_late | 5.43818 | [4.96920, 6.45189] | better | — |
| LAB R10_f | harmonic | FDKF | T_r | -1.67200 | [-2.25600, -1.37200] | better | — |
| LAB R10_f | harmonic | D1 FD-FxNLMS + det | A_early | 6.48083 | [6.07436, 6.89177] | better | — |
| LAB R10_f | harmonic | D1 FD-FxNLMS + det | A_late | 3.04293 | [2.88175, 3.22979] | better | — |
| LAB R10_f | harmonic | D1 FD-FxNLMS + det | T_r | -0.68800 | [-0.81600, -0.58400] | better | — |
| LAB R10_f | harmonic | D2 switching FD-FxNLMS + det | A_early | 6.35836 | [5.95510, 6.87363] | better | — |
| LAB R10_f | harmonic | D2 switching FD-FxNLMS + det | A_late | 2.80683 | [2.58713, 3.01202] | better | — |
| LAB R10_f | harmonic | D2 switching FD-FxNLMS + det | T_r | -0.60000 | [-0.76000, -0.45600] | better | — |
| LAB R10_f | harmonic | D3 FDKF + det | A_early | 12.34943 | [12.04813, 12.61481] | better | — |
| LAB R10_f | harmonic | D3 FDKF + det | A_late | 8.67140 | [8.15399, 9.58123] | better | — |
| LAB R10_f | harmonic | D3 FDKF + det | T_r | -2.55600 | [-2.80000, -2.13600] | better | — |
| LAB R10_f | harmonic | RLS | A_early | 8.68151 | [8.48435, 8.98031] | better | 成立 |
| LAB R10_f | harmonic | RLS | A_late | 0.41525 | [0.35927, 0.46316] | no decision | 成立 |
| LAB R10_f | harmonic | RLS | T_r | -0.27200 | [-0.28000, -0.25600] | better | — |
| LAB R10_f | harmonic | VFF-RLS | A_early | 9.37559 | [9.11455, 9.62344] | better | 成立 |
| LAB R10_f | harmonic | VFF-RLS | A_late | 0.33022 | [0.27703, 0.37686] | no decision | 成立 |
| LAB R10_f | harmonic | VFF-RLS | T_r | -0.29600 | [-0.31200, -0.28800] | better | — |
| LAB R10_f | harmonic | RLS + CUSUM | A_early | 5.00099 | [4.76191, 5.22139] | better | 成立 |
| LAB R10_f | harmonic | RLS + CUSUM | A_late | -0.52682 | [-0.58180, -0.48599] | worse | 未成立 |
| LAB R10_f | harmonic | RLS + CUSUM | T_r | 0.00800 | [0.00000, 0.02400] | no decision | — |
| LAB R10_f | harmonic | RLS + det | A_early | 4.10640 | [3.83702, 4.36803] | — | 成立 |
| LAB R10_f | harmonic | RLS + det | A_late | -0.49503 | [-0.55168, -0.45797] | — | 未成立 |
| LAB R10_f | harmonic | RLS + det | T_r | 0.00000 | [-0.00800, 0.00800] | — | — |
| LAB R10_f | harmonic | SFTF-H + det | A_early | 4.10718 | [3.83686, 4.36730] | — | 成立 |
| LAB R10_f | harmonic | SFTF-H + det | A_late | -0.45189 | [-0.50186, -0.41392] | — | 未成立 |
| LAB R10_f | harmonic | SFTF-H + det | T_r | 0.00000 | [-0.00800, 0.00800] | — | — |
| LAB R10_t | harmonic | FD-FxNLMS | A_early | 7.10959 | [6.74511, 7.48511] | better | — |
| LAB R10_t | harmonic | FD-FxNLMS | A_late | 2.25782 | [2.10198, 2.47365] | better | — |
| LAB R10_t | harmonic | FD-FxNLMS | T_r | -0.71200 | [-0.81600, -0.60800] | better | — |
| LAB R10_t | harmonic | MFBLMS | A_early | 5.26144 | [5.06024, 5.51285] | better | — |
| LAB R10_t | harmonic | MFBLMS | A_late | 3.23087 | [3.01581, 3.59360] | better | — |
| LAB R10_t | harmonic | MFBLMS | T_r | -0.97200 | [-1.15600, -0.82400] | better | — |
| LAB R10_t | harmonic | convex FD-FxNLMS | A_early | 4.84953 | [4.12956, 5.55598] | better | — |
| LAB R10_t | harmonic | convex FD-FxNLMS | A_late | 2.01330 | [1.88005, 2.19008] | better | — |
| LAB R10_t | harmonic | convex FD-FxNLMS | T_r | -0.30400 | [-0.47200, -0.21600] | better | — |
| LAB R10_t | harmonic | FDKF | A_early | 5.36470 | [4.96170, 5.78691] | better | — |
| LAB R10_t | harmonic | FDKF | A_late | 3.33191 | [3.11253, 3.60171] | better | — |
| LAB R10_t | harmonic | FDKF | T_r | -0.75200 | [-0.97600, -0.59200] | better | — |
| LAB R10_t | harmonic | D1 FD-FxNLMS + det | A_early | 5.73788 | [5.32101, 6.36885] | better | — |
| LAB R10_t | harmonic | D1 FD-FxNLMS + det | A_late | 2.13112 | [1.92078, 2.39818] | better | — |
| LAB R10_t | harmonic | D1 FD-FxNLMS + det | T_r | -0.49600 | [-0.66400, -0.36800] | better | — |
| LAB R10_t | harmonic | D2 switching FD-FxNLMS + det | A_early | 5.94641 | [5.08547, 6.97242] | better | — |
| LAB R10_t | harmonic | D2 switching FD-FxNLMS + det | A_late | 2.63193 | [2.30845, 3.02614] | better | — |
| LAB R10_t | harmonic | D2 switching FD-FxNLMS + det | T_r | -0.76800 | [-0.92800, -0.61600] | better | — |
| LAB R10_t | harmonic | D3 FDKF + det | A_early | 10.85122 | [10.61254, 11.08128] | better | — |
| LAB R10_t | harmonic | D3 FDKF + det | A_late | 5.58531 | [5.38421, 5.82947] | better | — |
| LAB R10_t | harmonic | D3 FDKF + det | T_r | -1.66400 | [-1.85600, -1.52800] | better | — |
| LAB R10_t | harmonic | RLS | A_early | 3.89738 | [3.75878, 4.04123] | better | 成立 |
| LAB R10_t | harmonic | RLS | A_late | 1.08026 | [1.02833, 1.14415] | better | 成立 |
| LAB R10_t | harmonic | RLS | T_r | -0.19200 | [-0.20800, -0.17600] | better | — |
| LAB R10_t | harmonic | VFF-RLS | A_early | 4.11476 | [3.99130, 4.26554] | better | 成立 |
| LAB R10_t | harmonic | VFF-RLS | A_late | 0.93597 | [0.88535, 0.99959] | better | 成立 |
| LAB R10_t | harmonic | VFF-RLS | T_r | -0.20800 | [-0.22400, -0.19200] | better | — |
| LAB R10_t | harmonic | RLS + CUSUM | A_early | 1.86042 | [1.70220, 2.03100] | better | 成立 |
| LAB R10_t | harmonic | RLS + CUSUM | A_late | -0.15055 | [-0.18033, -0.10514] | no decision | 成立 |
| LAB R10_t | harmonic | RLS + CUSUM | T_r | -0.04000 | [-0.04800, -0.02400] | no decision | — |
| LAB R10_t | harmonic | RLS + det | A_early | 0.38775 | [0.22031, 0.54140] | — | 成立 |
| LAB R10_t | harmonic | RLS + det | A_late | -0.19336 | [-0.20726, -0.18051] | — | 成立 |
| LAB R10_t | harmonic | RLS + det | T_r | -0.01600 | [-0.03200, -0.00800] | — | — |
| LAB R10_t | harmonic | SFTF-H + det | A_early | 0.39409 | [0.22151, 0.54271] | — | 成立 |
| LAB R10_t | harmonic | SFTF-H + det | A_late | -0.17955 | [-0.19114, -0.16926] | — | 成立 |
| LAB R10_t | harmonic | SFTF-H + det | T_r | -0.01600 | [-0.03200, -0.00800] | — | — |
| LAB R20_f | harmonic | FD-FxNLMS | A_early | 5.22895 | [4.59353, 5.85518] | better | — |
| LAB R20_f | harmonic | FD-FxNLMS | A_late | 12.28817 | [11.66316, 13.07217] | better | — |
| LAB R20_f | harmonic | FD-FxNLMS | T_r | -2.70400 | [-2.91200, -2.51200] | better | — |
| LAB R20_f | harmonic | MFBLMS | A_early | 6.46328 | [5.87932, 7.03390] | better | — |
| LAB R20_f | harmonic | MFBLMS | A_late | 11.12362 | [10.86564, 11.95430] | better | — |
| LAB R20_f | harmonic | MFBLMS | T_r | -3.71200 | [-3.76800, -3.43200] | better | — |
| LAB R20_f | harmonic | convex FD-FxNLMS | A_early | 4.85769 | [4.25012, 5.47047] | better | — |
| LAB R20_f | harmonic | convex FD-FxNLMS | A_late | 9.86259 | [9.30510, 10.48812] | better | — |
| LAB R20_f | harmonic | convex FD-FxNLMS | T_r | -1.86800 | [-2.01600, -1.71200] | better | — |
| LAB R20_f | harmonic | FDKF | A_early | 7.43674 | [6.17485, 8.24981] | better | — |
| LAB R20_f | harmonic | FDKF | A_late | 13.82832 | [12.83408, 14.66399] | better | — |
| LAB R20_f | harmonic | FDKF | T_r | -3.66400 | [-3.76800, -3.30400] | better | — |
| LAB R20_f | harmonic | D1 FD-FxNLMS + det | A_early | 9.94674 | [8.30111, 11.40975] | better | — |
| LAB R20_f | harmonic | D1 FD-FxNLMS + det | A_late | 16.12467 | [14.70399, 17.57365] | better | — |
| LAB R20_f | harmonic | D1 FD-FxNLMS + det | T_r | -3.49600 | [-3.67200, -3.28800] | better | — |
| LAB R20_f | harmonic | D2 switching FD-FxNLMS + det | A_early | 6.40620 | [5.50843, 7.25477] | better | — |
| LAB R20_f | harmonic | D2 switching FD-FxNLMS + det | A_late | 11.70622 | [10.81081, 12.70147] | better | — |
| LAB R20_f | harmonic | D2 switching FD-FxNLMS + det | T_r | -2.81600 | [-3.03200, -2.60000] | better | — |
| LAB R20_f | harmonic | D3 FDKF + det | A_early | 10.29194 | [8.17464, 11.11551] | better | — |
| LAB R20_f | harmonic | D3 FDKF + det | A_late | 17.48219 | [16.95308, 18.00450] | better | — |
| LAB R20_f | harmonic | D3 FDKF + det | T_r | -3.76000 | [-3.77600, -3.72000] | better | — |
| LAB R20_f | harmonic | RLS | A_early | 7.57553 | [6.71433, 8.22694] | better | 成立 |
| LAB R20_f | harmonic | RLS | A_late | -0.32021 | [-0.42254, -0.25584] | no decision | 成立 |
| LAB R20_f | harmonic | RLS | T_r | -0.11200 | [-0.12800, -0.09600] | better | — |
| LAB R20_f | harmonic | VFF-RLS | A_early | 9.57451 | [8.70091, 10.33851] | better | 成立 |
| LAB R20_f | harmonic | VFF-RLS | A_late | -0.43407 | [-0.53660, -0.36719] | no decision | 未成立 |
| LAB R20_f | harmonic | VFF-RLS | T_r | -0.12800 | [-0.14400, -0.11200] | better | — |
| LAB R20_f | harmonic | RLS + CUSUM | A_early | 4.90278 | [4.22859, 5.48586] | better | 成立 |
| LAB R20_f | harmonic | RLS + CUSUM | A_late | -0.95157 | [-1.04662, -0.89502] | worse | 未成立 |
| LAB R20_f | harmonic | RLS + CUSUM | T_r | 0.01600 | [0.00000, 0.02400] | no decision | — |
| LAB R20_f | harmonic | RLS + det | A_early | 3.67766 | [3.12754, 4.23633] | — | 成立 |
| LAB R20_f | harmonic | RLS + det | A_late | -0.91380 | [-1.00465, -0.85466] | — | 未成立 |
| LAB R20_f | harmonic | RLS + det | T_r | 0.02400 | [0.01600, 0.03200] | — | — |
| LAB R20_f | harmonic | SFTF-H + det | A_early | 3.66239 | [3.11094, 4.21441] | — | 成立 |
| LAB R20_f | harmonic | SFTF-H + det | A_late | -0.88844 | [-0.96507, -0.81644] | — | 未成立 |
| LAB R20_f | harmonic | SFTF-H + det | T_r | 0.02400 | [0.01600, 0.04000] | — | — |
| LAB R20_t | harmonic | FD-FxNLMS | A_early | 9.53895 | [9.22318, 9.88701] | better | — |
| LAB R20_t | harmonic | FD-FxNLMS | A_late | 3.13979 | [2.80312, 3.45478] | better | — |
| LAB R20_t | harmonic | FD-FxNLMS | T_r | -1.04000 | [-1.17600, -0.88000] | better | — |
| LAB R20_t | harmonic | MFBLMS | A_early | 10.31715 | [10.03225, 10.67261] | better | — |
| LAB R20_t | harmonic | MFBLMS | A_late | 4.27430 | [4.11888, 4.50075] | better | — |
| LAB R20_t | harmonic | MFBLMS | T_r | -1.46400 | [-1.61600, -1.36800] | better | — |
| LAB R20_t | harmonic | convex FD-FxNLMS | A_early | 7.54755 | [7.00052, 8.12980] | better | — |
| LAB R20_t | harmonic | convex FD-FxNLMS | A_late | 2.72162 | [2.55532, 2.89837] | better | — |
| LAB R20_t | harmonic | convex FD-FxNLMS | T_r | -0.61600 | [-0.77600, -0.51200] | better | — |
| LAB R20_t | harmonic | FDKF | A_early | 9.42938 | [9.12036, 9.72602] | better | — |
| LAB R20_t | harmonic | FDKF | A_late | 3.19227 | [3.00644, 3.51977] | better | — |
| LAB R20_t | harmonic | FDKF | T_r | -0.84800 | [-1.04800, -0.74400] | better | — |
| LAB R20_t | harmonic | D1 FD-FxNLMS + det | A_early | 8.00443 | [7.55033, 8.44210] | better | — |
| LAB R20_t | harmonic | D1 FD-FxNLMS + det | A_late | 2.90139 | [2.59877, 3.29152] | better | — |
| LAB R20_t | harmonic | D1 FD-FxNLMS + det | T_r | -0.94400 | [-1.12000, -0.75600] | better | — |
| LAB R20_t | harmonic | D2 switching FD-FxNLMS + det | A_early | 7.46579 | [6.92492, 8.10067] | better | — |
| LAB R20_t | harmonic | D2 switching FD-FxNLMS + det | A_late | 3.51416 | [3.08242, 3.98287] | better | — |
| LAB R20_t | harmonic | D2 switching FD-FxNLMS + det | T_r | -1.12000 | [-1.27600, -0.95200] | better | — |
| LAB R20_t | harmonic | D3 FDKF + det | A_early | 10.01665 | [9.66784, 10.29667] | better | — |
| LAB R20_t | harmonic | D3 FDKF + det | A_late | 4.57879 | [4.40512, 4.81546] | better | — |
| LAB R20_t | harmonic | D3 FDKF + det | T_r | -1.47200 | [-1.61600, -1.36000] | better | — |
| LAB R20_t | harmonic | RLS | A_early | 8.16249 | [7.91010, 8.39240] | better | 成立 |
| LAB R20_t | harmonic | RLS | A_late | 1.32258 | [1.27008, 1.38714] | better | 成立 |
| LAB R20_t | harmonic | RLS | T_r | -0.36000 | [-0.37600, -0.34400] | better | — |
| LAB R20_t | harmonic | VFF-RLS | A_early | 8.40274 | [8.15053, 8.62438] | better | 成立 |
| LAB R20_t | harmonic | VFF-RLS | A_late | 1.21433 | [1.17075, 1.27532] | better | 成立 |
| LAB R20_t | harmonic | VFF-RLS | T_r | -0.38400 | [-0.40000, -0.36800] | better | — |
| LAB R20_t | harmonic | RLS + CUSUM | A_early | 4.22489 | [4.01159, 4.42509] | better | 成立 |
| LAB R20_t | harmonic | RLS + CUSUM | A_late | -0.01397 | [-0.07295, 0.06108] | no decision | 成立 |
| LAB R20_t | harmonic | RLS + CUSUM | T_r | -0.04000 | [-0.05600, -0.03200] | no decision | — |
| LAB R20_t | harmonic | RLS + det | A_early | 3.37274 | [3.16617, 3.55517] | — | 成立 |
| LAB R20_t | harmonic | RLS + det | A_late | -0.16089 | [-0.17566, -0.14891] | — | 成立 |
| LAB R20_t | harmonic | RLS + det | T_r | -0.04800 | [-0.06400, -0.04000] | — | — |
| LAB R20_t | harmonic | SFTF-H + det | A_early | 3.37199 | [3.16756, 3.55383] | — | 成立 |
| LAB R20_t | harmonic | SFTF-H + det | A_late | -0.14719 | [-0.15851, -0.13512] | — | 成立 |
| LAB R20_t | harmonic | SFTF-H + det | T_r | -0.04800 | [-0.05600, -0.03200] | — | — |
| S8 stationary | harmonic | FD-FxNLMS | A_early | 1.20898 | [0.77111, 1.60007] | better | — |
| S8 stationary | harmonic | FD-FxNLMS | A_late | 2.32157 | [2.17136, 2.52308] | better | — |
| S8 stationary | harmonic | MFBLMS | A_early | 5.21757 | [4.74792, 5.70171] | better | — |
| S8 stationary | harmonic | MFBLMS | A_late | 2.68195 | [2.50557, 2.95216] | better | — |
| S8 stationary | harmonic | convex FD-FxNLMS | A_early | 2.01350 | [1.52379, 2.45580] | better | — |
| S8 stationary | harmonic | convex FD-FxNLMS | A_late | 2.37631 | [2.21205, 2.57667] | better | — |
| S8 stationary | harmonic | FDKF | A_early | 6.37326 | [5.93178, 6.73343] | better | — |
| S8 stationary | harmonic | FDKF | A_late | 3.77224 | [3.45856, 4.10489] | better | — |
| S8 stationary | harmonic | D1 FD-FxNLMS + det | A_early | 1.20898 | [0.77111, 1.60007] | better | — |
| S8 stationary | harmonic | D1 FD-FxNLMS + det | A_late | 2.32157 | [2.17136, 2.52308] | better | — |
| S8 stationary | harmonic | D2 switching FD-FxNLMS + det | A_early | 1.11725 | [0.68105, 1.46770] | better | — |
| S8 stationary | harmonic | D2 switching FD-FxNLMS + det | A_late | 2.26483 | [2.11928, 2.44957] | better | — |
| S8 stationary | harmonic | D3 FDKF + det | A_early | 6.37326 | [5.93178, 6.73343] | better | — |
| S8 stationary | harmonic | D3 FDKF + det | A_late | 3.77224 | [3.45856, 4.10489] | better | — |
| S8 stationary | harmonic | RLS | A_early | 1.59434 | [1.21834, 2.01251] | better | 成立 |
| S8 stationary | harmonic | RLS | A_late | 0.68651 | [0.60500, 0.76873] | better | 成立 |
| S8 stationary | harmonic | VFF-RLS | A_early | 4.75657 | [4.30349, 5.13663] | better | 成立 |
| S8 stationary | harmonic | VFF-RLS | A_late | 0.48770 | [0.41469, 0.56383] | no decision | 成立 |
| S8 stationary | harmonic | RLS + CUSUM | A_early | 1.52034 | [1.14071, 1.91248] | better | 成立 |
| S8 stationary | harmonic | RLS + CUSUM | A_late | -0.59047 | [-0.64169, -0.53918] | worse | 未成立 |
| S8 stationary | harmonic | RLS + det | A_early | 0.62481 | [0.26339, 0.92228] | — | 成立 |
| S8 stationary | harmonic | RLS + det | A_late | -0.69384 | [-0.74159, -0.64720] | — | 未成立 |
| S8 stationary | harmonic | SFTF-H + det | A_early | 0.59844 | [0.23782, 0.89352] | — | 成立 |
| S8 stationary | harmonic | SFTF-H + det | A_late | -0.69300 | [-0.74102, -0.64697] | — | 未成立 |

## 補足条件

| 条件 | 雑音 | 手法 | A_early [dB] | A_late [dB] | T_r [s] | 未再収束 |
|---|---|---|---:|---:|---:|---:|
| LAB R02_t | ar1 | proposed | 6.74517 | 7.30780 | 0.00000 | 0/40 |
| LAB R02_t | ar1 | FD-FxNLMS | 3.84432 | 4.35549 | 0.20800 | 0/40 |
| LAB R02_t | ar1 | MFBLMS | 3.74288 | 5.20397 | 0.44800 | 0/40 |
| LAB R02_t | ar1 | convex FD-FxNLMS | 4.24022 | 4.45178 | 0.16800 | 0/40 |
| LAB R02_t | ar1 | FDKF | 3.12463 | 3.66738 | 0.25600 | 3/40 |
| LAB R02_t | ar1 | D1 FD-FxNLMS + det | 3.84432 | 4.35549 | 0.20800 | 0/40 |
| LAB R02_t | ar1 | D2 switching FD-FxNLMS + det | 3.96356 | 4.29980 | 0.23200 | 0/40 |
| LAB R02_t | ar1 | D3 FDKF + det | 3.12463 | 3.66738 | 0.25600 | 3/40 |
| LAB R02_t | ar1 | RLS | 5.90036 | 5.32139 | 0.06400 | 0/40 |
| LAB R02_t | ar1 | VFF-RLS | 5.73781 | 5.40852 | 0.06400 | 0/40 |
| LAB R02_t | ar1 | RLS + CUSUM | 6.65375 | 5.39859 | 0.00000 | 0/40 |
| LAB R02_t | ar1 | RLS + det | 6.84365 | 7.57325 | 0.00000 | 0/40 |
| LAB R02_t | ar1 | SFTF-H + det | 6.84283 | 7.57345 | 0.00000 | 0/40 |
| LAB R05_t | ar1 | proposed | 5.21875 | 6.15927 | 0.06400 | 0/40 |
| LAB R05_t | ar1 | FD-FxNLMS | 3.34464 | 4.22837 | 0.50400 | 0/40 |
| LAB R05_t | ar1 | MFBLMS | 3.46845 | 4.66788 | 0.56000 | 1/40 |
| LAB R05_t | ar1 | convex FD-FxNLMS | 3.62240 | 4.33231 | 0.33600 | 0/40 |
| LAB R05_t | ar1 | FDKF | 2.63540 | 3.51467 | 0.56800 | 4/40 |
| LAB R05_t | ar1 | D1 FD-FxNLMS + det | 3.16958 | 4.25106 | 0.53600 | 0/40 |
| LAB R05_t | ar1 | D2 switching FD-FxNLMS + det | 3.03786 | 4.35667 | 0.53600 | 0/40 |
| LAB R05_t | ar1 | D3 FDKF + det | 2.39217 | 3.36270 | 0.60800 | 5/40 |
| LAB R05_t | ar1 | RLS | 4.43836 | 4.22875 | 0.14400 | 0/40 |
| LAB R05_t | ar1 | VFF-RLS | 4.19102 | 4.30341 | 0.17600 | 0/40 |
| LAB R05_t | ar1 | RLS + CUSUM | 4.67032 | 4.07815 | 0.06400 | 0/40 |
| LAB R05_t | ar1 | RLS + det | 5.15487 | 6.37441 | 0.06400 | 0/40 |
| LAB R05_t | ar1 | SFTF-H + det | 5.15495 | 6.37497 | 0.06400 | 0/40 |
| LAB R02_t | harmonic | proposed | 14.61709 | 15.82145 | 0.00000 | 0/40 |
| LAB R02_t | harmonic | FD-FxNLMS | 8.78642 | 13.57754 | 0.78400 | 0/40 |
| LAB R02_t | harmonic | MFBLMS | 10.44998 | 13.05134 | 1.12000 | 3/40 |
| LAB R02_t | harmonic | convex FD-FxNLMS | 11.26351 | 13.57074 | 0.31200 | 0/40 |
| LAB R02_t | harmonic | FDKF | 9.63336 | 12.82920 | 1.08800 | 2/40 |
| LAB R02_t | harmonic | D1 FD-FxNLMS + det | 8.78642 | 13.57754 | 0.78400 | 0/40 |
| LAB R02_t | harmonic | D2 switching FD-FxNLMS + det | 8.51813 | 13.54955 | 0.88800 | 0/40 |
| LAB R02_t | harmonic | D3 FDKF + det | 9.63336 | 12.82920 | 1.08800 | 2/40 |
| LAB R02_t | harmonic | RLS | 14.38065 | 14.55677 | 0.00000 | 0/40 |
| LAB R02_t | harmonic | VFF-RLS | 14.31707 | 14.70833 | 0.00000 | 0/40 |
| LAB R02_t | harmonic | RLS + CUSUM | 14.70974 | 15.91338 | 0.00000 | 0/40 |
| LAB R02_t | harmonic | RLS + det | 14.66271 | 16.06362 | 0.00000 | 0/40 |
| LAB R02_t | harmonic | SFTF-H + det | 14.66202 | 16.06212 | 0.00000 | 0/40 |
| LAB R05_t | harmonic | proposed | 12.32476 | 15.16215 | 0.16000 | 0/40 |
| LAB R05_t | harmonic | FD-FxNLMS | 6.55163 | 12.93833 | 1.12800 | 0/40 |
| LAB R05_t | harmonic | MFBLMS | 10.04361 | 13.07534 | 0.92000 | 3/40 |
| LAB R05_t | harmonic | convex FD-FxNLMS | 9.42710 | 13.22392 | 0.49600 | 0/40 |
| LAB R05_t | harmonic | FDKF | 8.63728 | 12.51840 | 1.04800 | 1/40 |
| LAB R05_t | harmonic | D1 FD-FxNLMS + det | 7.71961 | 13.21519 | 1.03200 | 0/40 |
| LAB R05_t | harmonic | D2 switching FD-FxNLMS + det | 7.21938 | 12.80990 | 1.12000 | 0/40 |
| LAB R05_t | harmonic | D3 FDKF + det | 2.65489 | 10.23464 | 2.04800 | 5/40 |
| LAB R05_t | harmonic | RLS | 11.20474 | 13.84476 | 0.28800 | 0/40 |
| LAB R05_t | harmonic | VFF-RLS | 10.97748 | 13.99713 | 0.30400 | 0/40 |
| LAB R05_t | harmonic | RLS + CUSUM | 11.94136 | 15.15056 | 0.20800 | 0/40 |
| LAB R05_t | harmonic | RLS + det | 12.22228 | 15.42798 | 0.20800 | 0/40 |
| LAB R05_t | harmonic | SFTF-H + det | 12.22912 | 15.42668 | 0.20800 | 0/40 |

| 条件 | 雑音 | 比較法 | 指標 | HL | 95% CI | 判定 | 非劣性 |
|---|---|---|---|---:|---|---|---|
| LAB R02_t | ar1 | FD-FxNLMS | A_early | 3.06453 | [2.51605, 3.78787] | better | — |
| LAB R02_t | ar1 | FD-FxNLMS | A_late | 2.88718 | [2.65416, 3.14176] | better | — |
| LAB R02_t | ar1 | FD-FxNLMS | T_r | -0.39200 | [-0.54800, -0.17600] | better | — |
| LAB R02_t | ar1 | MFBLMS | A_early | 3.05755 | [2.79667, 3.36150] | better | — |
| LAB R02_t | ar1 | MFBLMS | A_late | 2.01581 | [1.91213, 2.13475] | better | — |
| LAB R02_t | ar1 | MFBLMS | T_r | -0.45600 | [-0.58400, -0.33600] | better | — |
| LAB R02_t | ar1 | convex FD-FxNLMS | A_early | 2.74066 | [2.21225, 3.26570] | better | — |
| LAB R02_t | ar1 | convex FD-FxNLMS | A_late | 2.90078 | [2.63963, 3.14095] | better | — |
| LAB R02_t | ar1 | convex FD-FxNLMS | T_r | -0.24800 | [-0.48000, -0.08800] | no decision | — |
| LAB R02_t | ar1 | FDKF | A_early | 3.22919 | [2.75117, 3.78444] | better | — |
| LAB R02_t | ar1 | FDKF | A_late | 3.91427 | [3.52351, 4.28960] | better | — |
| LAB R02_t | ar1 | FDKF | T_r | -0.49200 | [-1.04800, -0.21600] | better | — |
| LAB R02_t | ar1 | D1 FD-FxNLMS + det | A_early | 3.06453 | [2.51605, 3.78787] | better | — |
| LAB R02_t | ar1 | D1 FD-FxNLMS + det | A_late | 2.88718 | [2.65416, 3.14176] | better | — |
| LAB R02_t | ar1 | D1 FD-FxNLMS + det | T_r | -0.39200 | [-0.54800, -0.17600] | better | — |
| LAB R02_t | ar1 | D2 switching FD-FxNLMS + det | A_early | 3.04049 | [2.50084, 3.76884] | better | — |
| LAB R02_t | ar1 | D2 switching FD-FxNLMS + det | A_late | 2.96493 | [2.72472, 3.22241] | better | — |
| LAB R02_t | ar1 | D2 switching FD-FxNLMS + det | T_r | -0.42000 | [-0.62400, -0.20800] | better | — |
| LAB R02_t | ar1 | D3 FDKF + det | A_early | 3.22919 | [2.75117, 3.78444] | better | — |
| LAB R02_t | ar1 | D3 FDKF + det | A_late | 3.91427 | [3.52351, 4.28960] | better | — |
| LAB R02_t | ar1 | D3 FDKF + det | T_r | -0.49200 | [-1.04800, -0.21600] | better | — |
| LAB R02_t | ar1 | RLS | A_early | 0.90807 | [0.78240, 1.06721] | no decision | 成立 |
| LAB R02_t | ar1 | RLS | A_late | 1.97995 | [1.91462, 2.05530] | better | 成立 |
| LAB R02_t | ar1 | RLS | T_r | -0.03200 | [-0.08800, -0.00800] | no decision | — |
| LAB R02_t | ar1 | VFF-RLS | A_early | 1.12589 | [0.96162, 1.34156] | better | 成立 |
| LAB R02_t | ar1 | VFF-RLS | A_late | 1.88973 | [1.82399, 1.96005] | better | 成立 |
| LAB R02_t | ar1 | VFF-RLS | T_r | -0.04000 | [-0.09600, -0.00800] | no decision | — |
| LAB R02_t | ar1 | RLS + CUSUM | A_early | 0.02381 | [-0.15075, 0.34119] | no decision | 成立 |
| LAB R02_t | ar1 | RLS + CUSUM | A_late | 1.72115 | [1.48370, 1.95518] | better | 成立 |
| LAB R02_t | ar1 | RLS + CUSUM | T_r | 0.00000 | [0.00000, 0.00000] | no decision | — |
| LAB R02_t | ar1 | RLS + det | A_early | -0.13829 | [-0.19995, -0.08135] | — | 成立 |
| LAB R02_t | ar1 | RLS + det | A_late | -0.26421 | [-0.28647, -0.24225] | — | 成立 |
| LAB R02_t | ar1 | RLS + det | T_r | 0.00000 | [0.00000, 0.00000] | — | — |
| LAB R02_t | ar1 | SFTF-H + det | A_early | -0.13750 | [-0.19863, -0.08030] | — | 成立 |
| LAB R02_t | ar1 | SFTF-H + det | A_late | -0.26418 | [-0.28684, -0.24262] | — | 成立 |
| LAB R02_t | ar1 | SFTF-H + det | T_r | 0.00000 | [0.00000, 0.00000] | — | — |
| LAB R05_t | ar1 | FD-FxNLMS | A_early | 2.09624 | [1.48721, 2.72626] | better | — |
| LAB R05_t | ar1 | FD-FxNLMS | A_late | 1.89195 | [1.70696, 2.08680] | better | — |
| LAB R05_t | ar1 | FD-FxNLMS | T_r | -0.38000 | [-0.58400, -0.25600] | better | — |
| LAB R05_t | ar1 | MFBLMS | A_early | 1.79914 | [1.43458, 2.10344] | better | — |
| LAB R05_t | ar1 | MFBLMS | A_late | 1.45662 | [1.35913, 1.53321] | better | — |
| LAB R05_t | ar1 | MFBLMS | T_r | -0.49600 | [-0.72000, -0.29600] | better | — |
| LAB R05_t | ar1 | convex FD-FxNLMS | A_early | 1.65652 | [1.14323, 2.20498] | better | — |
| LAB R05_t | ar1 | convex FD-FxNLMS | A_late | 1.83144 | [1.64317, 2.04180] | better | — |
| LAB R05_t | ar1 | convex FD-FxNLMS | T_r | -0.27200 | [-0.42410, -0.14400] | better | — |
| LAB R05_t | ar1 | FDKF | A_early | 2.07357 | [1.49687, 2.57032] | better | — |
| LAB R05_t | ar1 | FDKF | A_late | 2.82040 | [2.45336, 3.21224] | better | — |
| LAB R05_t | ar1 | FDKF | T_r | -0.56000 | [-1.25600, -0.27600] | better | — |
| LAB R05_t | ar1 | D1 FD-FxNLMS + det | A_early | 2.11851 | [1.51055, 2.77414] | better | — |
| LAB R05_t | ar1 | D1 FD-FxNLMS + det | A_late | 1.87193 | [1.69484, 2.06479] | better | — |
| LAB R05_t | ar1 | D1 FD-FxNLMS + det | T_r | -0.40800 | [-0.60010, -0.27600] | better | — |
| LAB R05_t | ar1 | D2 switching FD-FxNLMS + det | A_early | 2.11996 | [1.49615, 2.78546] | better | — |
| LAB R05_t | ar1 | D2 switching FD-FxNLMS + det | A_late | 1.85224 | [1.61507, 2.09479] | better | — |
| LAB R05_t | ar1 | D2 switching FD-FxNLMS + det | T_r | -0.47200 | [-0.68800, -0.29200] | better | — |
| LAB R05_t | ar1 | D3 FDKF + det | A_early | 2.62520 | [2.10248, 3.22181] | better | — |
| LAB R05_t | ar1 | D3 FDKF + det | A_late | 2.94889 | [2.54416, 3.32398] | better | — |
| LAB R05_t | ar1 | D3 FDKF + det | T_r | -0.71200 | [-1.42400, -0.36000] | better | — |
| LAB R05_t | ar1 | RLS | A_early | 0.74053 | [0.51699, 0.96508] | no decision | 成立 |
| LAB R05_t | ar1 | RLS | A_late | 2.02827 | [1.95119, 2.10362] | better | 成立 |
| LAB R05_t | ar1 | RLS | T_r | -0.04800 | [-0.20800, -0.00800] | no decision | — |
| LAB R05_t | ar1 | VFF-RLS | A_early | 0.97046 | [0.71105, 1.23393] | no decision | 成立 |
| LAB R05_t | ar1 | VFF-RLS | A_late | 1.94624 | [1.87120, 2.02297] | better | 成立 |
| LAB R05_t | ar1 | VFF-RLS | T_r | -0.12000 | [-0.24800, -0.02800] | no decision | — |
| LAB R05_t | ar1 | RLS + CUSUM | A_early | 0.59297 | [0.15571, 1.05908] | no decision | 成立 |
| LAB R05_t | ar1 | RLS + CUSUM | A_late | 2.07145 | [1.78475, 2.35858] | better | 成立 |
| LAB R05_t | ar1 | RLS + CUSUM | T_r | 0.00000 | [-0.13600, 0.00000] | no decision | — |
| LAB R05_t | ar1 | RLS + det | A_early | -0.03096 | [-0.12591, 0.08292] | — | 成立 |
| LAB R05_t | ar1 | RLS + det | A_late | -0.16343 | [-0.18435, -0.14425] | — | 成立 |
| LAB R05_t | ar1 | RLS + det | T_r | 0.00000 | [0.00000, 0.00000] | — | — |
| LAB R05_t | ar1 | SFTF-H + det | A_early | -0.03036 | [-0.12577, 0.08294] | — | 成立 |
| LAB R05_t | ar1 | SFTF-H + det | A_late | -0.16616 | [-0.18571, -0.14726] | — | 成立 |
| LAB R05_t | ar1 | SFTF-H + det | T_r | 0.00000 | [0.00000, 0.00000] | — | — |
| LAB R02_t | harmonic | FD-FxNLMS | A_early | 5.69858 | [5.15863, 6.25138] | better | — |
| LAB R02_t | harmonic | FD-FxNLMS | A_late | 2.25390 | [2.06051, 2.47237] | better | — |
| LAB R02_t | harmonic | FD-FxNLMS | T_r | -0.77600 | [-0.89600, -0.65600] | better | — |
| LAB R02_t | harmonic | MFBLMS | A_early | 4.21748 | [3.95314, 4.52235] | better | — |
| LAB R02_t | harmonic | MFBLMS | A_late | 2.77218 | [2.61689, 3.04424] | better | — |
| LAB R02_t | harmonic | MFBLMS | T_r | -1.11200 | [-1.37600, -0.88000] | better | — |
| LAB R02_t | harmonic | convex FD-FxNLMS | A_early | 3.72330 | [3.07620, 4.43010] | better | — |
| LAB R02_t | harmonic | convex FD-FxNLMS | A_late | 2.20082 | [2.00295, 2.43857] | better | — |
| LAB R02_t | harmonic | convex FD-FxNLMS | T_r | -0.37600 | [-0.58400, -0.24800] | better | — |
| LAB R02_t | harmonic | FDKF | A_early | 5.09316 | [4.70827, 5.47992] | better | — |
| LAB R02_t | harmonic | FDKF | A_late | 3.19380 | [2.96383, 3.69842] | better | — |
| LAB R02_t | harmonic | FDKF | T_r | -1.04400 | [-1.35610, -0.88800] | better | — |
| LAB R02_t | harmonic | D1 FD-FxNLMS + det | A_early | 5.69858 | [5.15863, 6.25138] | better | — |
| LAB R02_t | harmonic | D1 FD-FxNLMS + det | A_late | 2.25390 | [2.06051, 2.47237] | better | — |
| LAB R02_t | harmonic | D1 FD-FxNLMS + det | T_r | -0.77600 | [-0.89600, -0.65600] | better | — |
| LAB R02_t | harmonic | D2 switching FD-FxNLMS + det | A_early | 5.97416 | [5.43757, 6.57888] | better | — |
| LAB R02_t | harmonic | D2 switching FD-FxNLMS + det | A_late | 2.22520 | [2.06186, 2.45543] | better | — |
| LAB R02_t | harmonic | D2 switching FD-FxNLMS + det | T_r | -0.80000 | [-0.93200, -0.69600] | better | — |
| LAB R02_t | harmonic | D3 FDKF + det | A_early | 5.09316 | [4.70827, 5.47992] | better | — |
| LAB R02_t | harmonic | D3 FDKF + det | A_late | 3.19380 | [2.96383, 3.69842] | better | — |
| LAB R02_t | harmonic | D3 FDKF + det | T_r | -1.04400 | [-1.35610, -0.88800] | better | — |
| LAB R02_t | harmonic | RLS | A_early | 0.15762 | [0.04181, 0.26351] | no decision | 成立 |
| LAB R02_t | harmonic | RLS | A_late | 1.26620 | [1.20018, 1.33819] | better | 成立 |
| LAB R02_t | harmonic | RLS | T_r | 0.00000 | [-0.01600, 0.00000] | no decision | — |
| LAB R02_t | harmonic | VFF-RLS | A_early | 0.23145 | [0.10343, 0.34490] | no decision | 成立 |
| LAB R02_t | harmonic | VFF-RLS | A_late | 1.10618 | [1.03911, 1.16753] | better | 成立 |
| LAB R02_t | harmonic | VFF-RLS | T_r | 0.00000 | [-0.01600, 0.00000] | no decision | — |
| LAB R02_t | harmonic | RLS + CUSUM | A_early | -0.12105 | [-0.16888, -0.07540] | no decision | 成立 |
| LAB R02_t | harmonic | RLS + CUSUM | A_late | -0.09243 | [-0.16423, 0.02866] | no decision | 成立 |
| LAB R02_t | harmonic | RLS + CUSUM | T_r | 0.00000 | [0.00000, 0.00000] | no decision | — |
| LAB R02_t | harmonic | RLS + det | A_early | -0.08650 | [-0.13726, -0.04300] | — | 成立 |
| LAB R02_t | harmonic | RLS + det | A_late | -0.24108 | [-0.25524, -0.22458] | — | 成立 |
| LAB R02_t | harmonic | RLS + det | T_r | 0.00000 | [0.00000, 0.00000] | — | — |
| LAB R02_t | harmonic | SFTF-H + det | A_early | -0.08616 | [-0.13726, -0.04250] | — | 成立 |
| LAB R02_t | harmonic | SFTF-H + det | A_late | -0.23972 | [-0.25396, -0.22334] | — | 成立 |
| LAB R02_t | harmonic | SFTF-H + det | T_r | 0.00000 | [0.00000, 0.00000] | — | — |
| LAB R05_t | harmonic | FD-FxNLMS | A_early | 5.46815 | [5.03041, 6.04901] | better | — |
| LAB R05_t | harmonic | FD-FxNLMS | A_late | 2.24262 | [2.01914, 2.58633] | better | — |
| LAB R05_t | harmonic | FD-FxNLMS | T_r | -0.92800 | [-1.08800, -0.76800] | better | — |
| LAB R05_t | harmonic | MFBLMS | A_early | 2.37581 | [2.00179, 2.77533] | better | — |
| LAB R05_t | harmonic | MFBLMS | A_late | 2.05590 | [1.88749, 2.33750] | better | — |
| LAB R05_t | harmonic | MFBLMS | T_r | -0.81600 | [-1.07200, -0.62400] | better | — |
| LAB R05_t | harmonic | convex FD-FxNLMS | A_early | 3.33878 | [2.52130, 4.06496] | better | — |
| LAB R05_t | harmonic | convex FD-FxNLMS | A_late | 1.90304 | [1.73889, 2.08284] | better | — |
| LAB R05_t | harmonic | convex FD-FxNLMS | T_r | -0.45200 | [-0.57600, -0.32000] | better | — |
| LAB R05_t | harmonic | FDKF | A_early | 3.62907 | [3.14420, 4.15205] | better | — |
| LAB R05_t | harmonic | FDKF | A_late | 2.69301 | [2.47215, 3.05983] | better | — |
| LAB R05_t | harmonic | FDKF | T_r | -0.96800 | [-1.16800, -0.78800] | better | — |
| LAB R05_t | harmonic | D1 FD-FxNLMS + det | A_early | 4.42466 | [3.95829, 5.08489] | better | — |
| LAB R05_t | harmonic | D1 FD-FxNLMS + det | A_late | 1.92111 | [1.70607, 2.15550] | better | — |
| LAB R05_t | harmonic | D1 FD-FxNLMS + det | T_r | -0.76800 | [-0.96000, -0.60800] | better | — |
| LAB R05_t | harmonic | D2 switching FD-FxNLMS + det | A_early | 5.39732 | [4.44356, 6.40025] | better | — |
| LAB R05_t | harmonic | D2 switching FD-FxNLMS + det | A_late | 2.57172 | [2.19865, 3.05130] | better | — |
| LAB R05_t | harmonic | D2 switching FD-FxNLMS + det | T_r | -1.00800 | [-1.15200, -0.83200] | better | — |
| LAB R05_t | harmonic | D3 FDKF + det | A_early | 9.62895 | [9.31121, 9.95706] | better | — |
| LAB R05_t | harmonic | D3 FDKF + det | A_late | 4.92092 | [4.70003, 5.26874] | better | — |
| LAB R05_t | harmonic | D3 FDKF + det | T_r | -1.95200 | [-2.37200, -1.77600] | better | — |
| LAB R05_t | harmonic | RLS | A_early | 1.12235 | [0.92961, 1.26096] | better | 成立 |
| LAB R05_t | harmonic | RLS | A_late | 1.38807 | [1.31675, 1.45690] | better | 成立 |
| LAB R05_t | harmonic | RLS | T_r | -0.12800 | [-0.17600, -0.08800] | better | — |
| LAB R05_t | harmonic | VFF-RLS | A_early | 1.36081 | [1.13879, 1.49085] | better | 成立 |
| LAB R05_t | harmonic | VFF-RLS | A_late | 1.23596 | [1.17354, 1.30783] | better | 成立 |
| LAB R05_t | harmonic | VFF-RLS | T_r | -0.15200 | [-0.19200, -0.11200] | better | — |
| LAB R05_t | harmonic | RLS + CUSUM | A_early | 0.44095 | [0.28351, 0.58247] | no decision | 成立 |
| LAB R05_t | harmonic | RLS + CUSUM | A_late | 0.09575 | [0.00311, 0.24357] | no decision | 成立 |
| LAB R05_t | harmonic | RLS + CUSUM | T_r | -0.04000 | [-0.06400, -0.02400] | no decision | — |
| LAB R05_t | harmonic | RLS + det | A_early | 0.03328 | [-0.15768, 0.15833] | — | 成立 |
| LAB R05_t | harmonic | RLS + det | A_late | -0.21463 | [-0.23226, -0.19617] | — | 成立 |
| LAB R05_t | harmonic | RLS + det | T_r | -0.04000 | [-0.06400, -0.02400] | — | — |
| LAB R05_t | harmonic | SFTF-H + det | A_early | 0.04212 | [-0.14433, 0.17108] | — | 成立 |
| LAB R05_t | harmonic | SFTF-H + det | A_late | -0.20705 | [-0.22376, -0.19102] | — | 成立 |
| LAB R05_t | harmonic | SFTF-H + det | T_r | -0.04000 | [-0.06400, -0.02400] | — | — |
