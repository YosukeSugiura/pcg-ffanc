#include "apcg_full.h"
#include "apcg_fft.h"
#include <stddef.h>
#include <stdio.h>
int main(void){
 printf("{\"state_bytes\":%zu,\"table_bytes\":%zu,\"alignment\":%zu,\"members\":{",sizeof(apcg_full),apcg_fft_table_bytes(),_Alignof(apcg_full));
 printf("\"signal\":%zu,\"controller\":%zu,\"features\":%zu,\"detector\":%zu,\"event\":%zu,",
 sizeof(((apcg_full*)0)->signal),sizeof(((apcg_full*)0)->controller),sizeof(((apcg_full*)0)->features),sizeof(((apcg_full*)0)->detector),sizeof(((apcg_full*)0)->event));
 printf("\"other_and_padding\":%zu}}\n",sizeof(apcg_full)-sizeof(apcg_signal)-sizeof(apcg_steady)-sizeof(apcg_detect_features)-sizeof(apcg_detection)-sizeof(apcg_event));
 return 0;
}
