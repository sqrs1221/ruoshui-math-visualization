/* EP011: use the renderer's exact double pixel-coordinate arrays as inputs.
   All recurrence products, additions and the strict radius test stay long
   double. Colour mapping is intentionally binary64 after escape. */
#include <float.h>
#include <math.h>
#include <stdint.h>
#include <omp.h>
#if LDBL_MANT_DIG < 64
#error "Native EP011 needs long double with at least 64 significant bits"
#endif
int ep_mantissa(void) { return LDBL_MANT_DIG; }
static inline int esc(double aa, double bb, int cap, double *last) {
    const long double a=aa, b=bb;
    long double x=0.0L,y=0.0L;
    for (int i=1;i<=cap;i++) {
        long double xy=x*y, xnew=x*x-y*y+a;
        y=xy+xy+b; x=xnew;
        long double r=x*x+y*y;
        if (r>4.0L) { *last=(double)r;return i; }
    }
    *last=0;return 0;
}
void ep_points(int n,const double *a,const double *b,const int *caps,uint16_t *out) {
    for(int i=0;i<n;i++){double last;out[i]=(uint16_t)esc(a[i],b[i],caps[i],&last);}
}
void ep_pixels(int n,int cap,int threads,const double *xs,const double *ys,
               const uint8_t *lut,int size,uint16_t *counts,uint8_t *rgb) {
    const double norm=log1p(512.0);
    #pragma omp parallel for num_threads(threads) schedule(dynamic,4)
    for (int j=0;j<n;j++) {
        for(int i=0;i<n;i++) {
            double r;
            int e=esc(xs[i],ys[j],cap,&r), at=i+n*j;
            counts[at]=(uint16_t)e;
            if(e) {
                double nu=e+1-log2(0.5*log(r));
                double q=fmin(1.0,fmax(0.0,log1p(fmax(0.0,nu))/norm));
                int z=(int)(q*(size-1)+.5);
                for(int k=0;k<3;k++)rgb[3*at+k]=lut[3*z+k];
            } else {
                rgb[3*at]=7;rgb[3*at+1]=17;rgb[3*at+2]=34;
            }
        }
    }
}
