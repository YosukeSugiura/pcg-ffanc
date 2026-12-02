"""Measure native C layout and conservatively bound controller-owned stack."""
import argparse,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tests'))
from test_apcg_full import SOURCES
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
out=args.output;out.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as td:
 t=Path(td)
 subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O2','-I',str(ROOT/'include'),str(ROOT/'tools/mcu/memory.c'),str(ROOT/'src/apcg_fft.c'),'-lm','-o',str(t/'layout')],check=True)
 d=json.loads(subprocess.check_output([str(t/'layout')]))
 frames=[]
 for name in SOURCES:
  subprocess.run(['gcc','-std=c11','-O2','-fstack-usage','-I',str(ROOT/'include'),'-c',str(ROOT/'src'/name),'-o',str(t/(name+'.o'))],check=True)
 for f in t.glob('*.su'):
  for line in f.read_text().splitlines():
   loc,n,kind=line.split('\t');frames.append(dict(function=loc.split(':')[-1],bytes=int(n),qualifier=kind,source=loc.split(':')[0].split('/')[-1]))
 assert all(r['qualifier'] in ('static','dynamic,bounded') for r in frames)
 d['stack_frames']=frames;d['own_stack_conservative_bound_bytes']=sum(r['bytes'] for r in frames)
 d['own_state_plus_stack_bound_bytes']=d['state_bytes']+d['table_bytes']+d['own_stack_conservative_bound_bytes']
 d['persistent_total_bytes']=d['state_bytes']+d['table_bytes']
 d['scope']='Native x86_64 GCC -O2 layout; sum of all static function frames conservatively bounds non-recursive controller-owned frames incl callback targets. External libc/libm/caller/interrupt stack and board linker ABI are NOT included; target total is unconfirmed.'
 d['no_recursion_scope']='Controller-owned call paths including PCG callbacks are non-recursive; no processing-time malloc/calloc/realloc/free in these 16 sources.'
 d['compiler']=subprocess.check_output(['gcc','--version'],text=True).splitlines()[0]
(out/'memory.json').write_text(json.dumps(d,indent=2)+'\n')
print(d['state_bytes'],d['own_stack_conservative_bound_bytes'],d['own_state_plus_stack_bound_bytes'])
