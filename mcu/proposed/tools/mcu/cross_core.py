"""Cross-compile portable controller and measurement sources; SDK link is separate."""
import argparse,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--cc',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
flags=['-DAPCG_MCU=1','-std=c11','-O2','-Wall','-Wextra','-Werror','-mcpu=cortex-m7','-mthumb','-mfpu=fpv5-d16','-mfloat-abi=hard','-fno-fast-math','-ffp-contract=off','-fno-lto','-fstack-usage','-I'+str(ROOT/'include'),'-I'+str(ROOT/'firmware/mcu')]
names=(ROOT/'firmware/mcu/sources.txt').read_text().splitlines()
commands=[]
for source in [*[ROOT/'src'/n for n in names],ROOT/'firmware/mcu/replay.c',ROOT/'tools/mcu/memory.c']:
 cmd=[a.cc,*flags,'-c',str(source),'-o',str(a.output/(source.stem+'.o'))];subprocess.run(cmd,check=True);commands.append(cmd)
value=dict(compiler=subprocess.check_output([a.cc,'--version'],text=True).splitlines()[0],objects=len(commands),flags=flags,portable_sources_compile=True,SDK_firmware_link='未確認',commands=commands)
(a.output/'cross_core.json').write_text(json.dumps(value,indent=2)+'\n')
print(value['compiler'],value['objects'])
