/* Merge INSIDE SECTIONS in the board's tested linker file.
 * Replace BOARD_SDRAM with its real MEMORY region name. NO hard-coded address.
 * SDRAM must be initialized before replay accesses these NOLOAD buffers. */
.apcg_sdram (NOLOAD) : ALIGN(32) {
 __apcg_sdram_begin__ = .;
 KEEP(*(.apcg_sdram))
 . = ALIGN(32);
 __apcg_sdram_end__ = .;
} > BOARD_SDRAM
ASSERT(SIZEOF(.apcg_sdram) <= LENGTH(BOARD_SDRAM), "APCG SDRAM buffers exceed region")
