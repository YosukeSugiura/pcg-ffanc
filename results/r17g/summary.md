# Rule 17g 事後の診断

減衰量の対差は変種 − 比較相手。CI は対応差の bootstrap 10,000 回、seed 0。V6 の比較相手と共通目標は x = n。演算量比の分母は Rule 17f の提案法。
V2 の停止許容は回復時の全次数問題にも作用し、V3・V4 は回復フェーズの長さも変える。

| 条件 | 雑音 | 変種 | 手法 | A_early [dB] | A_late [dB] | T_r [s] | T_r 対象 | 未再収束 | 適応演算 平均比 | 最大比 |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| S8 stationary | ar1 | V1 | proposed | 3.6725 | 8.3712 | — | 0 | 0 | 0.9988 | 0.9783 |
| S8 stationary | ar1 | V2 | proposed | 3.8057 | 8.4734 | — | 0 | 0 | 1.5628 | 1.0223 |
| S8 stationary | ar1 | V3 | proposed | 3.6725 | 8.5589 | — | 0 | 0 | 0.8713 | 1.1457 |
| S8 stationary | ar1 | V4 | proposed | 3.6725 | 8.6183 | — | 0 | 0 | 0.7648 | 1.4560 |
| S8 stationary | ar1 | V5 | proposed | 3.7946 | 8.5076 | — | 0 | 0 | 1.0114 | 0.9783 |
| S8 stationary | ar1 | V6 | proposed | 10.7808 | 18.4573 | — | 0 | 0 | 0.8906 | 0.9122 |
| S8 stationary | ar1 | V6 | RLS + det | 12.0455 | 18.6271 | — | 0 | 0 | — | — |
| S8 stationary | ar1 | V6 | SFTF-H + det | 12.0615 | 18.6271 | — | 0 | 0 | — | — |
| S8 stationary | harmonic | V1 | proposed | 9.1277 | 15.8941 | — | 0 | 0 | 1.0006 | 1.0000 |
| S8 stationary | harmonic | V2 | proposed | 9.1239 | 15.9298 | — | 0 | 0 | 1.5754 | 1.0236 |
| S8 stationary | harmonic | V3 | proposed | 9.1277 | 16.1395 | — | 0 | 0 | 0.8568 | 1.2264 |
| S8 stationary | harmonic | V4 | proposed | 9.1277 | 16.2234 | — | 0 | 0 | 0.7106 | 1.5586 |
| S8 stationary | harmonic | V5 | proposed | 9.0821 | 16.0937 | — | 0 | 0 | 1.0036 | 1.0000 |
| S8 stationary | harmonic | V6 | proposed | 12.0858 | 19.5978 | — | 0 | 0 | 0.8439 | 0.9764 |
| S8 stationary | harmonic | V6 | RLS + det | 13.0632 | 19.8019 | — | 0 | 0 | — | — |
| S8 stationary | harmonic | V6 | SFTF-H + det | 13.0714 | 19.8020 | — | 0 | 0 | — | — |
| LAB R20_f | ar1 | V1 | proposed | -0.4841 | 14.3129 | 0.2320 | 40 | 0 | 1.2548 | 1.0000 |
| LAB R20_f | ar1 | V2 | proposed | -0.5052 | 15.9216 | 0.2080 | 40 | 0 | 2.6345 | 2.1994 |
| LAB R20_f | ar1 | V3 | proposed | -0.4356 | 12.6760 | 0.2400 | 40 | 0 | 1.2856 | 1.0000 |
| LAB R20_f | ar1 | V4 | proposed | -0.4356 | 12.1332 | 0.2400 | 40 | 0 | 1.9207 | 1.0000 |
| LAB R20_f | ar1 | V5 | proposed | -1.1203 | 11.0384 | 0.3520 | 40 | 0 | 0.9885 | 1.0000 |
| LAB R20_f | ar1 | V6 | proposed | 17.9220 | 18.4658 | 0.0000 | 40 | 0 | 0.4272 | 0.3933 |
| LAB R20_f | ar1 | V6 | RLS + det | 17.8215 | 18.5738 | 0.0000 | 40 | 0 | — | — |
| LAB R20_f | ar1 | V6 | SFTF-H + det | 17.8223 | 18.5739 | 0.0000 | 40 | 0 | — | — |
| LAB R20_f | harmonic | V1 | proposed | 1.5092 | 18.3833 | 0.1920 | 40 | 0 | 1.2703 | 1.0000 |
| LAB R20_f | harmonic | V2 | proposed | 1.6926 | 18.5558 | 0.1920 | 40 | 0 | 2.6974 | 2.1612 |
| LAB R20_f | harmonic | V3 | proposed | 1.3568 | 18.3368 | 0.1920 | 40 | 0 | 1.2563 | 1.0000 |
| LAB R20_f | harmonic | V4 | proposed | 1.3568 | 18.3041 | 0.1920 | 40 | 0 | 1.8612 | 1.0000 |
| LAB R20_f | harmonic | V5 | proposed | 0.9655 | 17.8398 | 0.2000 | 40 | 0 | 0.9940 | 1.0000 |
| LAB R20_f | harmonic | V6 | proposed | 18.4101 | 19.3610 | 0.0000 | 40 | 0 | 0.4954 | 0.3933 |
| LAB R20_f | harmonic | V6 | RLS + det | 18.3714 | 19.4779 | 0.0000 | 40 | 0 | — | — |
| LAB R20_f | harmonic | V6 | SFTF-H + det | 18.3721 | 19.4781 | 0.0000 | 40 | 0 | — | — |

