"""Render measured path totals without replaying controllers."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];out=ROOT/'results/r16b/mcu/budget'
d=json.loads((out/'summary.json').read_text());m=json.loads((out/'memory.json').read_text())
lines=['## C 実測による経路の合計（J8続行）','',
 '4 run × 312 = 1,248ホップ、すべて seed 300。Cソースの実行された浮動小数点 + / − / × / ÷（複合代入を含む）を計数した。FFT内部の演算を既に含み、FFTモデルを二重加算していない。整数・アドレス・比較・コピー・単項符号反転は含めない。sin/cos/sqrt/log/exp/lgamma/pow/fabsは呼出数を別記し、1 FLOPとは換算しない。診断用objectiveの計算も含む。Python論文側の統一FFTモデルとは別のC実装のソース演算数である。',
 '計装は一時生成ソースのみで行い、全1,248ホップで通常版との係数・誤差信号のビット一致を確認した。カテゴリは検出成立→候補棄却→残りの分岐の優先順で重複を除いた。','',
 '| 経路 | ホップ数 | 全ホップの合計FLOP | 最大/ホップFLOP | 最大の条件・ホップ |',
 '|---|---:|---:|---:|---|']
for name in ('steady','candidate_rejected','detected','weighted','nested'):
 g=d['categories'][name];r=g['maximum'];lines.append(f"| {name} | {g['hops']} | {g['total_flops']:,} | {r['total_flops']:,} | {r['case']} / {r['hop']} |")
lines+=['',f"総合計 **{d['total_flops']:,} FLOP**。これは4 runの合計であり、1ホップの予算ではない。観測最大は検出成立の **65,818,827 FLOP/ホップ**。入力範囲内の実測であり、すべての将来入力に対するWCET上限ではない。",'',
 '| 経路の最大ホップ | FFT長: 正 / 逆 回数 | 明示的dot呼出数（長さ512） | 数学関数の呼出数 |',
 '|---|---|---:|---|']
for name,g in d['categories'].items():
 r=g['maximum'];f='; '.join(f"{n}: {v['forward']}/{v['inverse']}" for n,v in sorted(r['fft'].items(),key=lambda v:int(v[0])))
 math='; '.join(f'{k}={v}' for k,v in r['math'].items() if v)
 lines.append(f"| {name} | {f} | {r['dots'].get('512',0)} | {math} |")
lines+=['','内積の汎用PCG・sandwich・イベントの明示dotは512要素。停止判定のxp/xr/xxも各512要素で、融合ループのためdot呼出表には含めず算術合計には含む。信号FIRは制御512、真の二次経路と推定二次経路は各入力長（最大2048）、起動時は利用可能履歴に制限。最大8192 FFTと境界用4096 FFTも実行回数に含む。全ホップのFFT/内積/数学関数はhops.jsonlに保存。','',
 '### Cのメモリ合計','',
 f"native GCC x86_64 -O2の `sizeof(apcg_full)` は **{m['state_bytes']:,} bytes**（アラインメント{m['alignment']}）。全経路が同じ固定所有状態を再使用するため、経路で増えるheapは0。以下は重複なしの内訳。",'',
 '| 領域 | bytes |','|---|---:|']
for k,v in m['members'].items():lines.append(f'| {k} | {v:,} |')
lines+=['',f"GCC -fstack-usage の各関数フレームをすべて加えた保守的な自前スタック上限は **{m['own_stack_conservative_bound_bytes']:,} bytes**、状態と合わせて **{m['own_state_plus_stack_bound_bytes']:,} bytes**。同時に全関数が積まれるという意味ではなく、非再帰とPCGコールバックを含む安全側の合計。libc/libm・呼出元・割込みのスタックは別枠で、MCUの実行時全体ピークは未確認。メモリフレームの実測一覧はmemory.json。",'',
 '配置: 2MBを超えるモノリシック状態をDTCM/OCRAMへ無理に置かず、現行計測実装は状態・入力再生・FFT単体バッファを初期化済みSDRAMへ置く。入力の元データはFlashからコピーする。スタックはDTCM、コードはボードの既存XIP/ITCM配置を保持する。係数だけTCMへ分割するには構造変更が必要なので今回は行っていない。リンクmapとSDRAM境界を実機用SDKで再確認する。',
 'SDK/CMSIS-DSPの8192対応に依存せず、PCで256–8192点の正逆を検証済みの現行ポータブルFFTを用いる。','',
 '再生成: 別のツール用venvへpycparser==3.12とnumpy==2.5.3を導入し、tools/mcu/profile.py（C照合を再実行）、tools/mcu/memory.py、tools/mcu/budget_summary.pyの順。科学計算用.venvには依存を追加しない。','']
verification=ROOT/'results/r16b/mcu/firmware/build_verification.json'
if verification.exists():
 v=json.loads(verification.read_text())
 lines += ['### CM7クロスリンクで確認した追加の容量','',f"SDK 2.16.000・GCC 14.2.1のMCU状態サイズは **{v['MCU_state_bytes']:,} bytes**。リンク済みファームウェアのRAM予約合計は **{v['linked_RAM_reserved_sum_bytes']:,} bytes**（SDRAMの状態・再生入力・単体FFT、SDKデータ、heap/stack各64KiBを含む）。この予約容量と実行時ピークは区別し、stack watermark・外部libmと割込みの同時使用は実機で確認する。ELFセクション一覧と版はresults/r16b/mcu/firmware/。",'']
(out/'summary.md').write_text('\n'.join(lines))
p=ROOT/'docs/mcu/BUDGET.md';original=p.read_text().split('\n## C 実測による経路の合計（J8続行）')[0].replace('# 段階 1: 演算・メモリ予算（調査途中）','# 段階 1: 演算・メモリ予算')
p.write_text(original.rstrip()+'\n\n'+'\n'.join(lines))
