#include "apcg_rfft.h"
#include "apcg_prof.h"
#include "apcg_place.h"
#include <math.h>
#include <string.h>
#include "dsp/transform_functions.h"
#include "arm_common_tables.h"

/* CMSIS-DSP (third_party/cmsis_dsp, see its README.md) supplies arm_rfft_fast_f64 for real lengths 32..4096.
 * Its packed output (pOut) holds n doubles: pOut[0] = DC, pOut[1] = Nyquist (both real), then bins 1..n/2-1
 * as interleaved complex. The 8192 real length has no CMSIS instance: it is computed as a complex FFT of
 * length 4096 on the even/odd packed samples, followed by the standard split with exact twiddles. */
enum { APCG_RFFT_MIN = 32, APCG_RFFT_MAX = 8192, APCG_RFFT_CMSIS_MAX = 4096, APCG_RFFT_HALF_MAX = 4096 };

#ifdef APCG_MCU
/* MCU, default placement: the RFFT transform buffers are in SDRAM (.apcg_sdram); DTCM is too small for them with the
 * profiling tables. With APCG_PLACE_ONCHIP see the definitions below. */
#define APCG_RFFT_BUF __attribute__((section(".apcg_sdram"),aligned(32)))
#else
#define APCG_RFFT_BUF
#endif
/* APCG_PLACE_ONCHIP: the packed transform buffer in OCRAM, the split twiddles in DTCM (both computed or overwritten before use) */
#if APCG_PLACE_ONCHIP
#define APCG_RFFT_TW_BUF APCG_DTCM_DATA
#define APCG_RFFT_WORK_BUF APCG_OCRAM_DATA
#else
#define APCG_RFFT_TW_BUF APCG_RFFT_BUF
#define APCG_RFFT_WORK_BUF APCG_RFFT_BUF
#endif
static arm_rfft_fast_instance_f64 rfft_inst[APCG_RFFT_CMSIS_MAX / 16 + 1];   /* index: n/16 for n = 32..4096 */
static arm_cfft_instance_f64 cfft_split;                                     /* length 4096, for n = 8192 */
static APCG_RFFT_TW_BUF double split_tw[APCG_RFFT_HALF_MAX + 1][2];                           /* exp(-2*pi*i*k/8192), k = 0..4096 */
static APCG_RFFT_WORK_BUF double work[APCG_RFFT_MAX + 2];                                       /* packed transform buffer */
static int rfft_ready;
static int rfft_init_rc;                                                                       /* 0 or -1 (a CMSIS init failed) */
static int rfft_size_ok[APCG_RFFT_CMSIS_MAX / 16 + 1];                                         /* 1 if arm_rfft_fast_init_f64 succeeded */

static int rfft64_impl(const double *x, double *X, size_t n);
static int irfft64_impl(const double *X, double *x, size_t n);
/* Profiling wrappers (APCG_PROFILE only; without it the macros vanish): time per real transform and the length sum */
int apcg_rfft64(const double *x, double *X, size_t n) {
    uint32_t t = APCG_PROF_NOW(); int rc = rfft64_impl(x, X, n);
    APCG_PROF_ADD(APCG_P_RFFT, t);
    if (rc == 0) APCG_PROF_COUNT(APCG_P_FFT_LEN, n);
    return rc;
}
int apcg_irfft64(const double *X, double *x, size_t n) {
    uint32_t t = APCG_PROF_NOW(); int rc = irfft64_impl(X, x, n);
    APCG_PROF_ADD(APCG_P_RFFT, t);
    if (rc == 0) APCG_PROF_COUNT(APCG_P_FFT_LEN, n);
    return rc;
}

static int valid_length(size_t n) {
    return n >= APCG_RFFT_MIN && n <= APCG_RFFT_MAX && (n & (n - 1)) == 0;
}

/* Returns 0, or -1 if the CMSIS instance of any length failed to initialise (those lengths then return -1 from
 * apcg_rfft64 and apcg_irfft64; apcg_abs_init checks this). Repeated calls return the same status. */
