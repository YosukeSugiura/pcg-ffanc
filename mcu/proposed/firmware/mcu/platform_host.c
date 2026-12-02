#define _POSIX_C_SOURCE 200809L
#include "platform.h"
#include <time.h>
void apcg_board_init(void){}
uint64_t apcg_clock(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;}
const char *apcg_clock_unit(void){return "host_nanoseconds_NOT_MCU_cycles";}

uint32_t apcg_core_clock_hz(void){return 0;}
const char *apcg_board_name(void){return "host";}
unsigned apcg_cache_bits(void){return 0;}
