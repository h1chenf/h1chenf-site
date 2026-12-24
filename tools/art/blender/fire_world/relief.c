// 高度图上的重活：碎块（沃罗诺伊，量到缝的真距离）；天光（每个点按方位找地平角，把露出来的那片天按朝向积起来）。
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
static inline uint32_t hs(int32_t x,int32_t y,uint32_t s){ uint32_t h=(uint32_t)x*374761393u+(uint32_t)y*668265263u+s*2246822519u; h=(h^(h>>13))*1274126177u; h^=h>>16; h*=2654435761u; return h^(h>>15); }
static inline float u01(uint32_t h){ return (h&0xffffff)/16777216.0f; }
// 输出：edge 到最近一道缝多远（格为 1），id 这一块的随机数，ox oy 到块心的偏移。per>0 时四方连续，周期 per 格
void cells(const float*X,const float*Y,long n,long seed,float jit,int per,float*edge,float*id,float*ox,float*oy){
  #pragma omp parallel for schedule(static,4096)
  for(long i=0;i<n;i++){ float x=X[i],y=Y[i]; int cx=(int)floorf(x),cy=(int)floorf(y); float bx=0,by=0,bd=1e9f; int gx=0,gy=0; uint32_t bh=0;
    #define CELL(a,b,h,px,py) int a##m=a,b##m=b; if(per>0){a##m=((a%per)+per)%per;b##m=((b%per)+per)%per;} uint32_t h=hs(a##m,b##m,(uint32_t)seed); float px=a+.5f+jit*(u01(h)-.5f),py=b+.5f+jit*(u01(h*1664525u+1013904223u)-.5f);
    for(int j=-1;j<=1;j++)for(int k=-1;k<=1;k++){ int a=cx+k,b=cy+j; CELL(a,b,h,px,py) float d=(px-x)*(px-x)+(py-y)*(py-y); if(d<bd){bd=d;bx=px;by=py;gx=a;gy=b;bh=h;} }
    float e=1e9f; for(int j=-2;j<=2;j++)for(int k=-2;k<=2;k++){ int a=gx+k,b=gy+j; if(!j&&!k)continue; CELL(a,b,h,px,py) (void)h; float ex=px-bx,ey=py-by,l=sqrtf(ex*ex+ey*ey); if(l<1e-6f)continue; float d=((.5f*(px+bx)-x)*ex+(.5f*(py+by)-y)*ey)/l; if(d<e)e=d; }
    edge[i]=e; id[i]=u01(bh*22695477u+1u); ox[i]=x-bx; oy[i]=y-by; } }
// h[H][W] 高度（米），dx 一格几米；nd 个方位、ne 个仰角，sky[nd][ne][3] 是那片天多亮（方位 0 = +X，逆时针；仰角从 0 到 90 度均分）。
// wrap：1 四方连续，2 只左右连续。out 收到的光，ao 看得见多少天
void light(const float*h,int W,int H,float dx,int wrap,int nd,int ne,int ns,float rmax,const float*sky,float*out,float*ao){
  float*ct=malloc(nd*4),*st=malloc(nd*4),*te=malloc(ne*4),*ce=malloc(ne*4),*se=malloc(ne*4),*we=malloc(ne*4),*rs=malloc(ns*4); float g=powf(rmax/dx,1.0f/(ns-1)); { float t=1; for(int i=0;i<ns;i++){rs[i]=t;t*=g; if(i&&rs[i]<rs[i-1]+1)rs[i]=rs[i-1]+1; t=rs[i]*g;} }
  for(int k=0;k<nd;k++){ float a=2*(float)M_PI*(k+.5f)/nd; ct[k]=cosf(a); st[k]=sinf(a); }
  for(int j=0;j<ne;j++){ float e=(float)M_PI/2*(j+.5f)/ne; te[j]=tanf(e); ce[j]=cosf(e); se[j]=sinf(e); we[j]=ce[j]*((float)M_PI/2/ne)*(2*(float)M_PI/nd)/(float)M_PI; }
  #pragma omp parallel for schedule(dynamic,8)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){ long i=(long)y*W+x; float h0=h[i];
    #define AT(X,Y) ({ int _x=(X),_y=(Y); if(wrap){_x=((_x%W)+W)%W;} else {_x=_x<0?0:_x>=W?W-1:_x;} if(wrap==1){_y=((_y%H)+H)%H;} else {_y=_y<0?0:_y>=H?H-1:_y;} h[(long)_y*W+_x]; })
    float nx=(AT(x-1,y)-AT(x+1,y))/(2*dx),ny=(AT(x,y-1)-AT(x,y+1))/(2*dx),nz=1/sqrtf(nx*nx+ny*ny+1); nx*=nz;ny*=nz; float r=0,gg=0,b=0,o=0;
    float j0=u01(hs(x,y,77));
    for(int k=0;k<nd;k++){ float s=-1e9f; for(int q=0;q<ns;q++){ float t=rs[q]*(.8f+.4f*j0); float hh=AT((int)lroundf(x+ct[k]*t),(int)lroundf(y+st[k]*t)); float v=(hh-h0)/(t*dx); if(v>s)s=v; }
      for(int j=0;j<ne;j++){ float v=(te[j]-s)/(.12f+.35f*te[j])+.5f; if(v<=0)continue; if(v>1)v=1; float c=nx*ct[k]*ce[j]+ny*st[k]*ce[j]+nz*se[j]; if(c<=0)continue; float w=v*c*we[j]; const float*L=sky+3*(k*ne+j); r+=w*L[0]; gg+=w*L[1]; b+=w*L[2]; o+=w; } }
    out[3*i]=r;out[3*i+1]=gg;out[3*i+2]=b;ao[i]=o; }
  free(ct);free(st);free(te);free(ce);free(se);free(we);free(rs); }