int apcg_rfft_init(void) {
    const double pi = 3.141592653589793238462643383279502884;
    size_t n, k;
    if (rfft_ready) return rfft_init_rc;
    rfft_init_rc = 0;
    for (n = APCG_RFFT_MIN; n <= APCG_RFFT_CMSIS_MAX; n <<= 1) {
        rfft_size_ok[n / 16] = arm_rfft_fast_init_f64(&rfft_inst[n / 16], (uint16_t)n) == ARM_MATH_SUCCESS;
        if (!rfft_size_ok[n / 16]) rfft_init_rc = -1;
    }
    /* 8192: complex FFT of 4096 points with the same tables as arm_rfft_fast_init_4096_f64 */
    cfft_split.fftLen = 4096U;
    cfft_split.bitRevLength = ARMBITREVINDEXTABLEF64_4096_TABLE_LENGTH;
    cfft_split.pBitRevTable = (uint16_t *)armBitRevIndexTableF64_4096;
    cfft_split.pTwiddle = (float64_t *)twiddleCoefF64_4096;
    for (k = 0; k <= APCG_RFFT_HALF_MAX; ++k) {
        const double angle = -2.0 * pi * (double)k / (double)APCG_RFFT_MAX;
        split_tw[k][0] = cos(angle);
        split_tw[k][1] = sin(angle);
    }
    rfft_ready = 1;
    return rfft_init_rc;
}

/* lengths 32..4096 need their CMSIS instance; 8192 uses the complex FFT tables only */
static int size_ok(size_t n) {
    return n == APCG_RFFT_MAX || rfft_size_ok[n / 16];
}

static int rfft64_impl(const double *x, double *X, size_t n) {
    size_t k, h;
    if (!x || !X || !valid_length(n)) return -1;
    apcg_rfft_init();
    if (!size_ok(n)) return -1;
    memcpy(work, x, n * sizeof(double));
    if (n == APCG_RFFT_MAX) {
        /* z[m] = x[2m] + i x[2m+1] is the interleaved work buffer itself */
        h = n / 2;
        arm_cfft_f64(&cfft_split, work, 0, 1);
        for (k = 0; k <= h; ++k) {
            const size_t a = k % h, b = (h - k) % h;
            const double zar = work[2*a], zai = work[2*a+1];
            const double zbr = work[2*b], zbi = -work[2*b+1];      /* conj(Z[h-k]) */
            /* E = (Z[k] + conj(Z[h-k]))/2, O = (Z[k] - conj(Z[h-k]))/(2i) */
            const double er = 0.5 * (zar + zbr), ei = 0.5 * (zai + zbi);
            const double orr = 0.5 * (zai - zbi), oi = -0.5 * (zar - zbr);
            const double wr = split_tw[k][0], wi = split_tw[k][1];
            X[2*k]   = er + (wr*orr - wi*oi);
            X[2*k+1] = ei + (wr*oi + wi*orr);
        }
        X[1] = 0.0;          /* DC and Nyquist bins are real */
        X[n+1] = 0.0;
        return 0;
    }
    arm_rfft_fast_f64(&rfft_inst[n / 16], work, X, 0);
    /* packed (DC, Nyquist, bins 1..n/2-1) -> n/2+1 pairs: move Nyquist to bin n/2 */
    {
        const double nyquist = X[1];
        X[1] = 0.0;
        X[n] = nyquist;
        X[n+1] = 0.0;
    }
    return 0;
}

static int irfft64_impl(const double *X, double *x, size_t n) {
    size_t k, h;
    if (!X || !x || !valid_length(n)) return -1;
    apcg_rfft_init();
    if (!size_ok(n)) return -1;
    if (n == APCG_RFFT_MAX) {
        h = n / 2;
        for (k = 0; k < h; ++k) {
            /* A = X[k], B = conj(X[h-k]); E = (A+B)/2, O = (A-B) conj(W^k)/2; Z[k] = E + i O */
            const double ar = X[2*k], ai = X[2*k+1];
            const double br = X[2*(h-k)], bi = -X[2*(h-k)+1];
            const double er = 0.5 * (ar + br), ei = 0.5 * (ai + bi);
            const double dr = 0.5 * (ar - br), di = 0.5 * (ai - bi);
            const double wr = split_tw[k][0], wi = -split_tw[k][1];  /* conj(W^k) */
            const double or_ = dr*wr - di*wi, oi = dr*wi + di*wr;
            work[2*k]   = er - oi;   /* Re(E + i O) = Re E - Im O */
            work[2*k+1] = ei + or_;  /* Im(E + i O) = Im E + Re O */
        }
        arm_cfft_f64(&cfft_split, work, 1, 1);
        memcpy(x, work, n * sizeof(double));
        return 0;
    }
    /* CMSIS packed input: DC, Nyquist, then bins 1..n/2-1 */
    work[0] = X[0];
    work[1] = X[n];
    memcpy(work + 2, X + 2, (n - 2) * sizeof(double));
    arm_rfft_fast_f64(&rfft_inst[n / 16], work, x, 1);
    return 0;
}
