"""Prepare a standalone copy of the pinned NXP SEMC CM7 example for J8.

Does not edit SDK files. The generated project is only a buildable reference;
Rev.C4 memory timing, switches, wiring and execution remain a board review.
"""
import argparse,json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sdk-core',type=Path,required=True);p.add_argument('--examples',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
p.add_argument('--variant',choices=('full','abs','fd'),default='full',help='full: old A-PCG replay (default); abs: proposed method replay; fd: plain FD-FxNLMS replay')
p.add_argument('--git-commit',default='unknown',help='source commit recorded in the abs firmware header')
# options below apply to --variant fd only; the defaults give the build recorded in results/c_fd/firmware/build_record.json
p.add_argument('--cc-opt',choices=('O2','O3'),default='O2',help='fd: optimisation level of the APCG sources (default O2; the SDK flags -Os come earlier, the last -O wins)')
p.add_argument('--lto',action='store_true',help='fd: link-time optimisation (-flto, link -flto -<cc-opt>); with --itcm the hot files are compiled with -fno-lto')
p.add_argument('--sdram-cache',choices=('wt','wbwa'),default='wt',help='fd: SDRAM MPU region wt (SDK default) or wbwa write-back write-allocate (TEX=1, C=1, B=1)')
p.add_argument('--place',choices=('sdram','onchip'),default='sdram',help='fd: onchip = FD state in DTCM (.apcg_dtcm), FFT twiddle and rotation tables in OCRAM (.apcg_ocram); sdram (default) = all in SDRAM')
p.add_argument('--itcm',action='store_true',help='fd: src/fd_fxnlms.c and src/apcg_fft.c linked into ITCM (.ram_function, copied by startup)')
a=p.parse_args()
if a.variant!='fd' and (a.cc_opt!='O2' or a.lto or a.sdram_cache!='wt' or a.place!='sdram' or a.itcm):
    raise SystemExit('--cc-opt, --lto, --sdram-cache, --place and --itcm are for --variant fd only')
# hot FD sources (fd variant only), relative to the repository root
FD_HOT=[l.strip() for l in (ROOT/'firmware/mcu/itcm_hot_sources_fd.txt').read_text().splitlines() if l.strip() and not l.startswith('#')]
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
if a.variant=='fd':
 if a.cc_opt!='O2':text+=f'set(APCG_CC_OPT {a.cc_opt})\n'
 if a.lto:text+='set(APCG_LTO ON)\n'
 if a.sdram_cache!='wt':text+=f'set(APCG_SDRAM_CACHE {a.sdram_cache})\n'
 if a.place=='onchip':text+='set(APCG_PLACE_ONCHIP 1)\n'
 if a.itcm:text+='set(APCG_ITCM 1)\n'
text+='''
set(APCG_SDK_TARGET ${MCUX_SDK_PROJECT_NAME})
include("'''+str(ROOT/'firmware/mcu/sdk_sources.cmake')+'''")
target_link_options(${MCUX_SDK_PROJECT_NAME} PRIVATE -Wl,--defsym=__stack_size__=0x10000 -Wl,--defsym=__heap_size__=0x10000)
'''
if a.variant=='fd' and a.itcm and a.lto:
 # LTO merges the hot objects into ltrans partitions: the hot sources are compiled with -fno-lto (per file) so the
 # object-name rules of the --itcm link still match
 text+='\nset_source_files_properties('+' '.join('"%s"'%(ROOT/h) for h in FD_HOT)+' PROPERTIES COMPILE_OPTIONS -fno-lto)\n'
pfile.write_text(text)
link=arm/'MIMXRT1176xxxxx_cm7_flexspi_nor.ld';text=link.read_text()
text=text.replace('MEMORY\n{','MEMORY\n{\n  BOARD_SDRAM (RW) : ORIGIN = 0x80000000, LENGTH = 0x04000000')
section=(ROOT/'firmware/mcu/sdram.ld.inc').read_text()
if a.variant=='fd' and a.place=='onchip': section+=(ROOT/'firmware/mcu/onchip.ld.inc').read_text()
text=text.replace('SECTIONS\n{','SECTIONS\n{\n'+section)
if a.variant=='fd' and a.itcm:
 # the hot objects are excluded from .text and placed in .ram_function (ITCM, after CodeQuickAccess)
 itcm=[Path(h).name+'.obj' for h in FD_HOT]
 ex='EXCLUDE_FILE('+' '.join('*'+f for f in itcm)+')'
 assert text.count('*(.text*)')==1 and text.count('*(.text)')==1 and text.count('*(CodeQuickAccess)')==1
 text=text.replace('*(.text*)','*(%s .text*)'%ex).replace('*(.text)','*(%s .text)'%ex)
 text=text.replace('*(CodeQuickAccess)','*(CodeQuickAccess)\n    '+' '.join('*%s(.text*)'%f for f in itcm)+'  /* --itcm: hot objects (EXCLUDE_FILE in .text) */')
link.write_text(text)
record={'sdk_core_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=a.sdk_core,text=True).strip(),'examples_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=a.examples,text=True).strip(),'sdk_example':'evkbmimxrt1170/driver_examples/semc/sdram/cm7','SDRAM_reference_only':{'origin':'0x80000000','length':'0x04000000'},'rev_C4_hardware_compatibility':'未確認','stack_reservation_bytes':65536,'heap_reservation_bytes':65536,'variant':a.variant,'git_commit':a.git_commit}
if a.variant=='fd':
 record.update({'cc_opt':a.cc_opt,'lto':a.lto,'sdram_cache':a.sdram_cache,'place':a.place,'itcm':a.itcm,'hot_sources':FD_HOT if a.itcm else []})
 if a.itcm and a.lto:record['itcm_lto_hot_objects']='compiled with -fno-lto (per file) so the --itcm object-name placement still applies'
(a.output/'preparation.json').write_text(json.dumps(record,indent=2)+'\n')
print(arm)
