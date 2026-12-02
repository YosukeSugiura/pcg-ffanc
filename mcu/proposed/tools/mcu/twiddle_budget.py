"""Compare immutable pre-table counts with the new measured budget."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];base=ROOT/'results/r16b/mcu/budget';out=base/'with_twiddles'
old=json.loads((base/'summary.json').read_text());new=json.loads((out/'summary.json').read_text());memory=json.loads((out/'memory.json').read_text())
previous=[json.loads(l) for l in (base/'hops.jsonl').read_text().splitlines()]
current=[json.loads(l) for l in (out/'hops.jsonl').read_text().splitlines()]
assert len(previous)==len(current)==1248
for a,b in zip(previous,current):
 assert (a['case'],a['hop'],a['category'],a['events'],a['fft'],a['dots'])==(b['case'],b['hop'],b['category'],b['events'],b['fft'],b['dots'])
 assert b['math']['cos']==b['math']['sin']==0
for name in ('summary.json','hops.jsonl','memory.json','summary.md'):
 p=base/name;assert p.read_bytes()==subprocess.check_output(['git','show',f'7910ccb:results/r16b/mcu/budget/{name}'],cwd=ROOT),name+' pre-table evidence changed'
math={}
for category in ('all','steady','candidate_rejected','detected','weighted','nested'):
 a=[r for r in previous if category=='all' or r['category']==category];b=[r for r in current if category=='all' or r['category']==category]
 math[category]={}
 for key in ('cos','sin'):
  x=[r['math'][key] for r in a];y=[r['math'][key] for r in b]
  math[category][key]=dict(before=dict(min=min(x),max=max(x),total=sum(x),mean=sum(x)/len(x)),after=dict(min=min(y),max=max(y),total=sum(y),mean=sum(y)/len(y)))
result=dict(baseline_commit='7910ccb90c8faaddcb70242903711c4b6f6d1cbb',hops=1248,FFT_and_dot_counts_unchanged=True,
 old_total_flops=old['total_flops'],new_total_flops=new['total_flops'],sin_cos_per_hop=math,
 initialization=new['initializations'],memory=memory,
 old_budget_sha256={n:hashlib.sha256((base/n).read_bytes()).hexdigest() for n in ('hops.jsonl','summary.json','memory.json','summary.md')})
(out/'comparison.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
lines=['## 回転因子表の導入後（7910ccbとのビット照合済み）','',
 '導入前のbudget直下の4ファイルは7910ccbとバイト一致のまま保存。新しい実測はwith_twiddles/。FFTの各段階で同じ式を一度だけ評価し、正逆の符号付きゼロも保存した。8192点の根の間引きは使わず、同じ段階の表を各変換長で共有する。',
 '同じ4入力・seed 300、1,248ホップ。全係数638,976個・誤差信号159,744標本・検出履歴が旧PC Cと全件ビット一致。基準b91e2f6とS8 AR1の超過1件は維持。','',
 '| 経路 | ホップ数 | 導入前 最大FLOP/ホップ | 導入後 最大FLOP/ホップ | 導入後 経路合計FLOP |',
 '|---|---:|---:|---:|---:|']
for k in ('steady','candidate_rejected','detected','weighted','nested'):
 a=old['categories'][k];b=new['categories'][k]
 lines.append(f"| {k} | {b['hops']} | {a['maximum']['total_flops']:,} | {b['maximum']['total_flops']:,} | {b['total_flops']:,} |")
lines+=['',f"4 run合計FLOP: {old['total_flops']:,} → **{new['total_flops']:,}**。計数規約は導入前と同じ。FFT内部の演算を含み二重加算しない。診断objectiveを含み、数学関数を1FLOPへ換算しない。観測最大でありWCETではない。",'',
 '| 経路 | sin回数/ホップ 導入前 min–max | cos回数/ホップ 導入前 min–max | 導入後 sin / cos |',
 '|---|---:|---:|---:|']
for k,v in math.items():
 a=v['sin']['before'];b=v['cos']['before'];lines.append(f"| {k} | {a['min']:,}–{a['max']:,} | {b['min']:,}–{b['max']:,} | 0 / 0 |")
lines+=['','初期化時だけsin/cos各17,406回（ソース式の評価数。定数折畳みやsincosへの結合により、通常ビルドの実libm呼出数とは異なり得る）、算術36,912 FLOP（1プロセス/共有表の初回だけ）。その後のホップは全1,248件でsin/cos各0回。FFT回数・dot回数は全ホップで導入前と同じ。sqrt/exp/log/lgamma/pow/fabsもホップ別のJSONLに保存。','',
 '| 経路の最大ホップ | 点数: FFT正 / 逆回数 | 数学関数呼出数（非ゼロ） |',
 '|---|---|---|']
for k,g in new['categories'].items():
 r=g['maximum'];fft='; '.join(f"{n}: {v['forward']}/{v['inverse']}" for n,v in sorted(r['fft'].items(),key=lambda x:int(x[0])))
 calls='; '.join(f'{key}={v}' for key,v in r['math'].items() if v) or 'なし'
 lines.append(f'| {k} | {fft} | {calls} |')
lines+=['','### 表を含むメモリ','',
 f"native Cの状態 {memory['state_bytes']:,} bytes は不変。共有表とreadyフラグは **{memory['table_bytes']:,} bytes増**（FFT段階表262,112、境界回転表16,384、フラグ4）。全制御器で1セットであり各状態へ複製しない。永続領域計 {memory['persistent_total_bytes']:,} bytes。自前stackの保守的な全関数フレーム合計 {memory['own_stack_conservative_bound_bytes']:,} bytes を加えると **{memory['own_state_plus_stack_bound_bytes']:,} bytes**。リンカpaddingと外部libc/libm/割込み等は別、実行時peakは未確認。",'',
 '表はMCUでは.apcg_sdram（NOLOAD、32byte整列）。SDRAM初期化後、apcg_full_init/steady_initで表を作り終えてからホップを測る。表作成自体は単一スレッドで行い、作成後は変更しない。独立FFTの初回だけは互換の遅延初期化があるため、単体計測でも必ず先にapcg_fft_initを呼ぶ。','',
 '再計数: tools/mcu/profile.py --output 新規ディレクトリ → tools/mcu/memory.py --output 同じディレクトリ。保存済み比較表だけの再生成: tools/mcu/twiddle_budget.py。','']
build=ROOT/'results/r16b/mcu/firmware/with_twiddles/build_verification.json'
if build.exists():
 v=json.loads(build.read_text())
 lines += ['### CM7再リンクの容量','',f"表導入後のMCU状態 {v['MCU_state_bytes']:,} bytes、リンク済みRAM予約合計 **{v['linked_RAM_reserved_sum_bytes']:,} bytes**。状態・共有表・再生/単体FFTバッファ・SDKデータ・stack/heap各64KiBを含む。表のSDRAM位置とフラグのDTCM位置はfirmware/with_twiddles/symbols.txt、完全なmapはlink.map.gz。実行時peakは未確認。",'']
(out/'summary.md').write_text('\n'.join(lines))
p=ROOT/'docs/mcu/BUDGET.md';text=p.read_text().split('\n## 回転因子表の導入後')[0]
text=text.replace('## C 実測による経路の合計（J8続行）','## C 実測による経路の合計（回転因子表の導入前）')
p.write_text(text.rstrip()+'\n\n'+'\n'.join(lines))
(base/'README.md').write_text('# 予算の記録\n\n直下のhops.jsonl・summary.json・memory.json・summary.mdは「回転因子表の導入前」（7910ccb）の記録で、内容は変えていない。導入後はwith_twiddles/を参照。\n')
print(new['total_flops'],memory['own_state_plus_stack_bound_bytes'],math['all']['sin'])
