#include "apcg_fft.h"
#include <math.h>
#include <stddef.h>

/* Stage-local banks: stage len uses exactly its original angle expression.
 * All transform sizes share identical stage prefixes; no 8192-root decimation.
 * Initialize once, on one thread, before running any processing threads. */
#ifdef APCG_MCU
#define TABLE_MEMORY __attribute__((section(".apcg_sdram"),aligned(32)))
#else
#define TABLE_MEMORY
#endif
#include "apcg_place.h"
/* APCG_PLACE_ONCHIP (tools/mcu/prepare_sdk.py --place onchip, FD build): both tables in OCRAM (.apcg_ocram, 278 KB of
 * 512 KB); the table values and the arithmetic do not change, only the section. Without the macro: SDRAM as before. */
#if APCG_PLACE_ONCHIP
#define TWIDDLE_MEMORY APCG_OCRAM_DATA
#define ROTATION_MEMORY APCG_OCRAM_DATA
#else
#define TWIDDLE_MEMORY TABLE_MEMORY
#define ROTATION_MEMORY TABLE_MEMORY
#endif
static TWIDDLE_MEMORY double twiddle[2][8191][2];
static ROTATION_MEMORY double rotation[1024][2];
static int tables_ready;

void apcg_fft_init(void) {
    const double pi = 3.141592653589793238462643383279502884;
    size_t len, j; int inverse;
    if (tables_ready) return;
    for (inverse=0; inverse<=1; ++inverse) {
        for (len=2; len<=8192; len<<=1) {
            const double angle = (inverse ? 2.0 : -2.0) * pi / (double)len;
            for (j=0; j<(len>>1); ++j) {
                twiddle[inverse][(len>>1)-1+j][0]=cos(angle * (double)j);
                twiddle[inverse][(len>>1)-1+j][1]=sin(angle * (double)j);
            }
        }
    }
    for (j=0; j<1024; ++j) {
        double angle=-2*pi*(double)j*511/1024;
        rotation[j][0]=cos(angle); rotation[j][1]=sin(angle);
    }
    tables_ready=1;
}
size_t apcg_fft_table_bytes(void) {
    return sizeof(twiddle)+sizeof(rotation)+sizeof(tables_ready);
}
const double *apcg_fft_rotation_1024(void) {
    apcg_fft_init(); return &rotation[0][0];
}

int apcg_fft64(double *a, size_t n, int inverse) {
    size_t i, j, len;
    if (!a || n < 2 || n > 8192 || (n & (n - 1)) || (inverse != 0 && inverse != 1)) return -1;
    apcg_fft_init();
    for (i = 1, j = 0; i < n; ++i) {
        size_t bit = n >> 1;
        while (j & bit) { j ^= bit; bit >>= 1; }
        j ^= bit;
        if (i < j) {
            double t = a[2*i]; a[2*i] = a[2*j]; a[2*j] = t;
            t = a[2*i+1]; a[2*i+1] = a[2*j+1]; a[2*j+1] = t;
        }
    }
    for (len = 2; len <= n; len <<= 1) {
        const size_t half = len >> 1;
        for (j = 0; j < half; ++j) {
            const double wr = twiddle[inverse][half-1+j][0], wi = twiddle[inverse][half-1+j][1];
            for (i = j; i < n; i += len) {
                const size_t k = i + half;
                const double tr = wr*a[2*k] - wi*a[2*k+1];
                const double ti = wr*a[2*k+1] + wi*a[2*k];
                const double ur = a[2*i], ui = a[2*i+1];
                a[2*i] = ur + tr; a[2*i+1] = ui + ti;
                a[2*k] = ur - tr; a[2*k+1] = ui - ti;
            }
        }
        if (len == n) break;
    }
    if (inverse) for (i = 0; i < 2*n; ++i) a[i] /= (double)n;
    return 0;
}
