# CMSIS-DSP (vendored subset)

- Upstream: https://github.com/ARM-software/CMSIS-DSP
- Release tag: v1.18.0 (commit 4b6f26593e9d3b24a9bc93b3646a3a859238eae2)
- License: Apache-2.0 (LICENSE in this directory, copied unchanged from upstream)

## Files

Used (compiled into the ABS firmware and the host replay):

- Source/TransformFunctions/arm_cfft_f64.c (unchanged): complex FFT of length 16..4096, double precision
- Source/TransformFunctions/arm_bitreversal2.c (unchanged): bit-reversal permutation for the complex FFT
- Source/TransformFunctions/arm_rfft_fast_f64.c (unchanged): real FFT of length 32..8192 via the complex FFT of half length
- Source/TransformFunctions/arm_rfft_fast_init_f64.c (unchanged): instance initialisation (uses the tables below)
- Source/CommonTables/arm_common_tables_f64.c: the 26 double-precision table arrays (CFFT and RFFT twiddles and bit-reversal
  tables for lengths 16..4096) extracted unchanged from upstream Source/CommonTables/arm_common_tables.c
- Include/: upstream Include/ tree (headers only; complete, so that the include closure of the files above is satisfied)
- PrivateInclude/arm_compiler_specific.h (unchanged)

Not vendored: the other transform, table and f32/q31/q15 sources of CMSIS-DSP.

Local additions (not upstream):

- config/arm_dsp_config.h: copy of upstream Testing/arm_dsp_config.h (only cache-size macros; upstream build
  generates the same file).
- host/cmsis_compiler.h: stand-in for CMSIS-Core cmsis_compiler.h for the x86 host build only. On the MCU, the
  CMSIS-Core header of the SDK is used instead.

The vendored .c files are compiled with -std=c11 -Wall -Wextra -Werror on the host (gcc).
