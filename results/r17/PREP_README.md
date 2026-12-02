# Rule 17 の準備とシャード

準備では本評価シード 1000–1039 を実行しない。Rule 17 と各参照規則、提案法設定、比較法の選択は固定したまま。C-3 のビット照合はアーカイブと同じ PRA 1 スレッド。本評価とシャードごとの CPU 照合は PRA 2 スレッド。スレッド間の差は regression_pra2.md を参照する。

## 環境と入力

Python 3.13 系に numpy 2.5.3、scipy 1.18.1、pyroomacoustics 0.10.1、numba 0.68.1、llvmlite 0.50.0 を用意する。D 行選択は固定コミット 0f5b424 から読み、内容を SHA-256 と照合する。

```bash
git fetch --depth 50 origin +refs/heads/codex/r16b-tune:refs/remotes/origin/codex/r16b-tune
export PRA_NUM_THREADS=2 RLS_FAST=1 RLS_NUMBA=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1
```

E-MM を走らせるチェックアウトには、同じ SHA で固定した校正記録と、data/meshrir/S32-M441_npy.zip（MD5 4fcd6137bcadb6914d4170ff366c86f9）が必要。計数器は r16b-real-add-mul-fft-v1。共通の制御出力と Ŝ の FIR は、1ホップを得る overlap-save の FFT（ホップ＋タップ－1 を覆う最小の2のべき乗）で数える。固定の Ŝ スペクトルは初回、制御係数のスペクトルは各ホップで計上する。これは演算量用のモデルで、シミュレータのフィルタ処理を変更していない。

## 本評価の許可後にチャットへ渡すジョブ

各セットに偶数・奇数各1シャード。各チャットに下記の SET と P を1組だけ渡す。別のクローンまたは独立した worktree で実行し、同じ作業ツリーで複数シャードを走らせない。結果ファイルはセットと偶奇で分離する。

| SET | P |
|---|---|
| E-A | 0・1 |
| E-SW | 0・1 |
| E-SP | 0・1 |
| E-B | 0・1 |
| E-C | 0・1 |
| E-MM | 0・1 |
| E-SE | 0・1 |

```bash
python experiments/revision17_pipeline.py shard "$SET" --parity "$P" --authorize-main-evaluation --plan
# 実行の許可が出たジョブだけ --plan を外す。
python experiments/revision17_pipeline.py shard "$SET" --parity "$P" --authorize-main-evaluation
```

各コマンドは本評価の明示許可後に、独立したチェックアウトで1つずつ渡す。

```bash
python experiments/revision17_pipeline.py shard E-A --parity 0 --authorize-main-evaluation
python experiments/revision17_pipeline.py shard E-A --parity 1 --authorize-main-evaluation
python experiments/revision17_pipeline.py shard E-SW --parity 0 --authorize-main-evaluation
python experiments/revision17_pipeline.py shard E-SW --parity 1 --authorize-main-evaluation
python experiments/revision17_pipeline.py shard E-SP --parity 0 --authorize-main-evaluation
python experiments/revision17_pipeline.py shard E-SP --parity 1 --authorize-main-evaluation
python experiments/revision17_pipeline.py shard E-B --parity 0 --authorize-main-evaluation
python experiments/revision17_pipeline.py shard E-B --parity 1 --authorize-main-evaluation
python experiments/revision17_pipeline.py shard E-C --parity 0 --authorize-main-evaluation
python experiments/revision17_pipeline.py shard E-C --parity 1 --authorize-main-evaluation
python experiments/revision17_pipeline.py shard E-MM --parity 0 --authorize-main-evaluation
python experiments/revision17_pipeline.py shard E-MM --parity 1 --authorize-main-evaluation
python experiments/revision17_pipeline.py shard E-SE --parity 0 --authorize-main-evaluation
python experiments/revision17_pipeline.py shard E-SE --parity 1 --authorize-main-evaluation
```

各ジョブは numba キャッシュ削除後に seed 300 の CPU 照合を行い、合格後に本評価へ進む。結果は results/r17/shards/SET/parity-P.jsonl とその provenance JSON に書く。完了したファイルだけコミットする。共通の作業ブランチに push する直前に最新状態を取得し、競合がなければ fast-forward または未 push の結果コミットを取り込んで通常 push する。途中の .partial は統合対象にしない。

完了したシャードを順に集め、次で件数と provenance を確認する。

```bash
python experiments/revision17_summary.py status
```

開始済みの全セットを完了した後に限り、次で統計集計する。規則 §2 に従って開始できなかったセットだけ、明示的に --unstarted SET を追加する。

```bash
python experiments/revision17_summary.py main --all-sets-started
```

seed 300 の動作確認は `python experiments/revision17_pipeline.py smoke all`、確認表は `python experiments/revision17_summary.py smoke`。
