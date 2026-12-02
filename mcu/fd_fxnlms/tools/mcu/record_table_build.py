"""Record the SDK-linked table-enabled ELF, map and RAM reservation."""
import argparse,gzip,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--build-dir',type=Path,required=True);p.add_argument('--project-dir',type=Path,required=True);p.add_argument('--toolchain',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=True);elf=a.project_dir/'armgcc/flexspi_nor_release/semc_cm7.elf';linkmap=a.build_dir/'apcg.map'
sha=lambda b:hashlib.sha256(b).hexdigest()
size=subprocess.check_output([str(a.toolchain/'bin/arm-none-eabi-size'),'-A',str(elf)],text=True)
nm=subprocess.check_output([str(a.toolchain/'bin/arm-none-eabi-nm'),'-S',str(elf)],text=True)
ram=[]
for line in size.splitlines():
 f=line.split()
 if len(f)==3 and f[1].isdigit() and f[2].isdigit():
  address=int(f[2])
  if 0x20000000<=address<0x30000000 or 0x80000000<=address<0x84000000:ram.append(dict(section=f[0],bytes=int(f[1]),address=hex(address)))
symbols={}
for line in nm.splitlines():
 f=line.split()
 if len(f)==4 and f[3] in ('twiddle','rotation','tables_ready','state'):symbols[f[3]]=dict(address='0x'+f[0],bytes=int(f[1],16))
assert set(symbols)=={'twiddle','rotation','tables_ready','state'}
assert sum(symbols[k]['bytes'] for k in ('twiddle','rotation','tables_ready'))==278500
assert all(0x80000000<=int(symbols[k]['address'],16)<0x84000000 for k in ('twiddle','rotation'))
record=dict(sdk_link_passed=True,hardware_run=False,hardware_measurement='未確認',Rev_C4_compatibility='未確認',
 ELF_sha256=sha(elf.read_bytes()),map_sha256=sha(linkmap.read_bytes()),
 linked_RAM_sections=ram,linked_RAM_reserved_sum_bytes=sum(x['bytes'] for x in ram),symbols=symbols,
 MCU_state_bytes=symbols['state']['bytes'],shared_table_bytes=278500,
 compiler=subprocess.check_output([str(a.toolchain/'bin/arm-none-eabi-gcc'),'--version'],text=True).splitlines()[0],
 sdk_core_commit='6f3fd257cdcf978a4d26e7d6e9eed9240037422b',examples_commit='8ebfdb8c37c30b3c8e312d32ba7b0967f01c0bec',cmsis_commit='ace291fb56654b2a62b4a80cbba8a75abb36aa18',
 criterion='b91e2f6 unchanged',known_C_Python_exceedance_count=1,stack_runtime_peak='未確認',
 source_sha256={str(f.relative_to(ROOT)):sha(f.read_bytes()) for f in [ROOT/'firmware/mcu/replay.c',*[ROOT/'src'/n for n in (ROOT/'firmware/mcu/sources.txt').read_text().splitlines()]]})
(a.output/'build_verification.json').write_text(json.dumps(record,sort_keys=True,indent=2,ensure_ascii=False)+'\n')
(a.output/'elf_sections.txt').write_text(size.rstrip()+'\n')
(a.output/'link.map.gz').write_bytes(gzip.compress(linkmap.read_bytes(),mtime=0))
(a.output/'symbols.txt').write_text('\n'.join(l for l in nm.splitlines() if l.split()[-1] in symbols)+'\n')
(a.output/'link_command.txt').write_text((a.build_dir/'CMakeFiles/semc_cm7.elf.dir/link.txt').read_text())
print(record['ELF_sha256'],record['linked_RAM_reserved_sum_bytes'])
