# Rule 17 §5: V1・V2（2026-11-25）

- コード: `experiments/revision17_theory.py`（定義は Rule 16_THEORY、Rule 16d §4）。対象は E-SW 8 セルと E-A の S1・S2 × 2 雑音の 12 セル、シード 1000–1039、480 run。
- 提案法を同じ設定で走らせ直し、最初の検出の T_d と錨 w0 を取り出した。本評価と CPU が違う（この作業環境の Intel Xeon @ 2.10GHz）ため、走らせ直した軌跡は本評価の記録と少しずれる。run ごとに、ホップごとの残差パワーの本評価との差の最大を記録した（`trace_max_abs_db_vs_main`）。最初の検出時刻は、本評価で検出した 385 run のうち 384 run で一致した。
- 記録: `v12_a.jsonl`、`v12_b.jsonl`。集計: `summary.json`。
