#!/bin/bash
# Build the MCU replay for qemu mps2-an500 (Cortex-M7) with the firmware's compiler and flags (APCG_MCU not defined),
# the same compile configuration as tools/mcu/prepare_sdk.py for the same options, then run it under qemu semihosting.
#
# usage: run_qemu_replay.sh [options] [<APCG_OPT 0|1|2|3>] <out_dir> [extra cflags...]
#   --opt N            APCG_OPT (prepare_sdk.py --opt); may replace the positional OPT
#   --profile          APCG_PROFILE=1 (prepare_sdk.py --profile)
#   --sdram-cache wt|wbwa   defines APCG_SDRAM_CACHE as prepare_sdk.py does (with --profile or wbwa); no effect on numerics
#   --place sdram|onchip    onchip: APCG_PLACE_ONCHIP=1 (needs --opt 3); same as QEMU_PLACE=onchip
#   --itcm             hot sources of firmware/mcu/itcm_hot_sources.txt (ITCM placement is not emulated on qemu)
#   --cc-opt O2|O3     (default O2)
#   --lto              -flto; with --itcm the hot sources are compiled with -fno-lto (as prepare_sdk.py)
#   --fp-contract off|fast  (default off)
# Stack and heap watermarks (APCG_MEM_WATERMARK) are set for --opt >= 1 or --profile, as in prepare_sdk.py.
# Environment: QEMU_DUMP_W=<absolute path> coefficient dump; QEMU_PLACE=onchip (same as --place onchip).
# Writes <out_dir>/replay.elf and <out_dir>/replay.map. Run with tools/mcu qrun (mcu_work/scripts/qrun.sh).
set -euo pipefail
CC_OPT=O2; LTO=0; FPC=off; OPT=""; PROFILE=0; SDC=wt; PLACE=""; ITCM=0
while [ $# -gt 0 ]; do
  case "$1" in
    --opt) OPT=$2; shift 2 ;;
    --profile) PROFILE=1; shift ;;
    --sdram-cache) SDC=$2; shift 2 ;;
    --place) PLACE=$2; shift 2 ;;
    --itcm) ITCM=1; shift ;;
    --cc-opt) CC_OPT=$2; shift 2 ;;
    --lto) LTO=1; shift ;;
    --fp-contract) FPC=$2; shift 2 ;;
    *) break ;;
  esac
done
case "$CC_OPT" in O2|O3) ;; *) echo "--cc-opt must be O2 or O3" >&2; exit 2 ;; esac
case "$FPC" in off|fast) ;; *) echo "--fp-contract must be off or fast" >&2; exit 2 ;; esac
case "$SDC" in wt|wbwa) ;; *) echo "--sdram-cache must be wt or wbwa" >&2; exit 2 ;; esac
if [ -z "$PLACE" ] && [ -n "${QEMU_PLACE:-}" ]; then PLACE=$QEMU_PLACE; fi
case "$PLACE" in ""|sdram) PLACE=sdram ;; onchip) ;; *) echo "--place must be sdram or onchip" >&2; exit 2 ;; esac
if [ -z "$OPT" ]; then OPT=$1; shift; fi
OUT=$1; shift
case "$OPT" in 0|1|2|3) ;; *) echo "APCG_OPT must be 0..3" >&2; exit 2 ;; esac
if [ "$PLACE" = onchip ] && [ "$OPT" != 3 ]; then echo "--place onchip requires --opt 3" >&2; exit 2; fi
if [ "$ITCM" = 1 ] && [ "$OPT" -lt 2 ]; then echo "--itcm requires --opt 2 or 3" >&2; exit 2; fi
if [ "$LTO" = 1 ]; then LTOF=-flto; else LTOF=-fno-lto; fi
R=$(cd "$(dirname "$0")/../.." && pwd)
TC=${ARMGCC_DIR:-$HOME/mcu_sdk/xpack-arm-none-eabi-gcc-14.2.1-1.1}/bin
CM=${MCU_CMSIS_CORE:-$HOME/mcu_sdk/core/CMSIS/Core/Include}
QEMU=${QEMU_BIN:-qemu-system-arm}
mkdir -p "$OUT/obj"
FLAGS=(-mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard -$CC_OPT -fno-fast-math -ffp-contract=$FPC $LTOF)
DEFS=(-DAPCG_OPT="$OPT" -DAPCG_BUILD_TYPE='"qemu_mps2_an500"' -DAPCG_GIT_COMMIT="\"$(git -C "$R" rev-parse --short HEAD)\""
      -DAPCG_BUILD_FLAGS="\"-mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard -$CC_OPT -fno-fast-math -ffp-contract=$FPC $LTOF\""
      -DAPCG_PLATFORM_NO_SYSTICK=1)