| 条件 | 雑音 | 変種 | 相手 | 指標 | HL [dB] | 95% CI [dB] |
|---|---|---|---|---|---:|---:|
| S8 stationary | ar1 | V1 | RLS + det | A_early | 0.8308 | [0.5905, 1.0575] |
| S8 stationary | ar1 | V1 | RLS + det | A_late | -0.6765 | [-0.7591, -0.6009] |
| S8 stationary | ar1 | V1 | SFTF-H + det | A_early | 0.8099 | [0.5735, 1.0366] |
| S8 stationary | ar1 | V1 | SFTF-H + det | A_late | -0.6764 | [-0.7591, -0.6006] |
| S8 stationary | ar1 | V1 | proposed | A_early | 0.0000 | [-0.0000, 0.0000] |
| S8 stationary | ar1 | V1 | proposed | A_late | 0.0008 | [-0.0018, 0.0062] |
| S8 stationary | ar1 | V2 | RLS + det | A_early | 0.8747 | [0.6382, 1.1017] |
| S8 stationary | ar1 | V2 | RLS + det | A_late | -0.5126 | [-0.5678, -0.4558] |
| S8 stationary | ar1 | V2 | SFTF-H + det | A_early | 0.8521 | [0.6127, 1.0778] |
| S8 stationary | ar1 | V2 | SFTF-H + det | A_late | -0.5129 | [-0.5678, -0.4555] |
| S8 stationary | ar1 | V2 | proposed | A_early | 0.0379 | [-0.0105, 0.0857] |
| S8 stationary | ar1 | V2 | proposed | A_late | 0.1733 | [0.1251, 0.2254] |
| S8 stationary | ar1 | V3 | RLS + det | A_early | 0.8308 | [0.5905, 1.0644] |
| S8 stationary | ar1 | V3 | RLS + det | A_late | -0.4829 | [-0.5622, -0.3973] |
| S8 stationary | ar1 | V3 | SFTF-H + det | A_early | 0.8099 | [0.5729, 1.0410] |
| S8 stationary | ar1 | V3 | SFTF-H + det | A_late | -0.4828 | [-0.5623, -0.3975] |
| S8 stationary | ar1 | V3 | proposed | A_early | 0.0000 | [-0.0000, 0.0000] |
| S8 stationary | ar1 | V3 | proposed | A_late | 0.2065 | [0.1533, 0.2656] |
| S8 stationary | ar1 | V4 | RLS + det | A_early | 0.8308 | [0.5905, 1.0644] |
| S8 stationary | ar1 | V4 | RLS + det | A_late | -0.3854 | [-0.4567, -0.3021] |
| S8 stationary | ar1 | V4 | SFTF-H + det | A_early | 0.8099 | [0.5729, 1.0410] |
| S8 stationary | ar1 | V4 | SFTF-H + det | A_late | -0.3855 | [-0.4567, -0.3018] |
| S8 stationary | ar1 | V4 | proposed | A_early | 0.0000 | [-0.0000, 0.0000] |
| S8 stationary | ar1 | V4 | proposed | A_late | 0.3137 | [0.2446, 0.3782] |
| S8 stationary | ar1 | V5 | RLS + det | A_early | 0.8579 | [0.6002, 1.1136] |
| S8 stationary | ar1 | V5 | RLS + det | A_late | -0.5131 | [-0.5581, -0.4294] |
| S8 stationary | ar1 | V5 | SFTF-H + det | A_early | 0.8337 | [0.5852, 1.0810] |
| S8 stationary | ar1 | V5 | SFTF-H + det | A_late | -0.5131 | [-0.5580, -0.4294] |
| S8 stationary | ar1 | V5 | proposed | A_early | 0.0464 | [0.0063, 0.0814] |
| S8 stationary | ar1 | V5 | proposed | A_late | 0.1827 | [0.1601, 0.2050] |
| S8 stationary | ar1 | V6 | RLS + det | A_early | -1.3036 | [-1.6928, -0.9414] |
| S8 stationary | ar1 | V6 | RLS + det | A_late | -0.1690 | [-0.1946, -0.1404] |
| S8 stationary | ar1 | V6 | SFTF-H + det | A_early | -1.3169 | [-1.7091, -0.9526] |
| S8 stationary | ar1 | V6 | SFTF-H + det | A_late | -0.1690 | [-0.1946, -0.1404] |
| S8 stationary | harmonic | V1 | RLS + det | A_early | 0.6248 | [0.2634, 0.9223] |
| S8 stationary | harmonic | V1 | RLS + det | A_late | -0.6927 | [-0.7396, -0.6460] |
| S8 stationary | harmonic | V1 | SFTF-H + det | A_early | 0.5984 | [0.2377, 0.8935] |
| S8 stationary | harmonic | V1 | SFTF-H + det | A_late | -0.6921 | [-0.7389, -0.6457] |
| S8 stationary | harmonic | V1 | proposed | A_early | 0.0000 | [0.0000, 0.0000] |
| S8 stationary | harmonic | V1 | proposed | A_late | 0.0001 | [-0.0000, 0.0005] |
| S8 stationary | harmonic | V2 | RLS + det | A_early | 0.6041 | [0.2245, 0.9051] |
| S8 stationary | harmonic | V2 | RLS + det | A_late | -0.6969 | [-0.7465, -0.6540] |
| S8 stationary | harmonic | V2 | SFTF-H + det | A_early | 0.5781 | [0.2014, 0.8786] |
| S8 stationary | harmonic | V2 | SFTF-H + det | A_late | -0.6964 | [-0.7460, -0.6532] |
| S8 stationary | harmonic | V2 | proposed | A_early | -0.0189 | [-0.0362, -0.0010] |
| S8 stationary | harmonic | V2 | proposed | A_late | -0.0038 | [-0.0263, 0.0169] |
| S8 stationary | harmonic | V3 | RLS + det | A_early | 0.6248 | [0.2634, 0.9223] |
| S8 stationary | harmonic | V3 | RLS + det | A_late | -0.5138 | [-0.5503, -0.4651] |
| S8 stationary | harmonic | V3 | SFTF-H + det | A_early | 0.5984 | [0.2377, 0.8935] |
| S8 stationary | harmonic | V3 | SFTF-H + det | A_late | -0.5129 | [-0.5498, -0.4644] |
| S8 stationary | harmonic | V3 | proposed | A_early | 0.0000 | [0.0000, 0.0000] |
| S8 stationary | harmonic | V3 | proposed | A_late | 0.1834 | [0.1566, 0.2071] |
| S8 stationary | harmonic | V4 | RLS + det | A_early | 0.6248 | [0.2634, 0.9223] |
| S8 stationary | harmonic | V4 | RLS + det | A_late | -0.4174 | [-0.4614, -0.3733] |
| S8 stationary | harmonic | V4 | SFTF-H + det | A_early | 0.5984 | [0.2377, 0.8935] |
| S8 stationary | harmonic | V4 | SFTF-H + det | A_late | -0.4167 | [-0.4605, -0.3725] |
| S8 stationary | harmonic | V4 | proposed | A_early | 0.0000 | [0.0000, 0.0000] |
| S8 stationary | harmonic | V4 | proposed | A_late | 0.2661 | [0.2380, 0.2947] |
| S8 stationary | harmonic | V5 | RLS + det | A_early | 0.6080 | [0.2650, 0.8972] |
| S8 stationary | harmonic | V5 | RLS + det | A_late | -0.5256 | [-0.5667, -0.4817] |
| S8 stationary | harmonic | V5 | SFTF-H + det | A_early | 0.5840 | [0.2415, 0.8681] |
| S8 stationary | harmonic | V5 | SFTF-H + det | A_late | -0.5248 | [-0.5663, -0.4810] |
| S8 stationary | harmonic | V5 | proposed | A_early | -0.0160 | [-0.0420, 0.0128] |
| S8 stationary | harmonic | V5 | proposed | A_late | 0.1635 | [0.1395, 0.1846] |
| S8 stationary | harmonic | V6 | RLS + det | A_early | -0.9549 | [-1.1474, -0.7739] |
| S8 stationary | harmonic | V6 | RLS + det | A_late | -0.2061 | [-0.2130, -0.1994] |
| S8 stationary | harmonic | V6 | SFTF-H + det | A_early | -0.9574 | [-1.1511, -0.7789] |
| S8 stationary | harmonic | V6 | SFTF-H + det | A_late | -0.2062 | [-0.2131, -0.1995] |
| LAB R20_f | ar1 | V1 | RLS + det | A_early | 4.6588 | [3.8217, 5.5850] |
| LAB R20_f | ar1 | V1 | RLS + det | A_late | -2.4635 | [-2.7381, -2.1990] |
| LAB R20_f | ar1 | V1 | SFTF-H + det | A_early | 4.6242 | [3.7918, 5.5551] |
| LAB R20_f | ar1 | V1 | SFTF-H + det | A_late | -2.4343 | [-2.6996, -2.1704] |
| LAB R20_f | ar1 | V1 | proposed | A_early | -0.0010 | [-0.0213, 0.0026] |
| LAB R20_f | ar1 | V1 | proposed | A_late | 0.9683 | [0.7914, 1.2206] |
| LAB R20_f | ar1 | V2 | RLS + det | A_early | 4.6149 | [3.9134, 5.5505] |
| LAB R20_f | ar1 | V2 | RLS + det | A_late | -0.8258 | [-0.8884, -0.7668] |
| LAB R20_f | ar1 | V2 | SFTF-H + det | A_early | 4.5754 | [3.8815, 5.5201] |
| LAB R20_f | ar1 | V2 | SFTF-H + det | A_late | -0.7901 | [-0.8567, -0.7295] |
| LAB R20_f | ar1 | V2 | proposed | A_early | 0.0097 | [-0.1641, 0.1542] |
| LAB R20_f | ar1 | V2 | proposed | A_late | 2.6930 | [2.3486, 3.0380] |
| LAB R20_f | ar1 | V3 | RLS + det | A_early | 4.5162 | [3.7275, 5.4110] |
| LAB R20_f | ar1 | V3 | RLS + det | A_late | -4.0816 | [-4.4821, -3.6745] |
| LAB R20_f | ar1 | V3 | SFTF-H + det | A_early | 4.4861 | [3.7016, 5.3770] |
| LAB R20_f | ar1 | V3 | SFTF-H + det | A_late | -4.0316 | [-4.4396, -3.6446] |
| LAB R20_f | ar1 | V3 | proposed | A_early | -0.1280 | [-0.2945, 0.0096] |
| LAB R20_f | ar1 | V3 | proposed | A_late | -0.5592 | [-0.6600, -0.4505] |
| LAB R20_f | ar1 | V4 | RLS + det | A_early | 4.5162 | [3.7275, 5.4110] |
| LAB R20_f | ar1 | V4 | RLS + det | A_late | -4.5719 | [-4.9772, -4.1516] |
| LAB R20_f | ar1 | V4 | SFTF-H + det | A_early | 4.4861 | [3.7016, 5.3770] |
| LAB R20_f | ar1 | V4 | SFTF-H + det | A_late | -4.5343 | [-4.9241, -4.1274] |
| LAB R20_f | ar1 | V4 | proposed | A_early | -0.1280 | [-0.2945, 0.0096] |
| LAB R20_f | ar1 | V4 | proposed | A_late | -1.0120 | [-1.1606, -0.8839] |
| LAB R20_f | ar1 | V5 | RLS + det | A_early | 3.9006 | [2.8604, 4.8057] |
| LAB R20_f | ar1 | V5 | RLS + det | A_late | -5.4283 | [-6.1240, -4.8183] |
| LAB R20_f | ar1 | V5 | SFTF-H + det | A_early | 3.8661 | [2.8286, 4.7765] |
| LAB R20_f | ar1 | V5 | SFTF-H + det | A_late | -5.4016 | [-6.0759, -4.8007] |
| LAB R20_f | ar1 | V5 | proposed | A_early | -0.8418 | [-1.0183, -0.6742] |
| LAB R20_f | ar1 | V5 | proposed | A_late | -1.9119 | [-2.2496, -1.5935] |
| LAB R20_f | ar1 | V6 | RLS + det | A_early | 0.0594 | [0.0123, 0.0933] |
| LAB R20_f | ar1 | V6 | RLS + det | A_late | -0.1134 | [-0.1257, -0.1046] |
| LAB R20_f | ar1 | V6 | SFTF-H + det | A_early | 0.0591 | [0.0118, 0.0928] |
| LAB R20_f | ar1 | V6 | SFTF-H + det | A_late | -0.1134 | [-0.1258, -0.1047] |
| LAB R20_f | harmonic | V1 | RLS + det | A_early | 3.6976 | [3.1485, 4.2403] |
| LAB R20_f | harmonic | V1 | RLS + det | A_late | -0.7379 | [-0.8005, -0.6809] |
| LAB R20_f | harmonic | V1 | SFTF-H + det | A_early | 3.6828 | [3.1337, 4.2180] |
| LAB R20_f | harmonic | V1 | SFTF-H + det | A_late | -0.6975 | [-0.7642, -0.6406] |
| LAB R20_f | harmonic | V1 | proposed | A_early | 0.0024 | [0.0001, 0.0088] |
| LAB R20_f | harmonic | V1 | proposed | A_late | 0.1875 | [0.1314, 0.2610] |
| LAB R20_f | harmonic | V2 | RLS + det | A_early | 3.9252 | [3.4161, 4.4676] |
| LAB R20_f | harmonic | V2 | RLS + det | A_late | -0.5574 | [-0.5726, -0.5451] |
| LAB R20_f | harmonic | V2 | SFTF-H + det | A_early | 3.9138 | [3.3947, 4.4579] |
| LAB R20_f | harmonic | V2 | SFTF-H + det | A_late | -0.5221 | [-0.5381, -0.5058] |
| LAB R20_f | harmonic | V2 | proposed | A_early | 0.2571 | [0.1915, 0.3247] |
| LAB R20_f | harmonic | V2 | proposed | A_late | 0.3585 | [0.2874, 0.4559] |
| LAB R20_f | harmonic | V3 | RLS + det | A_early | 3.5804 | [3.0867, 4.1349] |
| LAB R20_f | harmonic | V3 | RLS + det | A_late | -0.7926 | [-0.8929, -0.7253] |
| LAB R20_f | harmonic | V3 | SFTF-H + det | A_early | 3.5620 | [3.0722, 4.1119] |
| LAB R20_f | harmonic | V3 | SFTF-H + det | A_late | -0.7506 | [-0.8571, -0.6936] |
| LAB R20_f | harmonic | V3 | proposed | A_early | -0.0774 | [-0.2054, 0.0221] |
| LAB R20_f | harmonic | V3 | proposed | A_late | 0.1123 | [0.0787, 0.1450] |
| LAB R20_f | harmonic | V4 | RLS + det | A_early | 3.5804 | [3.0867, 4.1349] |
| LAB R20_f | harmonic | V4 | RLS + det | A_late | -0.8285 | [-0.9232, -0.7558] |
| LAB R20_f | harmonic | V4 | SFTF-H + det | A_early | 3.5620 | [3.0722, 4.1119] |
| LAB R20_f | harmonic | V4 | SFTF-H + det | A_late | -0.7782 | [-0.8907, -0.7272] |
| LAB R20_f | harmonic | V4 | proposed | A_early | -0.0774 | [-0.2054, 0.0221] |
| LAB R20_f | harmonic | V4 | proposed | A_late | 0.0909 | [0.0472, 0.1423] |
| LAB R20_f | harmonic | V5 | RLS + det | A_early | 3.1094 | [2.5763, 3.7187] |
| LAB R20_f | harmonic | V5 | RLS + det | A_late | -1.2756 | [-1.4610, -1.0987] |
| LAB R20_f | harmonic | V5 | SFTF-H + det | A_early | 3.0978 | [2.5620, 3.7037] |
| LAB R20_f | harmonic | V5 | SFTF-H + det | A_late | -1.2336 | [-1.4221, -1.0669] |
| LAB R20_f | harmonic | V5 | proposed | A_early | -0.5547 | [-0.6476, -0.4637] |
| LAB R20_f | harmonic | V5 | proposed | A_late | -0.3040 | [-0.4674, -0.1835] |
| LAB R20_f | harmonic | V6 | RLS + det | A_early | 0.0220 | [0.0153, 0.0289] |
| LAB R20_f | harmonic | V6 | RLS + det | A_late | -0.1199 | [-0.1231, -0.1161] |
| LAB R20_f | harmonic | V6 | SFTF-H + det | A_early | 0.0215 | [0.0148, 0.0283] |
| LAB R20_f | harmonic | V6 | SFTF-H + det | A_late | -0.1200 | [-0.1233, -0.1163] |

