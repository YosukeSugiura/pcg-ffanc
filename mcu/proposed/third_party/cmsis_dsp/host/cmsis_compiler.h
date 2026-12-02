/* Host (x86, GCC) stand-in for the CMSIS-Core compiler header. Used only by the host build of the vendored
 * CMSIS-DSP f64 FFT; the MCU build uses the CMSIS-Core header of the SDK. Macro names follow CMSIS-Core. */
#ifndef CMSIS_COMPILER_H
#define CMSIS_COMPILER_H
#include <stdint.h>
static inline uint32_t __CLZ(uint32_t v) { return v ? (uint32_t)__builtin_clz(v) : 32u; }
static inline int32_t __SSAT(int32_t x, uint32_t sat) {
    const int64_t hi = ((int64_t)1 << (sat - 1)) - 1, lo = -hi - 1;
    return (int32_t)(x > hi ? hi : (x < lo ? lo : x));
}
#define __STATIC_INLINE static inline
#define __STATIC_FORCEINLINE static inline __attribute__((always_inline))
#define __ALIGNED(x) __attribute__((aligned(x)))
#define __PACKED __attribute__((packed, aligned(1)))
#define __WEAK __attribute__((weak))
#define __USED __attribute__((used))
#define __RESTRICT __restrict
#define __INLINE inline
#define __NO_RETURN __attribute__((noreturn))
#define __UNALIGNED_UINT32(x) (*((uint32_t *)(x)))
#define __UNALIGNED_UINT16_WRITE(addr, val) (void)((*((uint16_t *)(addr))) = (val))
#define __UNALIGNED_UINT32_WRITE(addr, val) (void)((*((uint32_t *)(addr))) = (val))
#endif
