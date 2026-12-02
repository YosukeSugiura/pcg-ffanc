"""Prepare a standalone copy of the pinned NXP SEMC CM7 example for J8.

Does not edit SDK files. The generated project is only a buildable reference;
Rev.C4 memory timing, switches, wiring and execution remain a board review.
"""
import argparse,json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sdk-core',type=Path,required=True);p.add_argument('--examples',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
p.add_argument('--variant',choices=('full','abs'),default='full',help='full: old A-PCG replay (default); abs: proposed method replay')
p.add_argument('--git-commit',default='unknown',help='source commit recorded in the abs firmware header')
p.add_argument('--profile',action='store_true',help='compile with APCG_PROFILE=1 (section cycle counters, benchmarks)')
p.add_argument('--opt',type=int,choices=(0,1,2,3),default=0,help='optimisation level APCG_OPT (default 0: generated project unchanged); 2 adds CMSIS-DSP real FFT sources (as APCG_RFFT_BUILD=ON on the host); 3 is level 2 with the ABS arena (APCG_OPT_MEMSHARE)')
p.add_argument('--sdram-cache',choices=('wt','wbwa'),default='wt',help='SDRAM MPU region: wt write-through (SDK default) or wbwa write-back write-allocate')
p.add_argument('--place',choices=('sdram','onchip'),default='sdram',help='sdram (default): APCG state, FFT and RFFT tables in SDRAM; onchip (needs --opt 3): arena, per-call outputs and RFFT work in OCRAM, RFFT twiddles and FFT rotation table in DTCM (the 262 KB FFT twiddle table stays in SDRAM)')
p.add_argument('--cc-opt',choices=('O2','O3'),default='O2',help='ABS compiler optimisation level (default O2 = unchanged project and HEX)')
p.add_argument('--lto',action='store_true',help='link-time optimisation for the ABS sources (default off)')
p.add_argument('--fp-contract',choices=('off','fast'),default='off',help='-ffp-contract for the ABS sources (default off; fast allows FMA contraction)')
p.add_argument('--itcm',action='store_true',help='hot ABS and FFT object files (CMSIS f64 FFT, apcg_rfft/fft/operator/pcg/stats/range_stats/abs) linked into ITCM (.ram_function, copied by startup); needs --opt 2 or more')
a=p.parse_args()
# hot ABS and FFT sources (shared with tools/mcu/run_qemu_replay.sh)
HOT=[l.strip() for l in (ROOT/'firmware/mcu/itcm_hot_sources.txt').read_text().splitlines() if l.strip() and not l.startswith('#')]
if a.place=='onchip' and a.opt!=3: raise SystemExit('--place onchip requires --opt 3')
if a.itcm and a.opt<2: raise SystemExit('--itcm requires --opt 2 or 3 (the CMSIS f64 FFT sources)')
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=a.sdk_core,text=True).strip()=='6f3fd257cdcf978a4d26e7d6e9eed9240037422b'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=a.examples,text=True).strip()=='8ebfdb8c37c30b3c8e312d32ba7b0967f01c0bec'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=a.sdk_core/'CMSIS',text=True).strip()=='ace291fb56654b2a62b4a80cbba8a75abb36aa18'
source=a.examples/'evkbmimxrt1170/driver_examples/semc/sdram/cm7';assert source.is_dir()
if a.output.exists():raise SystemExit('Use a new SDK project output directory')
shutil.copytree(source,a.output)
arm=a.output/'armgcc'
code=(source/'semc_sdram.c').read_text().split('int main(void)')[0]
code='\n'.join(l for l in code.splitlines() if not l.startswith('static void SEMC_SDRAM') and not l.startswith('uint32_t sdram_'))
code+='''
void apcg_board_sdram_init(void){
 APP_ConfigMPU();
 if(BOARD_InitSEMC()!=kStatus_Success){DbgConsole_Printf("SEMC initialization failed\\r\\n");for(;;){}}
}
int _write(int fd,char *data,int length){int i;(void)fd;for(i=0;i<length;i++)DbgConsole_Putchar((unsigned char)data[i]);return length;}
'''
if a.sdram_cache=='wbwa':
 old_rasr='ARM_MPU_RASR(0, ARM_MPU_AP_FULL, 0, 0, 1, 0, 0, ARM_MPU_REGION_SIZE_64MB)'
 old_note='Region 9 setting: Memory with Normal type, not shareable, outer/inner write through'
 assert code.count(old_rasr)==1,'SDRAM RASR line not found exactly once'
 assert code.count(old_note)==1,'SDRAM region comment not found exactly once'
 code=code.replace(old_rasr,'ARM_MPU_RASR(0, ARM_MPU_AP_FULL, 1, 0, 1, 1, 0, ARM_MPU_REGION_SIZE_64MB)')
 code=code.replace(old_note,'Region 9 setting: Memory with Normal type, not shareable, outer/inner write-back write-allocate (TEX=1, C=1, B=1)')
