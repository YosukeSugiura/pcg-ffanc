# Rule 17 評価シードの事前監査

- 全80リモートブランチを取得し、ローカルとリモートを含む到達可能な履歴を浅い境界なしで検索した。履歴の results/ と docs/current/ にあるテキスト、JSON、JSONL、gzip、CSV 等の15,909 blob（展開後 7,403,056,977 bytes）を確認。欠損・展開エラーなし。38のNPZと、参照範囲を指定する記録生成スクリプトも確認した。
- 検索中に動いた codex/r17-prep の頭は、走査済みの 94e05074 から 405282e3 まで差分を追った。追加記録は seed 300 の CPU 比較元と 600–619 の信号のみの校正値。対象範囲のANC実行記録なし。
- 明示的な該当 seed の保存記録は results/closed_loop/ の2ファイルに各40件。生成元 experiments/verify_closed_loop.py には独自の合成 plant と controller_run があり、prototype_new_algorithms.run は呼ばない。インポートした同モジュールからは shat_shift 等の数値ヘルパーを利用する。Rule 17 §1.1 の ANC シミュレータで 1000–1039 を実行した記録は見つからなかった。
- compare_shrinkage.py と oracle_vss.py の合成回帰は、ANC の prepare_signals と同じ default_rng(seed + 1000003) を二次雑音に使う。同一シード・同じ初期状態では secondary_noise_for_snr が読む標準正規乱数列の先頭部分が同一。標本長や、一次騒音を基準にした中心化・正規化・倍率は異なり得る。この重なりは Rule 17 §1.1 の開示対象。新しい実行や設定変更は加えていない。

証跡は seed_audit_inventory.json と seed_audit_supplement.json。再走査は python experiments/revision17_seed_audit.py と同コマンドの --supplement。
