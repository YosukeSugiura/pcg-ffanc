#ifndef APCG_ABS_VECTORS_H
#define APCG_ABS_VECTORS_H
#include <stddef.h>
/* Recorded open-loop inputs (tools/mcu/export_abs_firmware.py): per hop 128 xf then 128 dhat float64 values. */
typedef struct { const char *name; const double *data; size_t hops; } apcg_abs_input;
extern const apcg_abs_input apcg_abs_inputs[];
extern const size_t apcg_abs_input_count;
#endif
