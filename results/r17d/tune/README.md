# Rule 17d §1

## 調整

Rule 17 の Python 環境で実行する。スコアと許容差の判定には丸めていない値を使う。

```sh
export PRA_NUM_THREADS=2 RLS_FAST=1 RLS_NUMBA=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1
python experiments/revision17d_tune.py reproduce
python experiments/revision17d_tune.py tune
```

旧スコア照合は保存記録の PRA スレッド数（RLS+CUSUM は3、他は2）を使う。再調整は Rule 17 の PRA 2スレッドで実行する。検出の借用先は Rule 17 の proposed 同一セル・シードの run。シードは 300–309、600–619。失敗を含む設定のスコアは選択対象外とする。

## 本評価の再実行手順案
以下は実装前の案。現在の実行手順は末尾に記載。

既存の `revision17_pipeline.py shard` は `--shards 8 --part 0..7` でシードを剰余分割できる。手法や設定ファイルを指定する引数は現時点でない。既定の経路を維持し、再調整用の明示オプションとして次を追加する。

1. `--methods` で既存の行名の部分集合、`--settings` でコミット済みの `selected.json`、`--donor-shards` で固定済みの `results/r17/shards/`、`--output` で新しい出力先を指定する。この4つは同時に指定する。既定値は Rule 17 の既存処理。設定の差分がある行だけを対象にする。
2. 各セットと各剰余 part について、旧シャードを `(set, cell, seed)` で照合する。提案法の `detections`（空リストも有効）を +det 行の `det_events` に渡す。旧シャードが欠けている、重複する、設定や参照パワーの照合に失敗した場合は停止する。FLOP を記録する場合、既存コードは検出器のホップ別計数も使うため、保存された合計の適応 FLOP と検出器単独 FLOP を同一視しない。単独計数が必要なら、互換性を照合した提案法の計数を用意する。
3. Rule 17 のセット・校正・失敗処理を使用。旧シャードは維持し、新しい記録は独立したディレクトリに出力する。集計の際は同じキーの変更行だけを置き換え、Rule 17 で定めた family 単位で再集計する。
4. 並列化は全7セット × 8パート。各パートに5シードが入る。手法ごとの旧シャードの `wall_s` をセット内で足し、実行対象の手法だけを合算すると処理時間を見積もれる。パート均等近似はその8分の1。入出力、CPU照合、参照信号の生成と録り直しによる増減は別途見込む。

このジョブでは本評価を実行しない。

旧シャードの `wall_s` を12手法すべてで合計した参考値。変更手法が決まったら、対象行だけで再計算する。表の「1パート」は8分割の平均で、CPU照合などの固定の時間は含まない。

| セット | セル数 | 12手法の合計 [h] | 1パートの平均 [min] |
|---|---:|---:|---:|
| E-A | 15 | 4.15 | 31.12 |
| E-SW | 8 | 2.09 | 15.70 |
| E-SP | 6 | 1.54 | 11.56 |
| E-B | 8 | 2.50 | 18.77 |
| E-C | 8 | 2.41 | 18.07 |
| E-MM | 8 | 2.20 | 16.48 |
| E-SE | 12 | 3.09 | 23.17 |

## 本評価準備の照合結果

結合済み summary の12手法を Rule 17 の固定設定と照合した。設定差分のある8手法は `selected.json` の `_changed_methods` に記録し、`_changes` に旧・新の設定を記録した。集計の `complete` は調整記録の結合完了を表す。

評価パイプラインを変更する前に、既定経路で E-A の部屋 A・ar1・S2、seed 1000 を旧シャード `results/r17/shards/E-A/part-0-of-8.jsonl` と照合した。計時 `wall_s` を除いても、全17行で残差・参照パワー列（`tp`、`up`）が不一致。提案法の差は A1 +0.000438879688 dB、A2 −2.91×10⁻¹¹ dB。全行で最大の絶対差は A1 が `abl_old_apcg` の 0.002848515955 dB、A2 が RLS の 0.000002027471 dB。検出、再始動、失敗フラグ、保存された演算量の列は一致した。旧記録は AMD EPYC 7763 / Python 3.13.18、今回の実行は Intel Xeon Platinum 8573C / Python 3.13.5。差の原因は未特定。要求されたビット一致を満たさず、評価パイプラインと smoke の作業は停止した。