(a.output/'apcg_board_adapter.c').write_text(code)
pfile=arm/'CMakeLists.txt';text=pfile.read_text().replace('"${ProjDirPath}/../semc_sdram.c"','"${ProjDirPath}/../apcg_board_adapter.c"')
text=text.replace('include(${ProjDirPath}/flags.cmake)','set(SPECS "--specs=nosys.specs")\ninclude(${ProjDirPath}/flags.cmake)')
text+=f'''
set(APCG_VARIANT {a.variant})
set(APCG_GIT_COMMIT {a.git_commit})
'''
if a.opt:text+=f'set(APCG_OPT {a.opt})\n'
if a.profile:text+='set(APCG_PROFILE 1)\n'
if a.profile or a.sdram_cache!='wt':text+=f'set(APCG_SDRAM_CACHE {a.sdram_cache})\n'
if a.place=='onchip':text+='set(APCG_PLACE_ONCHIP 1)\n'
if a.itcm:text+='set(APCG_ITCM 1)\n'
if a.opt or a.profile:text+='set(APCG_MEM_WATERMARK 1)\n'
if a.cc_opt!='O2':text+=f'set(APCG_CC_OPT {a.cc_opt})\n'
if a.lto:text+='set(APCG_LTO ON)\n'
if a.fp_contract!='off':text+=f'set(APCG_FP_CONTRACT {a.fp_contract})\n'
heap='0x4000' if a.place=='onchip' else '0x10000'
text+='''
set(APCG_SDK_TARGET ${MCUX_SDK_PROJECT_NAME})
include("'''+str(ROOT/'firmware/mcu/sdk_sources.cmake')+'''")
target_link_options(${MCUX_SDK_PROJECT_NAME} PRIVATE -Wl,--defsym=__stack_size__=0x10000 -Wl,--defsym=__heap_size__=HEAPVAL)
'''
text=text.replace('HEAPVAL',heap)
if a.itcm and a.lto:
 # LTO merges the hot objects into ltrans partitions, so the EXCLUDE_FILE object-name rules of the --itcm link would no
 # longer match: the hot sources are compiled without LTO (-fno-lto, per file) and keep their object names
 hot=[ROOT/h for h in HOT]
 text+='\nset_source_files_properties('+' '.join('"%s"'%h for h in hot)+' PROPERTIES COMPILE_OPTIONS -fno-lto)\n'
pfile.write_text(text)
link=arm/'MIMXRT1176xxxxx_cm7_flexspi_nor.ld';text=link.read_text()
text=text.replace('MEMORY\n{','MEMORY\n{\n  BOARD_SDRAM (RW) : ORIGIN = 0x80000000, LENGTH = 0x04000000')
section=(ROOT/'firmware/mcu/sdram.ld.inc').read_text()
if a.place=='onchip': section+=(ROOT/'firmware/mcu/onchip.ld.inc').read_text()
text=text.replace('SECTIONS\n{','SECTIONS\n{\n'+section)
if a.itcm:
 # link order: CMSIS (third_party) objects first, then the src objects, each in firmware/mcu/itcm_hot_sources.txt order
 itcm=[Path(h).name+'.obj' for h in HOT if h.startswith('third_party/')]+[Path(h).name+'.obj' for h in HOT if not h.startswith('third_party/')]
 ex='EXCLUDE_FILE('+' '.join('*'+f for f in itcm)+')'
 assert text.count('*(.text*)')==1 and text.count('*(.text)')==1 and text.count('*(CodeQuickAccess)')==1
 text=text.replace('*(.text*)','*(%s .text*)'%ex).replace('*(.text)','*(%s .text)'%ex)
 text=text.replace('*(CodeQuickAccess)','*(CodeQuickAccess)\n    '+' '.join('*%s(.text*)'%f for f in itcm)+'  /* --itcm: hot objects (EXCLUDE_FILE in .text) */')
link.write_text(text)
record={'sdk_core_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=a.sdk_core,text=True).strip(),'examples_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=a.examples,text=True).strip(),'sdk_example':'evkbmimxrt1170/driver_examples/semc/sdram/cm7','SDRAM_reference_only':{'origin':'0x80000000','length':'0x04000000'},'rev_C4_hardware_compatibility':'未確認','stack_reservation_bytes':65536,'heap_reservation_bytes':int(heap,0),'variant':a.variant,'git_commit':a.git_commit,'profile':a.profile,'sdram_cache':a.sdram_cache}
if a.opt:record['opt']=a.opt
if a.place!='sdram':record['place']=a.place
if a.itcm:record['itcm']=True
if a.itcm and a.lto:record['itcm_lto_hot_objects']='compiled with -fno-lto (per file) so the --itcm object-name placement still applies'
if a.cc_opt!='O2':record['cc_opt']=a.cc_opt
if a.lto:record['lto']=True
if a.fp_contract!='off':record['fp_contract']=a.fp_contract
(a.output/'preparation.json').write_text(json.dumps(record,indent=2)+'\n')
print(arm)
