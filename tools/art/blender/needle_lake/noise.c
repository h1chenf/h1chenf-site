// 三维平滑噪声，叠几层。和 kit.py 里那份 numpy 的算出来一样，快几十倍。
#include <math.h>
#include <stdint.h>
static inline float n3(double x, double y, double z, int64_t seed){
  double ix=floor(x),iy=floor(y),iz=floor(z); float f[3]={(float)(x-ix),(float)(y-iy),(float)(z-iz)}; for(int k=0;k<3;k++){float t=f[k];f[k]=t*t*t*(t*(t*6-15)+10);}
  int64_t X=(int64_t)ix,Y=(int64_t)iy,Z=(int64_t)iz; float o=0;
  for(int a=0;a<2;a++)for(int b=0;b<2;b++)for(int c=0;c<2;c++){
    uint64_t q=(uint64_t)((X+a)*73856093LL)^(uint64_t)((Y+b)*19349663LL)^(uint64_t)((Z+c)*83492791LL)^(uint64_t)(seed*2654435761LL); int64_t s=(int64_t)q; s=(s^(s>>13)); s=(int64_t)((uint64_t)s*1274126177ULL)&0xffffffffLL; float h=(float)((s^(s>>16))&0xffff)/32767.5f-1;
    o+=h*(a?f[0]:1-f[0])*(b?f[1]:1-f[1])*(c?f[2]:1-f[2]); }
  return o; }
void fbm3(const double*P,long n,long seed,int oct,double gain,float*out){
  double tot=0,g=1; for(int k=0;k<oct;k++){tot+=g;g*=gain;}
  #pragma omp parallel for schedule(static)
  for(long i=0;i<n;i++){ double s=0,g=1,w=1; for(int k=0;k<oct;k++){ s+=g*n3(P[3*i]*w+17.3*k,P[3*i+1]*w+17.3*k,P[3*i+2]*w+17.3*k,seed+k); g*=gain; w*=2.03; } out[i]=(float)(s/tot); } }
