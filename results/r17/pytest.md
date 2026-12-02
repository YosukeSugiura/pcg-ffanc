# Rule 17 準備の pytest

環境 C、PRA 2 スレッド、RLS_FAST=1、RLS_NUMBA=1、BLAS 1 スレッド。python -m pytest -q の最終結果は **266 passed in 81.94s**（失敗・スキップ 0 件）。

MeshRIR の MD5 が一致したアーカイブから、旧テストの seed 300・480 が参照する IR [29, 83, 358, 406] と座標をローカルに展開した。途中の pytest は旧実測テストで未展開ファイルを読んで失敗した。展開後の全件再実行で解消した。データはコミット対象外。
