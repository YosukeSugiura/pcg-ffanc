#ifndef APCG_EVSHARE_EVENT_H
#define APCG_EVSHARE_EVENT_H
/* APCG_OPT_EVSHARE_EVENT (see apcg_opt.h). Event path (apcg_event_abs.c) only: the spectra of the event operator G_B
 * are computed once per event solve and copied into the order-m solves. Kept in a header of its own, like
 * apcg_memshare.h, so that the other files keep their levels 0..2 code. */
#ifndef APCG_OPT_EVSHARE_EVENT
#define APCG_OPT_EVSHARE_EVENT (APCG_OPT >= 3)
#endif
#endif
