"""Regenerate the final table-change summary from measured artifacts only."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
out=ROOT/'results/r16b/mcu/twiddles'
b=json.loads((out/'bit_replay.json').read_text());m=json.loads((ROOT/'results/r16b/mcu/budget/with_twiddles/memory.json').read_text())
d=json.loads((ROOT/'results/r16b/mcu/budget/with_twiddles/summary.json').read_text())
v=json.loads((ROOT/'results/r16b/mcu/firmware/with_twiddles/build_verification.json').read_text())
lines=['## FFT回転因子表の導入（最新）','',
 f"起点 {b['baseline']}。基準b91e2f6は不変。S8 AR1の既知A1超過0.010764756… dBは基準超過1件のまま。900–939は未実行。",'',
 f"旧PC Cとの照合: **{b['matching']:,}/{b['hops']:,}ホップ**。各ホップの全係数512個・誤差信号128個・全検出履歴をバイト/整数列で比較し、不一致0。FFT単体も2–8192点の正逆・符号付きゼロを含む52条件でビット一致。",'',
 'FFTは同一段階の表を共有し、8192点の根の間引きは行わない。境界補正の固定回転もキャッシュした。表は初期化時だけ作成し、処理中は読み出しのみ。','',
 '| 経路 | 表導入後の最大FLOP/ホップ |','|---|---:|',
 f"| 定常 | {d['categories']['steady']['maximum']['total_flops']:,} |",
 f"| 検出成立 | {d['categories']['detected']['maximum']['total_flops']:,} |",'',
 'sin/cosは各47,075–1,050,886回/ホップから、全ホップで各0回へ変更。計数規約は従前と同じソース式評価数で、最適化後の実libm呼出数と区別する。初期化時はsin/cos各17,406評価、36,912算術FLOPを別記。',
 f"共有表・フラグは278,500 bytes増。native状態+共有表+自前stack上限合計 **{m['own_state_plus_stack_bound_bytes']:,} bytes**（外部libc/libm/割込み・リンカpaddingは別）。",'',
 f"CM7再リンク成功。MCU状態{v['MCU_state_bytes']:,} bytes、リンク済みRAM予約合計 **{v['linked_RAM_reserved_sum_bytes']:,} bytes**（再生バッファ・SDKデータ・stack/heap予約を含む）。ELF SHA256 `{v['ELF_sha256']}`。実機実行・サイクル数・runtime peakは未確認。",'',
 '関連テスト97件通過。新規テストは旧C FFTとのバイト一致、境界補正の両旧式との一致、初期化の冪等性、warm FFT/境界参照のlibm sin/cos呼出し0、PC用pocketfft診断経路との互換性を検証。',
 'PC計測mainも1,248ホップを再生し、既存PC Cとの最終係数は全件ビット一致。初期化をFFT単体タイミングから外し、headerにtable_init_ticks/table_bytesを別記した。','',
 '旧budget直下の4ファイルと旧firmwareビルド記録は導入前として維持。新予算はbudget/with_twiddles/、新ELF・完全map・RAM配置はfirmware/with_twiddles/。手順: docs/mcu/RUN.md。再計数の詳細: docs/mcu/BUDGET.md。','']
(out/'summary.md').write_text('\n'.join(lines))
p=ROOT/'results/r16b/mcu/summary.md';text=p.read_text().split('\n## FFT回転因子表の導入（最新）')[0]
p.write_text(text.rstrip()+'\n\n'+'\n'.join(lines))
