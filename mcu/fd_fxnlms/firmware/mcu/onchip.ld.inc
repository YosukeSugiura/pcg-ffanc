/* APCG_PLACE_ONCHIP (tools/mcu/prepare_sdk.py --place onchip, --opt 3): on-chip sections, merged INSIDE SECTIONS like
 * sdram.ld.inc. NOLOAD: the startup does not initialise them; platform_rt1170.c clears both ranges before any use (OCRAM
 * has ECC, so it is written before it is read). Overflow fails the link through the ASSERTs. */
.apcg_ocram (NOLOAD) : ALIGN(32) {
 __apcg_ocram_begin__ = .;
 KEEP(*(.apcg_ocram))
 . = ALIGN(32);
 __apcg_ocram_end__ = .;
} > m_data2
ASSERT(SIZEOF(.apcg_ocram) <= LENGTH(m_data2), "APCG OCRAM buffers exceed region m_data2")
.apcg_dtcm (NOLOAD) : ALIGN(32) {
 __apcg_dtcm_begin__ = .;
 KEEP(*(.apcg_dtcm))
 . = ALIGN(32);
 __apcg_dtcm_end__ = .;
} > m_data
ASSERT(SIZEOF(.apcg_dtcm) <= LENGTH(m_data), "APCG DTCM buffers exceed region m_data")
