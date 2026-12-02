# Rule 17e アンカーの比較

減衰量の対差は提案法 − 変種。NR の符号を反転。CI は対応差の bootstrap 10,000回、seed 0。

| 指標 | 条件別 HL の中央値 [dB] | CI が0より上 | CI が0より下 |
|---|---:|---:|---:|
| A_early | -0.00812 | 0/23 | 11/23 |
| A_late | -0.00043 | 1/23 | 9/23 |

| 指標 | 中央値 [dB] | 5%点 [dB] | 95%点 [dB] | > +1 dB | < −0.5 dB |
|---|---:|---:|---:|---:|---:|
| A_early | -0.00643 | -0.33139 | 0.03098 | 0.00% | 1.79% |
| A_late | -0.00033 | -0.11338 | 0.00364 | 0.00% | 0.00% |

分布は変化あり840試行。演算量は適応と共通の合計で、平均は全記録ホップで集計。

| 手法 | 共通目標 T_r [s] | 未再収束 | 平均 FLOP | 最大 FLOP | 平均比 | 最大比 | 失敗 |
|---|---:|---:|---:|---:|---:|---:|---:|
| proposed | 0.080 | 6/680 | 2329305.41 | 25428301 | 1.000000 | 1.000000 | 0 |
| abl_anchor_prev | 0.080 | 6/680 | 2314292.37 | 25428301 | 0.993555 | 1.000000 | 0 |

共通目標の Rule 17d 入力コミット `0dd76deb5b2d2362f232c16ebc97ec3e8ac67f3f`。

| セット | 条件 | 指標 | HL [dB] | 95% CI [dB] |
|---|---|---|---:|---:|
| E-A | A / ar1 / R1 rig 10cm | A_early | -0.00838 | [-0.01882, 0.00000] |
| E-A | A / ar1 / R1 rig 10cm | A_late | -0.00003 | [-0.00035, 0.00013] |
| E-A | A / ar1 / R2 rig 30cm | A_early | -0.00993 | [-0.03354, 0.00236] |
| E-A | A / ar1 / R2 rig 30cm | A_late | -0.00054 | [-0.00179, 0.00024] |
| E-A | A / ar1 / R3 rig 30cm cont | A_early | -0.14947 | [-0.19429, -0.07908] |
| E-A | A / ar1 / R3 rig 30cm cont | A_late | -0.03660 | [-0.05261, -0.02312] |
| E-A | A / ar1 / S1 src 10cm | A_early | -0.00370 | [-0.01202, 0.00215] |
| E-A | A / ar1 / S1 src 10cm | A_late | -0.00043 | [-0.00124, 0.00000] |
| E-A | A / ar1 / S2 src 30cm | A_early | -0.00595 | [-0.01622, 0.00516] |
| E-A | A / ar1 / S2 src 30cm | A_late | 0.00000 | [-0.00050, 0.00045] |
| E-A | A / ar1 / S5 src 30cm cont | A_early | -0.11592 | [-0.17936, -0.07237] |
| E-A | A / ar1 / S5 src 30cm cont | A_late | -0.03863 | [-0.05472, -0.02330] |
| E-A | A / ar1 / S7 rd abrupt | A_early | -0.00488 | [-0.00897, -0.00063] |
| E-A | A / ar1 / S7 rd abrupt | A_late | -0.00010 | [-0.00067, 0.00042] |
| E-A | A / ar1 / S8 stationary | A_early | 0.00000 | [0.00000, 0.00000] |
| E-A | A / ar1 / S8 stationary | A_late | 0.00000 | [0.00000, 0.00000] |
| E-A | A / harmonic / R1 rig 10cm | A_early | -0.00812 | [-0.01262, -0.00411] |
| E-A | A / harmonic / R1 rig 10cm | A_late | -0.00141 | [-0.00253, -0.00036] |
| E-A | A / harmonic / R2 rig 30cm | A_early | -0.01214 | [-0.01711, -0.00816] |
| E-A | A / harmonic / R2 rig 30cm | A_late | -0.00127 | [-0.00209, -0.00017] |
| E-A | A / harmonic / R3 rig 30cm cont | A_early | -0.24880 | [-0.32749, -0.18236] |
| E-A | A / harmonic / R3 rig 30cm cont | A_late | -0.10668 | [-0.13300, -0.07996] |
| E-A | A / harmonic / S1 src 10cm | A_early | -0.00652 | [-0.01041, -0.00161] |
| E-A | A / harmonic / S1 src 10cm | A_late | -0.00106 | [-0.00181, -0.00039] |
| E-A | A / harmonic / S2 src 30cm | A_early | -0.00952 | [-0.01453, -0.00554] |
| E-A | A / harmonic / S2 src 30cm | A_late | -0.00093 | [-0.00221, -0.00006] |
| E-A | A / harmonic / S5 src 30cm cont | A_early | -0.22285 | [-0.26929, -0.16668] |
| E-A | A / harmonic / S5 src 30cm cont | A_late | -0.10016 | [-0.12249, -0.07347] |
| E-A | A / harmonic / S8 stationary | A_early | 0.00000 | [0.00000, 0.00000] |
| E-A | A / harmonic / S8 stationary | A_late | 0.00000 | [0.00000, 0.00000] |
| E-SW | A / ar1 / E-SW 02cm | A_early | 0.00000 | [0.00000, 0.00000] |
| E-SW | A / ar1 / E-SW 02cm | A_late | 0.00000 | [0.00000, 0.00000] |
| E-SW | A / ar1 / E-SW 05cm | A_early | 0.00000 | [-0.00647, 0.00000] |
| E-SW | A / ar1 / E-SW 05cm | A_late | 0.00000 | [-0.00020, 0.00019] |
| E-SW | A / ar1 / E-SW 20cm | A_early | -0.00822 | [-0.02237, 0.00223] |
| E-SW | A / ar1 / E-SW 20cm | A_late | -0.00032 | [-0.00136, 0.00015] |
| E-SW | A / ar1 / E-SW 60cm | A_early | -0.00015 | [-0.01168, 0.01130] |
| E-SW | A / ar1 / E-SW 60cm | A_late | 0.00047 | [0.00010, 0.00104] |
| E-SW | A / harmonic / E-SW 02cm | A_early | 0.00000 | [0.00000, 0.00000] |
| E-SW | A / harmonic / E-SW 02cm | A_late | 0.00000 | [0.00000, 0.00000] |
| E-SW | A / harmonic / E-SW 05cm | A_early | -0.00105 | [-0.00391, 0.00231] |
| E-SW | A / harmonic / E-SW 05cm | A_late | 0.00018 | [-0.00045, 0.00083] |
| E-SW | A / harmonic / E-SW 20cm | A_early | -0.00908 | [-0.01427, -0.00480] |
| E-SW | A / harmonic / E-SW 20cm | A_late | -0.00087 | [-0.00192, 0.00019] |
| E-SW | A / harmonic / E-SW 60cm | A_early | -0.01163 | [-0.01766, -0.00544] |
| E-SW | A / harmonic / E-SW 60cm | A_late | -0.00099 | [-0.00195, -0.00008] |