変更8手法の旧 `wall_s` による実行時間の見積もりを下表に示す。1パートは8分割の平均。I/O、CPU照合、参照信号生成などは含まない。

| セット | 8手法の合計 [h] | 1パート平均 [min] |
|---|---:|---:|
| E-A | 3.21 | 24.08 |
| E-SW | 1.62 | 12.15 |
| E-SP | 1.23 | 9.26 |
| E-B | 1.92 | 14.40 |
| E-C | 1.82 | 13.67 |
| E-MM | 1.72 | 12.89 |
| E-SE | 2.40 | 17.99 |

真の変化時刻の評価は、旧シャードの対象5手法の `wall_s` の合計で約85.72分。内訳は E-A 16.57分（S2 × 2雑音）、E-B 34.50分と E-C 34.65分（各 S2・R2 × 2雑音）。8分割の平均は全セット合計で約10.72分。検出器を停止する効果など、新モード固有の時間差は未確認。

## Rule 17d の実行手順

上の停止記録は旧照合条件での経緯。現在の照合条件による結果は `../smoke/cross_cpu.json`。同じ機械で全17行の決定的な保存項目がビット一致し、別CPUの必須項目と 0.01 dB の閾値を満たした。

本評価を開始する場合は、Rule 17 環境の Python が PATH に入った状態で、各ジョブを別々の作業ツリーまたはチェックアウトで実行する。各ジョブ内のパートは 0〜7 の順で、1パート内では2ワーカー。パートの完成後、その JSONL だけを指定枝へコミットし通常 push する。`--plan` を第2引数に付けると件数と対象を確認できる。

```sh
git switch -c r17d-out/eval-j1 r17d/eval-prep
bash experiments/revision17d_jobs.sh J1

git switch -c r17d-out/eval-j2 r17d/eval-prep
bash experiments/revision17d_jobs.sh J2

git switch -c r17d-out/eval-j3 r17d/eval-prep
bash experiments/revision17d_jobs.sh J3

git switch -c r17d-out/eval-j4 r17d/eval-prep
bash experiments/revision17d_jobs.sh J4
```

J1 は E-A、J2 は E-B と E-C、J3 は E-SW・E-SP・E-MM、J4 は E-SE と oracle。旧記録から推定した2ワーカーの理想時間は順に **1.61、1.87、2.29、1.91時間**。旧 run の `wall_s` の合計を2で割った値で、各パート開始時の C-4 確認、I/O、2ワーカー間の不均衡は含まない。

oracle は `shard all --oracle` で E-A の S2、E-B・E-C の S2 と R2、各2雑音の10条件を選ぶ。J4 は同一パートの10条件を `results/r17d/oracle/part<k>.jsonl` にまとめる。変化は標本8000、宣言はそのホップの末尾8064。提案法は検出器を停止し、他の4行も同じ真値イベントを受け取る。通常再評価では旧提案法の同一 run の警報を使い、旧比較行の適応 FLOP から同じモデルで求めた制御器単独の FLOP を引いて検出器の台帳を復元する。5借用行間で共通範囲の台帳が一致することを確認する。

各枝の評価記録をまとめた後に `python experiments/revision17d_summary.py` を実行する。通常評価は全40シードが揃ったセットだけで family を作り、未完了パートを列挙する。oracle は同じ run の通常再評価が揃っている分を並べ、両モードの T_r に通常再評価の同じ L2 目標を使う。含める追加記録は `results/r17d/eval/<set>/part<k>.jsonl` と `results/r17d/oracle/part<k>.jsonl`。smoke は別ディレクトリに保存した。

J3 の E-MM には既存の MeshRIR アーカイブが必要。取得・MD5 照合・展開は `.github/workflows/r17-main.yml` の「MeshRIR data」と同じ手順。今回の作業環境ではアーカイブの配置を確認できていない。旧シャード2,600 run については、保存済みの警報と5借用行の検出器 FLOP 台帳の照合が通った。
