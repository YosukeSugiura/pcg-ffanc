#ifndef APCG_PLACE_H
#define APCG_PLACE_H
/* APCG_PLACE_ONCHIP: MCU build only (tools/mcu/prepare_sdk.py --place onchip, which needs --opt 3). Placement of the
 * ABS scratch and tables in the on-chip RAM: OCRAM (.apcg_ocram, m_data2) and DTCM (.apcg_dtcm, m_data), see the linker
 * fragment onchip.ld.inc. The numerical code is the same; only the storage of the objects differs. Host and qemu builds
 * do not define it, so the attributes below are empty there. */
#ifndef APCG_PLACE_ONCHIP
#define APCG_PLACE_ONCHIP 0
#endif
#if APCG_PLACE_ONCHIP
#define APCG_OCRAM_DATA __attribute__((section(".apcg_ocram"),aligned(32)))
#define APCG_DTCM_DATA __attribute__((section(".apcg_dtcm"),aligned(32)))
#else
#define APCG_OCRAM_DATA
#define APCG_DTCM_DATA
#endif
#endif
