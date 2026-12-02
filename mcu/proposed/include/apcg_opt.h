#ifndef APCG_OPT_H
#define APCG_OPT_H
/* Optimisation switches of the ABS MCU code. This header is the one place that lists them.
 *
 * APCG_OPT (the level, default 0):
 *   0  original code. The default MCU build (HEX edcb62e3...) and the level-0 object code are kept identical.
 *   1  changes with bit-identical floating-point results to level 0 (host and MCU).
 *   2  mathematically equivalent, not bit-identical: each item below has its own switch. Its default is on at
 *      level 2; -DAPCG_OPT_<ITEM>=0 or 1 overrides it (e.g. -DAPCG_OPT_CHI2=1 with APCG_OPT=0).
 *   3  level 2 with the ABS memory sharing (APCG_OPT_MEMSHARE, bit-identical to level 2; requires APCG_OPT_RFFT).
 *
 * Items (default = on at APCG_OPT >= 2):
 *   APCG_OPT_RFFT      real FFTs (CMSIS-DSP f64) for transforms of real signals (apcg_operator.c, apcg_stats.c, apcg_range_stats.c, apcg_sandwich.c).
 *   APCG_OPT_WINREUSE  window statistics of the feature builder reused from apcg_abs_update (apcg_abs.c, apcg_detect_features.c).
 *   APCG_OPT_EVSHARE   spectrum and edges of the pooled operator shared by its solves (apcg_abs.c, apcg_operator.c).
 *   APCG_OPT_EVSHARE_EVENT  the same for the event path (apcg_event_abs.c); on at level 3 (apcg_evshare_event.h).
 *   APCG_OPT_FEATCONV  residual, autocorrelation and correlation sums by FFT convolution (apcg_detect_features.c and its tail include).
 *   APCG_OPT_CHI2     chi-square quantile by safeguarded Newton iteration (apcg_screen.c).
 *   APCG_OPT_LOOPS    reciprocal preconditioner, fused PCG loops, fewer memsets (apcg_operator.c, apcg_pcg.c, apcg_sandwich.c).
 *   APCG_OPT_MEMSHARE ABS state: per-phase scratch shared in one arena, lean controller (level 3 only; MEMSHARE.md).
 *
 * Placement (not a level, MCU builds only): APCG_PLACE_ONCHIP (apcg_place.h), needs level 3.
 * Placement of hot objects in ITCM (--itcm, tools/mcu/prepare_sdk.py) is a link-time choice, not a macro.
 *
 * Minimal headers: apcg_memshare.h (APCG_OPT_MEMSHARE) and apcg_evshare_event.h (APCG_OPT_EVSHARE_EVENT) are headers
 * of their own. A file that includes only them sees its switch and no other, so the level 0..2 code of the other files
 * does not change when a level-3 switch is added. Files that test several switches include this header.
 *
 * Levels 4 and above do not exist (the level-4 item C2 was abandoned; see results/c_abs/mcu_opt/OPT4_CHECK.md). */
#ifndef APCG_OPT
#define APCG_OPT 0
#endif
#ifndef APCG_OPT_RFFT
#define APCG_OPT_RFFT (APCG_OPT >= 2)      /* real FFTs (CMSIS-DSP f64) for transforms of real signals */
#endif
#ifndef APCG_OPT_WINREUSE
#define APCG_OPT_WINREUSE (APCG_OPT >= 2)  /* window statistics of the feature builder reused from apcg_abs_update */
#endif
#ifndef APCG_OPT_EVSHARE
#define APCG_OPT_EVSHARE (APCG_OPT >= 2)   /* spectrum and edges of one event operator shared by its solves */
#endif
#ifndef APCG_OPT_FEATCONV
#define APCG_OPT_FEATCONV (APCG_OPT >= 2)  /* residual, autocorrelation and correlation sums by FFT convolution */
#endif
#ifndef APCG_OPT_CHI2
#define APCG_OPT_CHI2 (APCG_OPT >= 2)      /* chi-square quantile by safeguarded Newton iteration */
#endif
#ifndef APCG_OPT_LOOPS
#define APCG_OPT_LOOPS (APCG_OPT >= 2)     /* reciprocal preconditioner, fused PCG loops, fewer memsets */
#endif
#include "apcg_memshare.h"
#if APCG_OPT_MEMSHARE && !APCG_OPT_RFFT
#error "APCG_OPT_MEMSHARE requires APCG_OPT_RFFT"
#endif
#endif
