#ifndef APCG_PLATFORM_H
#define APCG_PLATFORM_H
#include <stdint.h>
void apcg_board_init(void);
uint32_t apcg_core_clock_hz(void);
uint64_t apcg_clock(void);
const char *apcg_clock_unit(void);
const char *apcg_board_name(void);
/* MCU only: SCB->CCR instruction/data cache enable bits (bit 1: I-cache, bit 0: D-cache). */
unsigned apcg_cache_bits(void);
#endif
