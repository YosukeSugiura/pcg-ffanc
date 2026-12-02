#ifndef APCG_VECTORS_H
#define APCG_VECTORS_H
#include <stddef.h>
typedef struct {
 const char *name;
 const double *x,*uncontrolled,*s,*shat;
 size_t ns,nhat,hops;
} apcg_input;
extern const apcg_input apcg_inputs[];
extern const size_t apcg_input_count;
#endif
