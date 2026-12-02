/* Build with the SDK's verified SDRAM/XIP CM7 board project; see RUN.md. */
#include "platform.h"
#include "fsl_device_registers.h"
#include "board.h"
#include "clock_config.h"
#include "pin_mux.h"
#include <string.h>
#if defined(APCG_PLACE_ONCHIP) && APCG_PLACE_ONCHIP
/* on-chip NOLOAD sections (onchip.ld.inc): cleared before use, OCRAM has ECC */
extern char __apcg_ocram_begin__[], __apcg_ocram_end__[], __apcg_dtcm_begin__[], __apcg_dtcm_end__[];
#endif
/* Implement using the board project's tested SEMC/MPU initialization and
 * UART retarget. Deliberately no guessed SDRAM timing or Rev.C4 wiring.
 * APCG_PLATFORM_NO_SYSTICK=1 (ABS replay): no SysTick interrupt; apcg_clock() is the raw 32-bit DWT CYCCNT and the
 * caller takes 32-bit differences (valid for intervals below 2^32 cycles). Otherwise SysTick 1 ms extends to 64 bit. */
extern void apcg_board_sdram_init(void);
#if !(defined(APCG_PLATFORM_NO_SYSTICK) && APCG_PLATFORM_NO_SYSTICK)
static volatile uint64_t epoch;
static volatile uint32_t previous;
void SysTick_Handler(void){uint32_t now=DWT->CYCCNT;epoch+=(uint32_t)(now-previous);previous=now;}
#endif
void apcg_board_init(void){
#if defined(APCG_PLACE_ONCHIP) && APCG_PLACE_ONCHIP
 memset(__apcg_ocram_begin__,0,(size_t)(__apcg_ocram_end__-__apcg_ocram_begin__));
 memset(__apcg_dtcm_begin__,0,(size_t)(__apcg_dtcm_end__-__apcg_dtcm_begin__));
#endif
 BOARD_ConfigMPU();BOARD_InitBootPins();BOARD_InitBootClocks();SystemCoreClockUpdate();
 BOARD_InitDebugConsole();apcg_board_sdram_init();
 CoreDebug->DEMCR|=CoreDebug_DEMCR_TRCENA_Msk;
 DWT->CYCCNT=0;DWT->CTRL|=DWT_CTRL_CYCCNTENA_Msk;
 __DSB();__ISB();
#if !(defined(APCG_PLATFORM_NO_SYSTICK) && APCG_PLATFORM_NO_SYSTICK)
 epoch=0;previous=0;
 if(SysTick_Config(SystemCoreClock/1000u)!=0u)for(;;){}
#endif
}
#if defined(APCG_PLATFORM_NO_SYSTICK) && APCG_PLATFORM_NO_SYSTICK
uint64_t apcg_clock(void){uint32_t v;__DSB();__ISB();v=DWT->CYCCNT;return v;}
const char *apcg_clock_unit(void){return "CM7_DWT_cycles_32bit_no_systick";}
#else
uint64_t apcg_clock(void){
 uint32_t mask=__get_PRIMASK();uint64_t value;
 __disable_irq();__DSB();__ISB();value=epoch+(uint32_t)(DWT->CYCCNT-previous);__set_PRIMASK(mask);
 return value;
}
const char *apcg_clock_unit(void){return "CM7_DWT_cycles_including_interrupts";}
#endif

uint32_t apcg_core_clock_hz(void){return SystemCoreClock;}
#ifdef BOARD_NAME
const char *apcg_board_name(void){return BOARD_NAME;}
#else
const char *apcg_board_name(void){return "unknown";}
#endif
#if defined(SCB_CCR_IC_Msk) && defined(SCB_CCR_DC_Msk)
unsigned apcg_cache_bits(void){return ((SCB->CCR&SCB_CCR_IC_Msk)?2u:0u)|((SCB->CCR&SCB_CCR_DC_Msk)?1u:0u);}
#else
unsigned apcg_cache_bits(void){return 0;}
#endif