if [ "$PROFILE" = 1 ]; then DEFS+=(-DAPCG_PROFILE=1 -DAPCG_PROF_CLOCK_ZERO=1); fi
if [ "$PROFILE" = 1 ] || [ "$OPT" -ge 1 ]; then DEFS+=(-DAPCG_MEM_WATERMARK=1); fi   # as prepare_sdk.py
if [ "$PROFILE" = 1 ] || [ "$SDC" != wt ]; then DEFS+=(-DAPCG_SDRAM_CACHE="\"$SDC\""); fi
# QEMU_DUMP_W=<absolute path>: coefficient dump (512 float64 per frame) written by the replay through semihosting
if [ -n "${QEMU_DUMP_W:-}" ]; then DEFS+=(-DAPCG_QEMU_DUMP_PATH="\"$QEMU_DUMP_W\""); fi
if [ "$PLACE" = onchip ]; then DEFS+=(-DAPCG_PLACE_ONCHIP=1); fi
INC=(-I"$R/firmware/mcu" -I"$R/firmware/mcu/generated_abs" -I"$R/firmware/mcu/qemu" -I"$R/include" -I"$CM")
# hot sources (the same list as prepare_sdk.py): with --itcm --lto they are compiled with -fno-lto
HOT=()
if [ "$ITCM" = 1 ]; then
  while IFS= read -r h; do
    case "$h" in ''|\#*) ;; *) HOT+=("$R/$h") ;;
    esac
  done < "$R/firmware/mcu/itcm_hot_sources.txt"
fi
SRCS=()
while read -r n; do [ -n "$n" ] && SRCS+=("$R/src/$n"); done < "$R/firmware/mcu/abs_sources.txt"
if [ "$OPT" -ge 2 ]; then
  # level-2 real FFT: the sources of firmware/mcu/rfft_sources.cmake (vendored CMSIS-DSP f64 subset)
  CMS=$R/third_party/cmsis_dsp
  SRCS+=("$R/src/apcg_rfft.c" "$CMS/Source/TransformFunctions/arm_cfft_f64.c" "$CMS/Source/TransformFunctions/arm_bitreversal2.c"
         "$CMS/Source/TransformFunctions/arm_rfft_fast_f64.c" "$CMS/Source/TransformFunctions/arm_rfft_fast_init_f64.c"
         "$CMS/Source/CommonTables/arm_common_tables_f64.c")
  INC+=(-I"$CMS/Include" -I"$CMS/PrivateInclude" -I"$CMS/config")
fi
CC=("$TC/arm-none-eabi-gcc" "${FLAGS[@]}" "${DEFS[@]}" "${INC[@]}" -std=gnu99 -fno-common -ffunction-sections -fdata-sections "$@")
# per-file compile for a hot source: the later -fno-lto overrides -flto (as the CMake source property does)
is_hot() { local s=$1 h; for h in "${HOT[@]:-}"; do [ "$h" = "$s" ] && return 0; done; return 1; }
OBJS=()
"${CC[@]}" -c "$R/firmware/mcu/abs_mcu_replay.c" -o "$OUT/obj/replay.o"
"${CC[@]}" -c "$R/firmware/mcu/qemu/platform_qemu.c" -o "$OUT/obj/platform.o"
"${CC[@]}" -c "$R/firmware/mcu/generated_abs/abs_vectors.c" -o "$OUT/obj/vectors.o"
i=0
for s in "${SRCS[@]}"; do
  i=$((i+1))
  if [ "$ITCM" = 1 ] && [ "$LTO" = 1 ] && is_hot "$s"; then
    "${CC[@]}" -fno-lto -c "$s" -o "$OUT/obj/lib_$i.o"
  else
    "${CC[@]}" -c "$s" -o "$OUT/obj/lib_$i.o"
  fi
  OBJS+=("$OUT/obj/lib_$i.o")
done
"$TC/arm-none-eabi-gcc" "${FLAGS[@]}" -$CC_OPT -specs=nosys.specs -nostartfiles -T "$R/firmware/mcu/qemu/qemu.ld" \
  -Wl,--gc-sections -Wl,-Map="$OUT/replay.map" "$OUT/obj/replay.o" "$OUT/obj/platform.o" "$OUT/obj/vectors.o" \
  "${OBJS[@]}" -o "$OUT/replay.elf" -lm
"$TC/arm-none-eabi-size" "$OUT/replay.elf"
