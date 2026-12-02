/* mps2-an500 (Cortex-M7): code and read-only data in the ZBT flash-like region at 0x0, state and buffers in RAM at 0x20000000.
 * Sizes chosen large enough for the 6.9 MB working set; qemu maps them as RAM. */
ENTRY(Reset_Handler)
MEMORY {
  FLASH (rx) : ORIGIN = 0x00000000, LENGTH = 32M
  RAM   (rwx) : ORIGIN = 0x20000000, LENGTH = 32M
}
__stack_size = 0x10000;
SECTIONS {
  .isr_vector : { KEEP(*(.isr_vector)) } > FLASH
  .text : { *(.text*) *(.rodata*) *(.init) *(.fini) KEEP(*(.init_array*)) KEEP(*(.fini_array*)) } > FLASH
  .ARM.extab : { *(.ARM.extab* .gnu.linkonce.armextab.*) } > FLASH
  .ARM.exidx : { __exidx_start = .; *(.ARM.exidx* .gnu.linkonce.armexidx.*) __exidx_end = .; } > FLASH
  __etext = .;
  .data : AT(__etext) {
    _sdata = .; *(.data*) *(.sdata*) . = ALIGN(4); _edata = .;
  } > RAM
  _sidata = LOADADDR(.data);
  .bss (NOLOAD) : {
    _sbss = .; *(.bss*) *(.sbss*) *(COMMON) . = ALIGN(4); _ebss = .; end = .;
  } > RAM
  /* APCG_PLACE_ONCHIP sections (same names as onchip.ld.inc); cleared by apcg_board_init */
  .apcg_ocram (NOLOAD) : ALIGN(32) { __apcg_ocram_begin__ = .; KEEP(*(.apcg_ocram)) . = ALIGN(32); __apcg_ocram_end__ = .; } > RAM
  .apcg_dtcm (NOLOAD) : ALIGN(32) { __apcg_dtcm_begin__ = .; KEEP(*(.apcg_dtcm)) . = ALIGN(32); __apcg_dtcm_end__ = .; } > RAM
  /* heap of newlib malloc (platform_qemu.c _sbrk), after the on-chip sections, before the stack */
  .heap (NOLOAD) : { . = ALIGN(8); __HeapBase = .; . += 0x10000; __HeapLimit = .; } > RAM
  .stack (NOLOAD) : { . = ALIGN(8); . += __stack_size; _estack = .; } > RAM
  /* APCG_MEM_WATERMARK (names of the MCU linker script): the stack is [__StackLimit, __StackTop) */
  __StackTop = _estack;
  __StackLimit = _estack - __stack_size;
}
