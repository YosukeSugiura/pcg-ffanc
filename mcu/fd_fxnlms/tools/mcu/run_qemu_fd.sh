#!/bin/bash
# FD-FxNLMS replay (firmware/mcu/fd_mcu_replay.c) on qemu mps2-an500 (Cortex-M7), same compile flags as the board build.
# Default: -O2 -fno-fast-math -ffp-contract=off -fno-lto (as before). Options mirror prepare_sdk.py --variant fd:
#   --cc-opt O3     -O3 for all APCG sources (the board opt3 build uses O3)
#   --lto           -flto for all sources, the hot files (src/fd_fxnlms.c, src/apcg_fft.c) with -fno-lto, link -flto -<cc-opt>
#   --place onchip  -DAPCG_PLACE_ONCHIP=1 (section attributes only; qemu.ld has the on-chip sections)
# Cycle counts are not meaningful on qemu.
# usage: run_qemu_fd.sh <out_dir> [--cc-opt O2|O3] [--lto] [--place sdram|onchip]
#        writes <out_dir>/replay.elf, <out_dir>/replay.jsonl (JSON lines taken from the qemu stderr stream)
set -euo pipefail
OUT=$1; shift
CC_OPT=O2; LTO=0; PLACE=sdram
while [ $# -gt 0 ]; do
  case "$1" in
    --cc-opt) CC_OPT=$2; shift 2 ;;
    --lto) LTO=1; shift ;;
    --place) PLACE=$2; shift 2 ;;
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac
done
R=$(cd "$(dirname "$0")/../.." && pwd)
TC=${ARMGCC_DIR:-$HOME/mcu_sdk/xpack-arm-none-eabi-gcc-14.2.1-1.1}/bin
CM=${MCU_CMSIS_CORE:-$HOME/mcu_sdk/core/CMSIS/Core/Include}
mkdir -p "$OUT/obj"
if [ "$LTO" = 1 ]; then LTO_C=-flto; LTO_L="-flto -$CC_OPT"; else LTO_C=-fno-lto; LTO_L=-fno-lto; fi
FLAGS=(-mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard -"$CC_OPT" -fno-fast-math -ffp-contract=off "$LTO_C")
FLAGS_TEXT="${FLAGS[*]}"
DEFS=(-DAPCG_BUILD_TYPE='"qemu_mps2_an500"' -DAPCG_GIT_COMMIT="\"$(git -C "$R" rev-parse --short HEAD)\""
      -DAPCG_BUILD_FLAGS="\"$FLAGS_TEXT\""
      -DAPCG_PLATFORM_NO_SYSTICK=1)
if [ "$PLACE" = onchip ]; then DEFS+=(-DAPCG_PLACE_ONCHIP=1); fi
INC=(-I"$R/firmware/mcu" -I"$R/firmware/mcu/generated_abs" -I"$R/firmware/mcu/qemu" -I"$R/include" -I"$CM")
CC=("$TC/arm-none-eabi-gcc" "${FLAGS[@]}" "${DEFS[@]}" "${INC[@]}" -std=gnu99 -fno-common -ffunction-sections -fdata-sections)
"${CC[@]}" -c "$R/firmware/mcu/fd_mcu_replay.c" -o "$OUT/obj/replay.o"
"${CC[@]}" -c "$R/firmware/mcu/qemu/platform_qemu.c" -o "$OUT/obj/platform.o"
"${CC[@]}" -c "$R/firmware/mcu/generated_abs/abs_vectors.c" -o "$OUT/obj/vectors.o"
i=0; OBJS=()
for n in fd_fxnlms.c apcg_fft.c; do
  i=$((i+1))
  # hot files: -fno-lto when LTO is on (the same rule as prepare_sdk.py --itcm --lto)
  if [ "$LTO" = 1 ]; then HOTOPT=(-fno-lto); else HOTOPT=(); fi
  "${CC[@]}" "${HOTOPT[@]}" -c "$R/src/$n" -o "$OUT/obj/lib_$i.o"; OBJS+=("$OUT/obj/lib_$i.o")
done
"$TC/arm-none-eabi-gcc" "${FLAGS[@]}" $LTO_L -specs=nosys.specs -nostartfiles -T "$R/firmware/mcu/qemu/qemu.ld" \
  -Wl,--gc-sections -Wl,-Map="$OUT/replay.map" "$OUT/obj/replay.o" "$OUT/obj/platform.o" "$OUT/obj/vectors.o" \
  "${OBJS[@]}" -o "$OUT/replay.elf" -lm
timeout 1500 qemu-system-arm -M mps2-an500 -cpu cortex-m7 -nographic -semihosting-config enable=on,target=native \
  -kernel "$OUT/replay.elf" > "$OUT/qemu.out" 2> "$OUT/qemu.err" || true
# semihosting stdout arrives on the qemu stderr stream here: keep the JSON lines
grep "^{" "$OUT/qemu.err" > "$OUT/replay.jsonl" || true
tail -1 "$OUT/replay.jsonl"
