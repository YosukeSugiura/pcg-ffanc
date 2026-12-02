#ifndef APCG_MEMSHARE_H
#define APCG_MEMSHARE_H
/* APCG_OPT_MEMSHARE (see apcg_opt.h). Kept in a header of its own: the headers that declare the arena layout include
 * only this, so the other APCG_OPT_* switches stay as visible as before to the files that did not include apcg_opt.h
 * (their code at levels 0..2 must not change). */
#ifndef APCG_OPT_MEMSHARE
#define APCG_OPT_MEMSHARE (APCG_OPT >= 3)  /* ABS state: per-phase scratch shared in one arena, lean controller (MEMSHARE.md) */
#endif
#endif