/* 从镜头那儿一列一列看过去：h[列 = Y 远近, 行 = X]（行优先存，W 是 X 的个数，L 是 Y 的个数，第 0 行最近）。
   镜头高 hc，第 0 行离镜头 d0 米，每行远 dy 米。对画面第 r0 + k*dr 行，找这一列里最先碰到地的地方，
   J 写第几行（带小数），看不到地就写 -1。 */
void view(const float *h, long W, long L, float hc, float d0, float dy, float f, float yh, float r0, float dr, long R, float *J) {
#pragma omp parallel for schedule(static)
    for (long x = 0; x < W; x++) {
        float prev = 1e9f; long j = 0; float last = 1e9f;
        for (long k = 0; k < R; k++) {
            float want = r0 + k * dr;                  /* 从下往上走，行号越来越小 */
            while (j < L) {
                float y = yh + f * (hc - h[j * W + x]) / (d0 + j * dy);
                if (y <= want) break;
                prev = y; j++;
            }
            if (j >= L) { J[k * W + x] = -1; continue; }
            float y = yh + f * (hc - h[j * W + x]) / (d0 + j * dy);
            if (j == 0 || prev >= 1e8f) J[k * W + x] = j;
            else { float t = (prev - want) / (prev - y + 1e-6f); J[k * W + x] = j - 1 + (t < 0 ? 0 : t > 1 ? 1 : t); }
            last = want;
        }
        (void)last;
    }
}

/* 把三角一个个画进深度图：v[i] = (画面 x, 画面 y, 离镜头几米)。Z 要先填成很远，id 填 -1。 */
void raster(const float *v, const int *f, long nf, int W, int H, float *Z, int *id) {
    for (long t = 0; t < nf; t++) {
        const float *a = v + 3 * f[3 * t], *b = v + 3 * f[3 * t + 1], *c = v + 3 * f[3 * t + 2];
        float ar = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
        if (fabsf(ar) < 1e-6f) continue;
        float lx = fminf(a[0], fminf(b[0], c[0])), hx = fmaxf(a[0], fmaxf(b[0], c[0])), ly = fminf(a[1], fminf(b[1], c[1])), hy = fmaxf(a[1], fmaxf(b[1], c[1]));
        int x0 = lx < 0 ? 0 : (int)lx, x1 = hx >= W ? W - 1 : (int)ceilf(hx), y0 = ly < 0 ? 0 : (int)ly, y1 = hy >= H ? H - 1 : (int)ceilf(hy);
        for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
            float p = x + .5f, q = y + .5f;
            float w0 = ((b[0] - p) * (c[1] - q) - (b[1] - q) * (c[0] - p)) / ar, w1 = ((c[0] - p) * (a[1] - q) - (c[1] - q) * (a[0] - p)) / ar, w2 = 1 - w0 - w1;
            if (w0 < 0 || w1 < 0 || w2 < 0) continue;
            float z = 1 / (w0 / a[2] + w1 / b[2] + w2 / c[2]);
            long i = (long)y * W + x;
            if (z < Z[i]) { Z[i] = z; id[i] = t; }
        }
    }
}
