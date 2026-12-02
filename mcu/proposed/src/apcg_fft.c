#include "apcg_fft.h"
#include <math.h>
#include <stddef.h>
#include "apcg_prof.h"
#include "apcg_opt.h"

/* Stage-local banks: stage len uses exactly its original angle expression.
 * All transform sizes share identical stage prefixes; no 8192-root decimation.
 * Initialize once, on one thread, before running any processing threads. */
#ifdef APCG_MCU
#define TABLE_MEMORY __attribute__((section(".apcg_sdram"),aligned(32)))
#else
#define TABLE_MEMORY
#endif
#include "apcg_place.h"
/* APCG_PLACE_ONCHIP: the 16 KB rotation table in DTCM; the 262 KB twiddle table stays in SDRAM (does not fit on chip) */
#if APCG_PLACE_ONCHIP
#define ROTATION_MEMORY APCG_DTCM_DATA
#else
#define ROTATION_MEMORY TABLE_MEMORY
#endif
#if !APCG_OPT_MEMSHARE
static TABLE_MEMORY double twiddle[2][8191][2];
#endif
static ROTATION_MEMORY double rotation[1024][2];
static int tables_ready;

void apcg_fft_init(void) {
    const double pi = 3.141592653589793238462643383279502884;
    size_t j;
    if (tables_ready) return;
#if !APCG_OPT_MEMSHARE
    size_t len; int inverse;
    /* level 3 (APCG_OPT_MEMSHARE): the ABS path makes no complex transform (the real transforms of apcg_rfft.h), so the
     * 262 KB complex twiddle table is neither allocated nor filled; only the 16 KB rotation table is. */
    for (inverse=0; inverse<=1; ++inverse) {
        for (len=2; len<=8192; len<<=1) {
            const double angle = (inverse ? 2.0 : -2.0) * pi / (double)len;
            for (j=0; j<(len>>1); ++j) {
                twiddle[inverse][(len>>1)-1+j][0]=cos(angle * (double)j);
                twiddle[inverse][(len>>1)-1+j][1]=sin(angle * (double)j);
            }
        }
    }
#endif
    for (j=0; j<1024; ++j) {
        double angle=-2*pi*(double)j*511/1024;
        rotation[j][0]=cos(angle); rotation[j][1]=sin(angle);
    }
    tables_ready=1;
}
size_t apcg_fft_table_bytes(void) {
#if APCG_OPT_MEMSHARE
    return sizeof(rotation)+sizeof(tables_ready);
#else
    return sizeof(twiddle)+sizeof(rotation)+sizeof(tables_ready);
#endif
}
const double *apcg_fft_rotation_1024(void) {
    apcg_fft_init(); return &rotation[0][0];
}

int apcg_fft64(double *a, size_t n, int inverse) {
    uint32_t t_fft = APCG_PROF_NOW();
#if APCG_OPT_MEMSHARE
    /* no twiddle table at level 3: callers of the complex transform fail (-1); the ABS path uses apcg_rfft64 only */
    (void)a; (void)n; (void)inverse; APCG_PROF_ADD(APCG_P_FFT, t_fft); return -1;
#else
    size_t i, j, len;
    if (!a || n < 2 || n > 8192 || (n & (n - 1)) || (inverse != 0 && inverse != 1)) { APCG_PROF_ADD(APCG_P_FFT, t_fft); return -1; }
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
#if APCG_OPT >= 1
    /* Same butterflies (each pair is touched once per stage, so the order of blocks does not change any value);
     * the outer loop runs over blocks, so the data of one block is touched together. */
    for (len = 2; len <= n; len <<= 1) {
        const size_t half = len >> 1;
        for (i = 0; i < n; i += len) {
            for (j = 0; j < half; ++j) {
                const double wr = twiddle[inverse][half-1+j][0], wi = twiddle[inverse][half-1+j][1];
                const size_t p = i + j, k = p + half;
                const double tr = wr*a[2*k] - wi*a[2*k+1];
                const double ti = wr*a[2*k+1] + wi*a[2*k];
                const double ur = a[2*p], ui = a[2*p+1];
                a[2*p] = ur + tr; a[2*p+1] = ui + ti;
                a[2*k] = ur - tr; a[2*k+1] = ui - ti;
            }
        }
        if (len == n) break;
    }
    /* n is a power of two: 1.0/n is exact, so the product equals the quotient */
    if (inverse) { const double scale = 1.0/(double)n; for (i = 0; i < 2*n; ++i) a[i] *= scale; }
#else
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
#endif
    APCG_PROF_ADD(APCG_P_FFT, t_fft);
    APCG_PROF_COUNT(APCG_P_FFT_LEN, n);
    return 0;
#endif
}