| 条件 | 雑音 | 相手 | 変種 | A_late CI 下限 [dB] | 読み方 |
|---|---|---|---|---:|---|
| S8 stationary | ar1 | RLS + det | V1 | -0.7591 | その要因だけでは説明できない |
| S8 stationary | ar1 | SFTF-H + det | V1 | -0.7591 | その要因だけでは説明できない |
| S8 stationary | ar1 | RLS + det | V2 | -0.5678 | その要因だけでは説明できない |
| S8 stationary | ar1 | SFTF-H + det | V2 | -0.5678 | その要因だけでは説明できない |
| S8 stationary | ar1 | RLS + det | V3 | -0.5622 | その要因だけでは説明できない |
| S8 stationary | ar1 | SFTF-H + det | V3 | -0.5623 | その要因だけでは説明できない |
| S8 stationary | ar1 | RLS + det | V4 | -0.4567 | その変更で差が消えた |
| S8 stationary | ar1 | SFTF-H + det | V4 | -0.4567 | その変更で差が消えた |
| S8 stationary | ar1 | RLS + det | V5 | -0.5581 | その要因だけでは説明できない |
| S8 stationary | ar1 | SFTF-H + det | V5 | -0.5580 | その要因だけでは説明できない |
| S8 stationary | ar1 | RLS + det | V6 | -0.1946 | その変更で差が消えた |
| S8 stationary | ar1 | SFTF-H + det | V6 | -0.1946 | その変更で差が消えた |
| S8 stationary | harmonic | RLS + det | V1 | -0.7396 | その要因だけでは説明できない |
| S8 stationary | harmonic | SFTF-H + det | V1 | -0.7389 | その要因だけでは説明できない |
| S8 stationary | harmonic | RLS + det | V2 | -0.7465 | その要因だけでは説明できない |
| S8 stationary | harmonic | SFTF-H + det | V2 | -0.7460 | その要因だけでは説明できない |
| S8 stationary | harmonic | RLS + det | V3 | -0.5503 | その要因だけでは説明できない |
| S8 stationary | harmonic | SFTF-H + det | V3 | -0.5498 | その要因だけでは説明できない |
| S8 stationary | harmonic | RLS + det | V4 | -0.4614 | その変更で差が消えた |
| S8 stationary | harmonic | SFTF-H + det | V4 | -0.4605 | その変更で差が消えた |
| S8 stationary | harmonic | RLS + det | V5 | -0.5667 | その要因だけでは説明できない |
| S8 stationary | harmonic | SFTF-H + det | V5 | -0.5663 | その要因だけでは説明できない |
| S8 stationary | harmonic | RLS + det | V6 | -0.2130 | その変更で差が消えた |
| S8 stationary | harmonic | SFTF-H + det | V6 | -0.2131 | その変更で差が消えた |
| LAB R20_f | ar1 | RLS + det | V1 | -2.7381 | その要因だけでは説明できない |
| LAB R20_f | ar1 | SFTF-H + det | V1 | -2.6996 | その要因だけでは説明できない |
| LAB R20_f | ar1 | RLS + det | V2 | -0.8884 | その要因だけでは説明できない |
| LAB R20_f | ar1 | SFTF-H + det | V2 | -0.8567 | その要因だけでは説明できない |
| LAB R20_f | ar1 | RLS + det | V3 | -4.4821 | その要因だけでは説明できない |
| LAB R20_f | ar1 | SFTF-H + det | V3 | -4.4396 | その要因だけでは説明できない |
| LAB R20_f | ar1 | RLS + det | V4 | -4.9772 | その要因だけでは説明できない |
| LAB R20_f | ar1 | SFTF-H + det | V4 | -4.9241 | その要因だけでは説明できない |
| LAB R20_f | ar1 | RLS + det | V5 | -6.1240 | その要因だけでは説明できない |
| LAB R20_f | ar1 | SFTF-H + det | V5 | -6.0759 | その要因だけでは説明できない |
| LAB R20_f | ar1 | RLS + det | V6 | -0.1257 | その変更で差が消えた |
| LAB R20_f | ar1 | SFTF-H + det | V6 | -0.1258 | その変更で差が消えた |
| LAB R20_f | harmonic | RLS + det | V1 | -0.8005 | その要因だけでは説明できない |
| LAB R20_f | harmonic | SFTF-H + det | V1 | -0.7642 | その要因だけでは説明できない |
| LAB R20_f | harmonic | RLS + det | V2 | -0.5726 | その要因だけでは説明できない |
| LAB R20_f | harmonic | SFTF-H + det | V2 | -0.5381 | その要因だけでは説明できない |
| LAB R20_f | harmonic | RLS + det | V3 | -0.8929 | その要因だけでは説明できない |
| LAB R20_f | harmonic | SFTF-H + det | V3 | -0.8571 | その要因だけでは説明できない |
| LAB R20_f | harmonic | RLS + det | V4 | -0.9232 | その要因だけでは説明できない |
| LAB R20_f | harmonic | SFTF-H + det | V4 | -0.8907 | その要因だけでは説明できない |
| LAB R20_f | harmonic | RLS + det | V5 | -1.4610 | その要因だけでは説明できない |
| LAB R20_f | harmonic | SFTF-H + det | V5 | -1.4221 | その要因だけでは説明できない |
| LAB R20_f | harmonic | RLS + det | V6 | -0.1231 | その変更で差が消えた |
| LAB R20_f | harmonic | SFTF-H + det | V6 | -0.1233 | その変更で差が消えた |
