# 演算量削減の選択規則 2（2026-11-24、実行前に固定）

## 経緯

- OPT_PLAN_2026-11-23.md §8 の規則をシード 600–619 に適用し、base を選んだ（results/opt/dev_select/）。
- L1 の不合格は、base が 20 run 中 19 で失敗するセル（部屋 C・harmonic・R2、両方が有効な対が 1 つ）だけによる。元の規則は、有効な対が少ないセルの扱いを定めていなかった。
- この結果を見た後で、規則を下のとおり直す。判定にはシード 600–619 を使わず、未使用のシード 620–639 だけを使う。

## 規則

- コード: opt/select の src/ffanc_norm/epcg.py（この文書のコミット時点）。
- 構成: base = shrink_from_start + sw_cv_short + fft_reuse。L1 = base + ns_fft_order + anchor_prev + ns_var='top'。L2 は対象外。
- セル: 部屋 A・B・C × ar1・harmonic × S8 stationary・S2 src 30cm・S5 src 30cm cont・R2 rig 30cm（24 セル）。シード 620–639。
- 指標: A1、A2（revision16_pipeline.measure）。対差 = L1 − base。有効な対 = 両方が失敗でない対。
- L1 の合格条件（すべて満たす）:
  1. 有効な対が 5 以上のセルすべてで、対差の中央値が A1 で +0.10 dB 以下、A2 で +0.05 dB 以下。
  2. 有効な対が 5 未満のセルは 1 の判定から外す。そのセルでは、L1 の失敗数が base の失敗数以下。
  3. 全体の失敗数が base 以下。
  4. S8 以外で、検出のある run の数が base 以上。
  5. S8 の警報の総数が base の 1.5 倍以下。
- 合格なら L1、不合格なら base を Rule 17 の提案法にする。やり直しはしない。
