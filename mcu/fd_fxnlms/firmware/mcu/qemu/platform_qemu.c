/* Cortex-M7 emulation (qemu-system-arm -M mps2-an500, semihosting stdout). Same replay source as the board;
 * no SDRAM/SEMC and no DWT in the emulator, so apcg_clock() is a dummy zero counter and the cycle fields are not
 * meaningful (use the instruction count plugin for timing). Startup code lives here too. */
#include "platform.h"
#include <stdlib.h>
#include <string.h>
#include <stddef.h>
#include <stdio.h>

extern int main(void);
extern unsigned long _sidata, _sdata, _edata, _sbss, _ebss, _estack;
extern void __libc_init_array(void);
extern void __libc_fini_array(void);

#if defined(APCG_PLACE_ONCHIP) && APCG_PLACE_ONCHIP
extern char __apcg_ocram_begin__[], __apcg_ocram_end__[], __apcg_dtcm_begin__[], __apcg_dtcm_end__[];
#endif
void apcg_board_init(void) {
#if defined(APCG_PLACE_ONCHIP) && APCG_PLACE_ONCHIP
    memset(__apcg_ocram_begin__, 0, (size_t)(__apcg_ocram_end__ - __apcg_ocram_begin__));
    memset(__apcg_dtcm_begin__, 0, (size_t)(__apcg_dtcm_end__ - __apcg_dtcm_begin__));
#endif
}
uint64_t apcg_clock(void) { return 0; }
const char *apcg_clock_unit(void) { return "qemu_dummy_zero_no_cycle_counter"; }
uint32_t apcg_core_clock_hz(void) { return 0; }
const char *apcg_board_name(void) { return "qemu_mps2_an500_cm7"; }
unsigned apcg_cache_bits(void) { return 0; }

/* stdout: semihosting SYS_WRITEC (0x03) per character (qemu target=native, -semihosting-config enable=on).
 * The UART path printed nothing under qemu-system-arm -nographic when stdout is redirected. */
static int sh_call(uint32_t op, void *arg);
static void sh_putc(char c) {
    register uint32_t r0 __asm("r0") = 0x03u;
    register const char *r1 __asm("r1") = &c;
    __asm volatile("bkpt 0xab" : : "r"(r0), "r"(r1) : "memory");
}
int _write(int fd, char *buf, int len) {
    int i; uint32_t a[3];
    if (fd >= 16) {
        a[0] = (uint32_t)(fd - 16); a[1] = (uint32_t)buf; a[2] = (uint32_t)len;
        return len - sh_call(0x05u, a);   /* SYS_WRITE returns the number of bytes NOT written */
    }
    for (i = 0; i < len; i++) sh_putc(buf[i]);
    return len;
}
/* Files through semihosting (qemu target=native): fd >= 16 is a semihosting handle plus 16. Used for the coefficient dump. */
static int sh_call(uint32_t op, void *arg) {
    register uint32_t r0 __asm("r0") = op;
    register void *r1 __asm("r1") = arg;
    __asm volatile("bkpt 0xab" : "+r"(r0) : "r"(r1) : "memory");
    return (int)r0;
}
int _open(const char *name, int flags, int mode) {
    uint32_t a[3]; int h; (void)flags; (void)mode;
    a[0] = (uint32_t)name; a[1] = 5u; /* "wb": create/truncate, binary */ a[2] = (uint32_t)strlen(name);
    h = sh_call(0x01u, a);
    return h < 0 ? -1 : h + 16;
}
int _close(int fd) {
    uint32_t a[1];
    if (fd < 16) return 0;
    a[0] = (uint32_t)(fd - 16);
    return sh_call(0x02u, a) == 0 ? 0 : -1;
}
int _read(int fd, char *buf, int len) { (void)fd; (void)buf; (void)len; return 0; }
/* Heap for newlib malloc (printf buffers): [__HeapBase, __HeapLimit) of qemu.ld, after the on-chip sections. */
extern char __HeapBase[];
void *_sbrk(ptrdiff_t incr) {
    static char *heap_end;
    char *prev;
    if (!heap_end) heap_end = __HeapBase;
    prev = heap_end; heap_end += incr; return prev;
}
/* Semihosting SYS_EXIT_EXTENDED (0x20) with ADP_Stopped_ApplicationExit (0x20026) and exit code. */
void _exit(int code) __attribute__((noreturn));
void _exit(int code) {
    uint32_t args[2] = {0x20026u, (uint32_t)code};
    register uint32_t r0 __asm("r0") = 0x20u;
    register uint32_t r1 __asm("r1") = (uint32_t)args;
    __asm volatile("bkpt 0xab" : : "r"(r0), "r"(r1) : "memory");
    for (;;) {}
}

void Reset_Handler(void) __attribute__((noreturn));
void Default_Handler(void) { for (;;) {} }
void _init(void) {}
void _fini(void) {}

void Reset_Handler(void) {
    unsigned long *s = &_sidata, *d = &_sdata;
    /* enable FPU (CP10/CP11 full access) */
    *(volatile unsigned long *)0xE000ED88UL |= (0xFUL << 20);
    __asm volatile("dsb\n isb" ::: "memory");
    while (d < &_edata) *d++ = *s++;
    for (d = &_sbss; d < &_ebss;) *d++ = 0;
    __libc_init_array();
    {
        int rc = main();
        __libc_fini_array();
        fflush(stdout);
        _exit(rc);
    }
}

/* Full Cortex-M vector table (16 system + 240 external entries, all default except SP and Reset). */
__attribute__((section(".isr_vector"), used))
const void *const apcg_vectors[16 + 48] = {
    (void *)&_estack,
    (void *)Reset_Handler,
    [2 ... 16 + 48 - 1] = (void *)Default_Handler,
};
