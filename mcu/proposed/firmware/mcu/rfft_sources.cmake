# Real FFT of the level-2 ABS build (APCG_OPT_RFFT): apcg_rfft.c and the vendored CMSIS-DSP f64 FFT subset
# (third_party/cmsis_dsp, see its README.md). Included by CMakeLists.txt (host) and sdk_sources.cmake (MCU).
# These files are added only when APCG_RFFT_BUILD is ON, so the level-0/1 builds do not contain them.
set(APCG_CMSIS_DIR "${APCG_ROOT}/third_party/cmsis_dsp")
set(APCG_RFFT_SOURCES
 "${APCG_ROOT}/src/apcg_rfft.c"
 "${APCG_CMSIS_DIR}/Source/TransformFunctions/arm_cfft_f64.c"
 "${APCG_CMSIS_DIR}/Source/TransformFunctions/arm_bitreversal2.c"
 "${APCG_CMSIS_DIR}/Source/TransformFunctions/arm_rfft_fast_f64.c"
 "${APCG_CMSIS_DIR}/Source/TransformFunctions/arm_rfft_fast_init_f64.c"
 "${APCG_CMSIS_DIR}/Source/CommonTables/arm_common_tables_f64.c")
set(APCG_RFFT_INCLUDE_DIRS "${APCG_CMSIS_DIR}/Include" "${APCG_CMSIS_DIR}/PrivateInclude" "${APCG_CMSIS_DIR}/config")
