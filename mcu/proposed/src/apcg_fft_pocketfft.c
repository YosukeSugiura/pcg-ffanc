/* PC-only diagnostic FFT backend, using pocketfft's real-transform API.
 * The upstream implementation allocates temporary memory during transforms;
 * this file therefore does not satisfy the MCU no-allocation requirement. */
#include "apcg_fft.h"
#include "pocketfft.h"
#include <stddef.h>
#include <math.h>

int apcg_fft64(double *a, size_t n, int inverse) {
    double packed[8192];
    rfft_plan plan;
    size_t k;
    int rc;
    if (!a || n < 2 || n > 8192 || (n & (n-1)) || (inverse != 0 && inverse != 1)) return -1;
    plan = make_rfft_plan(n);
    if (!plan) return -1;
    if (!inverse) {
        for (k=0;k<n;k++) packed[k]=a[2*k];
        rc=rfft_forward(plan,packed,1.0);
        if (!rc) {
            a[0]=packed[0];a[1]=0.0;
            for(k=1;k<n/2;k++){a[2*k]=packed[2*k-1];a[2*k+1]=packed[2*k];}
            a[n]=packed[n-1];a[n+1]=0.0;
            for(k=n/2+1;k<n;k++){a[2*k]=a[2*(n-k)];a[2*k+1]=-a[2*(n-k)+1];}
        }
    } else {
        packed[0]=a[0];
        for(k=1;k<n/2;k++){packed[2*k-1]=a[2*k];packed[2*k]=a[2*k+1];}
        packed[n-1]=a[n];rc=rfft_backward(plan,packed,1.0/(double)n);
        if (!rc) for(k=0;k<n;k++){a[2*k]=packed[k];a[2*k+1]=0.0;}
    }
    destroy_rfft_plan(plan);
    return rc;
}

/* Compatibility for the PC-only diagnostic backend. Its FFT is upstream
 * pocketfft; only the boundary-rotation bank is needed by the controller. */
static double diagnostic_rotation[1024][2];
static int diagnostic_ready;
void apcg_fft_init(void) {
    const double pi=3.141592653589793238462643383279502884;
    size_t i;
    if(diagnostic_ready)return;
    for(i=0;i<1024;i++){
        double angle=-2*pi*(double)i*511/1024;
        diagnostic_rotation[i][0]=cos(angle);
        diagnostic_rotation[i][1]=sin(angle);
    }
    diagnostic_ready=1;
}
size_t apcg_fft_table_bytes(void) {return sizeof(diagnostic_rotation)+sizeof(diagnostic_ready);}
const double *apcg_fft_rotation_1024(void){apcg_fft_init();return &diagnostic_rotation[0][0];}
