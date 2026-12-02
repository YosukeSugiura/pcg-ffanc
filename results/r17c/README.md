# Rule 17c Job 1

規則の SHA-256 は `bff76821fc339435208b8b1e75447022f2e39baa85a61d7074e7cb6dd1925cae`。
取得元の祖先 `18389d50` を確認した。

区間統計の `rB[0]` はフィルタ済み参照信号の二乗和。各ホップで区間を伸ばしながら加算する。固定リッジの p̂ には `rB[0] / n_B` を使う。区間の上限次数の補正だけを既存の PCG で解き、それより上の係数は Rule 17 提案法と同様に錨のままとする。

## 検証

部屋 A、ar1、S2、seed 300 で、既定の `ns_anchor_ridge=None` を変更前と照合した。312 ホップの残差パワー、検出時刻・推定変化点、既存と統一の両方のホップ別演算量がビット一致した。比較したデータ（順に `tp`, `events`, `legacy`, `uniform` の dict を pickle protocol 5 で直列化）の SHA-256 は `68d877206076a82460ece7be6be48c418fa67dfea399487443726fe26835b650`。

`pytest -q tests/test_anchor_ridge.py tests/test_v3_nested.py` は 40 件合格。γ = 0 では一ブロック・縮小なしとビット一致した。γ = 10⁻¹² では、固定反復の射影 PCG の丸め感度を考慮した絶対許容差（射影次数 10⁻⁵、全次数 10⁻⁹）内で一致した。γ = 10⁸ で補正のノルムが γ = 0 の 10⁻⁶ 未満になることも確認した。

## コマンド

リポジトリのルートで、Rule 17 の Python 環境を使用する。

```sh
export PRA_NUM_THREADS=2 RLS_FAST=1 RLS_NUMBA=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1
python experiments/revision17c_tune.py
```

`tune.jsonl` は完了した調整 run の記録。調整を再生成するには同じログを使って調整スクリプトを再実行する。選択した γ のファイルをコミットしてから評価スクリプトを実行する。

本評価の準備用コマンドは次のとおり。各シャードの終端シードは範囲に含まない。既存の出力への上書きは拒否する。途中終了したシャードは、欠けのない範囲を別ファイルとして残し、未完了のシードから新しいファイルに記録する。

```sh
python experiments/revision17c_ablation.py results/r17c/eval_1000_1019.jsonl 1000 1020
python experiments/revision17c_ablation.py results/r17c/eval_1020_1039.jsonl 1020 1040
python experiments/revision17c_summary.py
```

集計は `eval_*.jsonl` を読み、記録済みシードの全セルがそろっていること、重複やシードの抜けがないことを検査する。外側の未実行シードは JSON の `unrun_seeds` に表示する。形式確認用の seed 1000・1 セルの記録は `smoke/` に置く。

## 所要時間

形式確認は seed 1000 の部屋 A・ar1・S2 の1セルのみ。両手法で 312 ホップの記録を確認し、全体で 2.70 秒（提案法 1.50 秒、固定リッジ 0.96 秒）。本評価は未実行。

調整ログの提案法・選択 γ の記録から、両手法と共通参照の生成を含む1セル・20シードの所要時間を推定した。8セルで 44.85–90.61 秒、平均 64.62 秒。23セルに外挿すると1シャード約25分、同等の計算枠で2シャードを同時に走らせる場合も経過時間は約25分の見込み。未測定セルの実時間と同時実行時の負荷は未確認。
