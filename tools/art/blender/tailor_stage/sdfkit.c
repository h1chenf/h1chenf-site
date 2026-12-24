// 垂蜡檐羽建模用的隐式体雕刻核：沿曲线扫掠的椭圆/菱形截面 + 平滑并集 + 甲片，出四边面网格；另带一个小光栅器算 AO 和预览。
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>

#define BIG 1e6f
#define SF 34   // 每段浮点数：p0 p1 s0 s1 rx0 rx1 ry0 ry1 t0 t1 aabb(6) 备用2 半径斜率(rx0 rx1 ry0 ry1，已乘段长) 骨片另一侧的半宽2 背面半厚2
#define OI 8    // op 整数：类型 段起 段数 材质 多边形起 多边形点数 视图 备用
#define OF 24   // op 浮点：k e aabb(6) 甲片参数...

typedef struct { const float*seg; const int*oi; const float*of; int nop; const float*poly; } Field;

static inline float smin(float a,float b,float k){ if(k<=1e-6f) return a<b?a:b; float h=k-fabsf(a-b); if(h<0) h=0; return (a<b?a:b)-h*h/(4*k); }
static inline float smax(float a,float b,float k){ return -smin(-a,-b,k); }

static inline float aabb_d(const float*bb,float x,float y,float z){
  float dx=bb[0]-x; if(x-bb[3]>dx)dx=x-bb[3]; if(dx<0)dx=0;
  float dy=bb[1]-y; if(y-bb[4]>dy)dy=y-bb[4]; if(dy<0)dy=0;
  float dz=bb[2]-z; if(z-bb[5]>dz)dz=z-bb[5]; if(dz<0)dz=0;
  return sqrtf(dx*dx+dy*dy+dz*dz); }
static inline float box_box(const float*a,const float*b){
  float s=0; for(int i=0;i<3;i++){ float d=a[i]-b[i+3]; float d2=b[i]-a[i+3]; if(d2>d)d=d2; if(d>0)s+=d*d; } return sqrtf(s); }

// 单段：椭圆（e=2）或超椭圆截面的渐变胶囊；ph 给出绕轴角度，tt 给出沿链参数，rr 当地小半径
static inline float seg_d(const float*s,float e,float x,float y,float z,float*ph,float*tt,float*rr){
  float ax=x-s[0],ay=y-s[1],az=z-s[2];
  float bx=s[3]-s[0],by=s[4]-s[1],bz=s[5]-s[2];
  float bb=bx*bx+by*by+bz*bz; float L=sqrtf(bb)+1e-12f;
  float t=(ax*bx+ay*by+az*bz)/(bb+1e-12f); if(t<0)t=0; if(t>1)t=1;
  float dx=ax-t*bx,dy=ay-t*by,dz=az-t*bz;
  float t2=t*t,t3=t2*t,h1=t3-2*t2+t,h2=t3-t2,h0=3*t2-2*t3;
  float rx=s[12]+h0*(s[13]-s[12])+h1*s[26]+h2*s[27], ry=s[14]+h0*(s[15]-s[14])+h1*s[28]+h2*s[29];
  if(!ph && e==2.0f && fabsf(rx-ry)<1e-4f) return sqrtf(dx*dx+dy*dy+dz*dz)-rx;
  float Tx=bx/L,Ty=by/L,Tz=bz/L;
  float sx=s[6]+t*(s[9]-s[6]),sy=s[7]+t*(s[10]-s[7]),sz=s[8]+t*(s[11]-s[8]);
  float dt=sx*Tx+sy*Ty+sz*Tz; sx-=dt*Tx;sy-=dt*Ty;sz-=dt*Tz;
  float sl=1.0f/(sqrtf(sx*sx+sy*sy+sz*sz)+1e-12f); sx*=sl;sy*=sl;sz*=sl;
  float nx=Ty*sz-Tz*sy, ny=Tz*sx-Tx*sz, nz=Tx*sy-Ty*sx;
  float du=dx*sx+dy*sy+dz*sz, dv=dx*nx+dy*ny+dz*nz, dw=dx*Tx+dy*Ty+dz*Tz;
  if(rx<1e-4f)rx=1e-4f; if(ry<1e-4f)ry=1e-4f; float rw=rx<ry?rx:ry;
  if(ph){ *ph=atan2f(dv/ry,du/rx); *tt=s[16]+t*(s[17]-s[16]); *rr=rw; }
  float qu=du/rx,qv=dv/ry,qw=dw/rw; float k0,gu,gv,gw;
  if(e==2.0f){ k0=sqrtf(qu*qu+qv*qv+qw*qw); if(k0<1e-5f) return -rw; gu=qu/(rx*k0);gv=qv/(ry*k0);gw=qw/(rw*k0); }
  else { float au=fabsf(qu)+1e-5f,av=fabsf(qv)+1e-5f; float c=powf(powf(au,e)+powf(av,e),1.0f/e);
    float cu=powf(au/c,e-1),cv=powf(av/c,e-1); k0=sqrtf(c*c+qw*qw); if(k0<1e-5f) return -rw;
    gu=c/k0*cu/rx; gv=c/k0*cv/ry; gw=qw/(rw*k0); }
  float g=sqrtf(gu*gu+gv*gv+gw*gw)+1e-9f; float d=(k0-1)/g;
  if(d<-rw)d=-rw; return d; }

// 骨片：轴线就是脊线，左右半宽、上下半厚各管各的（菱形截面出利边），表面再压出顺着走的纤维沟
static inline float h01(int i){ uint32_t n=(uint32_t)i*374761393u+668265263u; n=(n^(n>>13))*1274126177u; n^=n>>16; return (n&0xffffff)/16777215.0f; }
static inline float vn1(float x,int sd){ float f=floorf(x); int i=(int)f; float t=x-f; t=t*t*(3-2*t); return h01(i*131+sd)*(1-t)+h01((i+1)*131+sd)*t; }
static inline float shard_d(const float*s,const float*of,float x,float y,float z,float*ph,float*tt,float*rr){
  float ax=x-s[0],ay=y-s[1],az=z-s[2],bx=s[3]-s[0],by=s[4]-s[1],bz=s[5]-s[2]; float bb=bx*bx+by*by+bz*bz; float L=sqrtf(bb)+1e-12f;
  float t=(ax*bx+ay*by+az*bz)/(bb+1e-12f); if(t<0)t=0; if(t>1)t=1; float dx=ax-t*bx,dy=ay-t*by,dz=az-t*bz; float Tx=bx/L,Ty=by/L,Tz=bz/L;
  float sx=s[6]+t*(s[9]-s[6]),sy=s[7]+t*(s[10]-s[7]),sz=s[8]+t*(s[11]-s[8]); float dt=sx*Tx+sy*Ty+sz*Tz; sx-=dt*Tx;sy-=dt*Ty;sz-=dt*Tz; float sl=1.0f/(sqrtf(sx*sx+sy*sy+sz*sz)+1e-12f); sx*=sl;sy*=sl;sz*=sl;
  float nx=Ty*sz-Tz*sy,ny=Tz*sx-Tx*sz,nz=Tx*sy-Ty*sx; float du=dx*sx+dy*sy+dz*sz,dv=dx*nx+dy*ny+dz*nz,dw=dx*Tx+dy*Ty+dz*Tz;
  float rx=du>0?s[12]+t*(s[13]-s[12]):s[30]+t*(s[31]-s[30]), ry=dv>0?s[14]+t*(s[15]-s[14]):s[32]+t*(s[33]-s[32]); if(rx<.03f)rx=.03f; if(ry<.03f)ry=.03f; float rw=rx<ry?rx:ry; float e=of[1];
  if(ph){ *ph=atan2f(dv/ry,du/rx); *tt=s[16]+t*(s[17]-s[16]); *rr=rw; }
  float qu=du/rx,qv=dv/ry,qw=dw/rw; float au=fabsf(qu)+1e-5f,av=fabsf(qv)+1e-5f; float c=powf(powf(au,e)+powf(av,e),1.0f/e); float cu=powf(au/c,e-1),cv=powf(av/c,e-1); float k0=sqrtf(c*c+qw*qw); if(k0<1e-5f) return -rw;
  float gu=c/k0*cu/rx,gv=c/k0*cv/ry,gw=qw/(rw*k0); float d=(k0-1)/(sqrtf(gu*gu+gv*gv+gw*gw)+1e-9f); if(d<-rw)d=-rw;
  float nf=of[8],A=of[9]; if(nf>0&&A>0&&d<A+2.0f&&d>-A-2.0f){ int sd=(int)of[10]; float T=s[16]+t*(s[17]-s[16]); float q=qu<-1.3f?-1.3f:(qu>1.3f?1.3f:qu); float sg=dv>0?0.0f:37.0f;
    float w=of[11]*(sinf(T*.071f+q*1.9f+sd*1.7f+sg)*.62f+sinf(T*.173f-q*3.1f+sd*2.9f)*.38f); float f=nf*.5f*(q+w)+sd*.37f+.22f*sinf(nf*.5f*q*2.3f+sd); int i=(int)floorf(f+.5f); float a=vn1(T/of[13],i*7919+sd*31+(int)sg); a=a*1.35f-.28f; if(a<0)a=0;
    float wd=2.0f*rx/nf; float fade=(wd-.55f)/.9f; if(fade<0)fade=0; if(fade>1)fade=1; float g=fabsf(sinf(3.14159265f*f)); g=1-powf(g+1e-4f,of[12]); float dep=A*a*g*fade; float mx=.42f*rw; if(dep>mx)dep=mx; d+=dep; }
  return d-of[14]; }

static float poly_d(const float*P,int n,float x,float y){ // 有符号多边形距离，内负外正
  float d=1e18f; int in=0; for(int i=0,j=n-1;i<n;j=i++){ float xi=P[2*i],yi=P[2*i+1],xj=P[2*j],yj=P[2*j+1];
    float ex=xj-xi,ey=yj-yi,wx=x-xi,wy=y-yi; float t=(wx*ex+wy*ey)/(ex*ex+ey*ey+1e-12f); if(t<0)t=0;if(t>1)t=1;
    float bx=wx-ex*t,by=wy-ey*t; float q=bx*bx+by*by; if(q<d)d=q;
    if(((yi>y)!=(yj>y)) && (x<(xj-xi)*(y-yi)/(yj-yi)+xi)) in=!in; }
  d=sqrtf(d); return in?-d:d; }

static inline float axis2(const float*s,float x,float y,float z){ float ax=x-s[0],ay=y-s[1],az=z-s[2],bx=s[3]-s[0],by=s[4]-s[1],bz=s[5]-s[2]; float bb=bx*bx+by*by+bz*bz; float t=(ax*bx+ay*by+az*bz)/(bb+1e-12f); t=t<0?0:(t>1?1:t); ax-=t*bx;ay-=t*by;az-=t*bz; return ax*ax+ay*ay+az*az; }
static inline float chain_d(const float*seg,const int*S,int n,float e,const float*sh,float x,float y,float z,int*best){
  if(n==1){ if(best)*best=S[0]; return sh?shard_d(seg+S[0]*SF,sh,x,y,z,0,0,0):seg_d(seg+S[0]*SF,e,x,y,z,0,0,0); }
  float m=1e30f; int b=S[0]; for(int i=0;i<n;i++){ float d=axis2(seg+S[i]*SF,x,y,z); if(d<m){m=d;b=S[i];} } if(best)*best=b; return sh?shard_d(seg+b*SF,sh,x,y,z,0,0,0):seg_d(seg+b*SF,e,x,y,z,0,0,0); }
// 竖向放样：按高度取水平截面（躯干、腿、头壳用），轴线弯也不会出台阶
static float loft_d(const float*seg,int s0,int n,float e,float x,float y,float z,float*ph,float*tt,float*rr){
  const float*A=seg+(long)s0*SF; int up=A[(n-1)*SF+5]>A[2]; int lo=0,hi=n-1; while(lo<hi){ int m=(lo+hi)/2; float ze=A[m*SF+5]; if(up?z>ze:z<ze) lo=m+1; else hi=m; }
  const float*s=A+lo*SF; float dz=s[5]-s[2]; float t=fabsf(dz)>1e-9f?(z-s[2])/dz:0; float w=0; if(t<0){ w=(z-s[2]); t=0; } if(t>1){ w=(z-s[5]); t=1; }
  float t2=t*t,t3=t2*t,h1=t3-2*t2+t,h2=t3-t2,h0=3*t2-2*t3; float rx=s[12]+h0*(s[13]-s[12])+h1*s[26]+h2*s[27], ry=s[14]+h0*(s[15]-s[14])+h1*s[28]+h2*s[29];
  float d0=6*t-6*t2,d1=3*t2-4*t+1,d2=3*t2-2*t; float ze0=A[2],ze1=A[(n-1)*SF+5]; float fd=fminf(fabsf(z-ze0),fabsf(z-ze1))/10.0f; if(fd>1)fd=1; float iz=fabsf(dz)>1e-9f?fd/dz:0; float rxz=(d0*(s[13]-s[12])+d1*s[26]+d2*s[27])*iz, ryz=(d0*(s[15]-s[14])+d1*s[28]+d2*s[29])*iz;
  if(rx<.02f)rx=.02f; if(ry<.02f)ry=.02f; float du=x-(s[0]+t*(s[3]-s[0])),dv=y-(s[1]+t*(s[4]-s[1])); float rw=rx<ry?rx:ry; if(ph){*ph=atan2f(dv/ry,du/rx);*tt=z;*rr=rw;}
  float qu=du/rx,qv=dv/ry,qw=w/rw; float au=fabsf(qu)+1e-5f,av=fabsf(qv)+1e-5f,c,cu,cv; if(e==2.0f){c=sqrtf(au*au+av*av);cu=au/c;cv=av/c;} else {c=powf(powf(au,e)+powf(av,e),1/e);cu=powf(au/c,e-1);cv=powf(av/c,e-1);}
  float k0=sqrtf(c*c+qw*qw); if(k0<1e-5f) return -rw; float gu=c/k0*cu/rx,gv=c/k0*cv/ry; float gz=w!=0?qw/(rw*k0):-(c/k0)*(cu*au*rxz/rx+cv*av*ryz/ry); float g=sqrtf(gu*gu+gv*gv+gz*gz)+1e-9f; float d=(k0-1)/g; return d<-rw?-rw:d; }
typedef struct { int*op; int nop; int*segs; int*s0; int*sn; int cap,scap; } Cand;
static void cand_init(Cand*c){ memset(c,0,sizeof *c); c->cap=256;c->scap=4096; c->op=malloc(4*c->cap);c->s0=malloc(4*c->cap);c->sn=malloc(4*c->cap);c->segs=malloc(4*c->scap);}
static void cand_free(Cand*c){ free(c->op);free(c->s0);free(c->sn);free(c->segs);}
static void cand_build(const Field*F,Cand*c,const float*box,float band){
  c->nop=0; int ns=0; for(int o=0;o<F->nop;o++){ const int*oi=F->oi+o*OI; const float*of=F->of+o*OF; int ty=oi[0];
    float reach=of[0]+band; if(ty!=2 && box_box(box,of+2)>reach) continue;
    if(c->nop>=c->cap){ c->cap*=2; c->op=realloc(c->op,4*c->cap);c->s0=realloc(c->s0,4*c->cap);c->sn=realloc(c->sn,4*c->cap);}
    int s0=ns; if(ty==0||ty==1||ty==5){ for(int s=0;s<oi[2];s++){ const float*sg=F->seg+(oi[1]+s)*SF; if(box_box(box,sg+18)<=reach){ if(ns>=c->scap){c->scap*=2;c->segs=realloc(c->segs,4*c->scap);} c->segs[ns++]=oi[1]+s; } }
      if(ns==s0) continue; }
    c->op[c->nop]=o;c->s0[c->nop]=s0;c->sn[c->nop]=ns-s0;c->nop++; } }

static inline float plate_d(const Field*F,const int*oi,const float*of,float base,float x,float y,float z){
  // 视图 0=前(x,z,y<分界) 1=侧+X(y,z,x>分界) 2=后(x,z,y>分界) 3=侧-X
  float u,w,side; int v=oi[6]; if(v==0){u=x;w=z;side=y-of[8];} else if(v==2){u=x;w=z;side=of[8]-y;} else if(v==1){u=y;w=z;side=of[8]-x;} else {u=y;w=z;side=x-of[8];}
  float r=poly_d(F->poly+2*oi[4],oi[5],u,w);
  float h=of[9]+of[10]*(u-of[12])+of[11]*(w-of[13]); if(h<of[14])h=of[14]; if(h>of[15])h=of[15];
  float g=smax(base-h,r,of[16]); return smax(g,side,of[16]); }

static float field_eval(const Field*F,const Cand*c,float x,float y,float z){
  float f=BIG,base=BIG; for(int i=0;i<c->nop;i++){ int o=c->op[i]; const int*oi=F->oi+o*OI; const float*of=F->of+o*OF; int ty=oi[0];
    if(ty==2){base=f;continue;}
    if(ty==3){ f=smin(f,plate_d(F,oi,of,base,x,y,z),of[0]); continue; }
    if(ty==4){ f=smin(f,loft_d(F->seg,oi[1],oi[2],of[1],x,y,z,0,0,0),of[0]); continue; }
    float g=chain_d(F->seg,c->segs+c->s0[i],c->sn[i],of[1],ty==5?of:0,x,y,z,0);
    if(ty!=1) f=smin(f,g,of[0]); else f=smax(f,-g,of[0]); }
  return f; }

static Field mk(const float*seg,const int*oi,const float*of,int nop,const float*poly){ Field F={seg,oi,of,nop,poly}; return F; }

void sdf_points(const float*seg,const int*oi,const float*of,int nop,const float*poly,const float*P,int n,float band,float*out){
  Field F=mk(seg,oi,of,nop,poly);
  #pragma omp parallel
  { Cand c;cand_init(&c);
    #pragma omp for schedule(dynamic,256)
    for(int i=0;i<n;i++){ float b[6]={P[3*i],P[3*i+1],P[3*i+2],P[3*i],P[3*i+1],P[3*i+2]}; cand_build(&F,&c,b,band); out[i]=field_eval(&F,&c,P[3*i],P[3*i+1],P[3*i+2]); }
    cand_free(&c); } }

// 沿方向 D 从 P 出发找表面，返回命中距离（<0 没命中）
void sdf_trace(const float*seg,const int*oi,const float*of,int nop,const float*poly,const float*P,const float*D,int n,float tmax,float*out){
  Field F=mk(seg,oi,of,nop,poly);
  #pragma omp parallel
  { Cand c;cand_init(&c);
    #pragma omp for schedule(dynamic,16)
    for(int i=0;i<n;i++){ float dx=D[3*i],dy=D[3*i+1],dz=D[3*i+2]; float x0=P[3*i],y0=P[3*i+1],z0=P[3*i+2]; float x1=x0+dx*tmax,y1=y0+dy*tmax,z1=z0+dz*tmax;
      float b[6]={fminf(x0,x1),fminf(y0,y1),fminf(z0,z1),fmaxf(x0,x1),fmaxf(y0,y1),fmaxf(z0,z1)}; cand_build(&F,&c,b,2.0f);
      float t=0,hit=-1; for(int it=0;it<400&&t<tmax;it++){ float d=field_eval(&F,&c,x0+dx*t,y0+dy*t,z0+dz*t); if(d<0.02f){hit=t;break;} t+=d>4?d*0.8f:(d*0.6f+0.01f); }
      out[i]=hit; }
    cand_free(&c); } }

typedef struct { float*V; int*Q; int nv,nq; } Mesh;
void* sdf_mesh(const float*seg,const int*oi,const float*of,int nop,const float*poly,const float*org,const int*dim,float h,int newton){
  Field F=mk(seg,oi,of,nop,poly); long nx=dim[0],ny=dim[1],nz=dim[2],N=nx*ny*nz; const int B=8;
  float*G=malloc(sizeof(float)*N);
  #pragma omp parallel for
  for(long i=0;i<N;i++)G[i]=BIG;
  long bx=(nx+B-1)/B,by=(ny+B-1)/B,bz=(nz+B-1)/B; uint8_t*act=calloc(bx*by*bz,1);
  #pragma omp parallel
  { Cand c;cand_init(&c);
    #pragma omp for collapse(3) schedule(dynamic,64)
    for(long k=0;k<bz;k++)for(long j=0;j<by;j++)for(long i=0;i<bx;i++){
      float b[6]={org[0]+i*B*h,org[1]+j*B*h,org[2]+k*B*h,org[0]+(i*B+B-1)*h,org[1]+(j*B+B-1)*h,org[2]+(k*B+B-1)*h};
      cand_build(&F,&c,b,3*h); int only2=1; for(int q=0;q<c.nop;q++) if(F.oi[c.op[q]*OI]!=2){only2=0;break;} if(only2) continue;
      float cx=(b[0]+b[3])/2,cy=(b[1]+b[4])/2,cz=(b[2]+b[5])/2; float m=field_eval(&F,&c,cx,cy,cz); 
      if(m<-(B*h*1.9f)||(m>B*h*2.8f&&m<BIG*0.5f)){ // 整块深在体内或远在体外
        for(long z=k*B;z<(k+1)*B&&z<nz;z++)for(long y=j*B;y<(j+1)*B&&y<ny;y++)for(long x=i*B;x<(i+1)*B&&x<nx;x++)G[(z*ny+y)*nx+x]=m; continue; }
      act[(k*by+j)*bx+i]=1;
      for(long z=k*B;z<(k+1)*B&&z<nz;z++)for(long y=j*B;y<(j+1)*B&&y<ny;y++)for(long x=i*B;x<(i+1)*B&&x<nx;x++)
        G[(z*ny+y)*nx+x]=field_eval(&F,&c,org[0]+x*h,org[1]+y*h,org[2]+z*h); }
    cand_free(&c); }
  int*I=malloc(sizeof(int)*N);
  #pragma omp parallel for
  for(long i=0;i<N;i++)I[i]=-1;
  long capv=1<<20,capq=1<<20; Mesh*M=calloc(1,sizeof(Mesh)); M->V=malloc(12*capv);M->Q=malloc(16*capq); int nv=0,nq=0;
  #define g(x,y,z) G[((z)*ny+(y))*nx+(x)]
  for(long z=0;z+1<nz;z++)for(long y=0;y+1<ny;y++){ 
    for(long x=0;x+1<nx;x++){ long bi=((z/B)*by+(y/B))*bx+(x/B); if(!act[bi]){ // 块没算过：只在边界格可能有面，直接看八角
        if((x%B)!=B-1&&(y%B)!=B-1&&(z%B)!=B-1){ x+=B-2-(x%B); if(x<0)x=0; continue; } }
      float v[8]; int m=0; v[0]=g(x,y,z);v[1]=g(x+1,y,z);v[2]=g(x,y+1,z);v[3]=g(x+1,y+1,z);v[4]=g(x,y,z+1);v[5]=g(x+1,y,z+1);v[6]=g(x,y+1,z+1);v[7]=g(x+1,y+1,z+1);
      for(int q=0;q<8;q++) if(v[q]<0)m|=1<<q; if(m==0||m==255) continue;
      static const int E[12][2]={{0,1},{2,3},{4,5},{6,7},{0,2},{1,3},{4,6},{5,7},{0,4},{1,5},{2,6},{3,7}};
      float px=0,py=0,pz=0; int c=0; for(int q=0;q<12;q++){ int a=E[q][0],b=E[q][1]; if((v[a]<0)==(v[b]<0)) continue; float va=v[a],vb=v[b]; if(va>8*h)va=8*h; if(vb>8*h)vb=8*h; float t=va/(va-vb);
        px+=(a&1)+t*((b&1)-(a&1)); py+=((a>>1)&1)+t*(((b>>1)&1)-((a>>1)&1)); pz+=(a>>2)+t*((b>>2)-(a>>2)); c++; }
      if(nv>=capv){capv*=2;M->V=realloc(M->V,12*capv);} M->V[3*nv]=org[0]+(x+px/c)*h;M->V[3*nv+1]=org[1]+(y+py/c)*h;M->V[3*nv+2]=org[2]+(z+pz/c)*h; I[(z*ny+y)*nx+x]=nv++; } }
  #define id(x,y,z) I[((z)*ny+(y))*nx+(x)]
  #define Q4(a,b,c,d) { if(a>=0&&b>=0&&c>=0&&d>=0){ if(nq>=capq){capq*=2;M->Q=realloc(M->Q,16*capq);} M->Q[4*nq]=a;M->Q[4*nq+1]=b;M->Q[4*nq+2]=c;M->Q[4*nq+3]=d;nq++; } }
  for(long z=1;z+1<nz;z++)for(long y=1;y+1<ny;y++)for(long x=1;x+1<nx;x++){ if(id(x,y,z)<0 && id(x-1,y,z)<0 && id(x,y-1,z)<0 && id(x,y,z-1)<0) continue; 
      float a=g(x,y,z); int s=a<0;
      { int t=g(x+1,y,z)<0; if(s!=t){ int p=id(x,y-1,z-1),q=id(x,y,z-1),r=id(x,y,z),u=id(x,y-1,z); if(s) Q4(p,q,r,u) else Q4(u,r,q,p) } }
      { int t=g(x,y+1,z)<0; if(s!=t){ int p=id(x-1,y,z-1),q=id(x,y,z-1),r=id(x,y,z),u=id(x-1,y,z); if(s) Q4(u,r,q,p) else Q4(p,q,r,u) } }
      { int t=g(x,y,z+1)<0; if(s!=t){ int p=id(x-1,y-1,z),q=id(x,y-1,z),r=id(x,y,z),u=id(x-1,y,z); if(s) Q4(p,q,r,u) else Q4(u,r,q,p) } } }
  free(G);free(I);free(act);
  if(newton>0){ 
    #pragma omp parallel
    { Cand c;cand_init(&c);
      #pragma omp for schedule(dynamic,512)
      for(int i=0;i<nv;i++){ float*p=M->V+3*i; float b[6]={p[0]-h,p[1]-h,p[2]-h,p[0]+h,p[1]+h,p[2]+h}; cand_build(&F,&c,b,2*h); float o[3]={p[0],p[1],p[2]};
        for(int it=0;it<newton;it++){ float e=0.25f*h; float f=field_eval(&F,&c,p[0],p[1],p[2]);
          float gx=field_eval(&F,&c,p[0]+e,p[1],p[2])-field_eval(&F,&c,p[0]-e,p[1],p[2]);
          float gy=field_eval(&F,&c,p[0],p[1]+e,p[2])-field_eval(&F,&c,p[0],p[1]-e,p[2]);
          float gz=field_eval(&F,&c,p[0],p[1],p[2]+e)-field_eval(&F,&c,p[0],p[1],p[2]-e);
          gx/=2*e;gy/=2*e;gz/=2*e; float gg=gx*gx+gy*gy+gz*gz; if(gg<0.05f)break; float s=f/gg; 
          float mx=0.5f*h; if(s*sqrtf(gg)>mx)s=mx/sqrtf(gg); if(s*sqrtf(gg)<-mx)s=-mx/sqrtf(gg); p[0]-=gx*s;p[1]-=gy*s;p[2]-=gz*s; }
        float dx=p[0]-o[0],dy=p[1]-o[1],dz=p[2]-o[2]; float dd=sqrtf(dx*dx+dy*dy+dz*dz); if(dd>0.6f*h){ float s=0.6f*h/dd; p[0]=o[0]+dx*s;p[1]=o[1]+dy*s;p[2]=o[2]+dz*s; } }
      cand_free(&c); } }
  M->nv=nv;M->nq=nq; return M; }
int mesh_nv(void*m){return ((Mesh*)m)->nv;} int mesh_nq(void*m){return ((Mesh*)m)->nq;}
void mesh_copy(void*m,float*V,int*Q){ Mesh*M=m; memcpy(V,M->V,12L*M->nv);memcpy(Q,M->Q,16L*M->nq);free(M->V);free(M->Q);free(M);}

// 顶点属性：材质混合权重(nm 个)、最近的链、沿链参数、绕轴角、当地半径
void sdf_attr(const float*seg,const int*oi,const float*of,int nop,const float*poly,const float*P,int n,float band,int nm,float*mat,int*cid,float*T,float*PH,float*R){
  Field F=mk(seg,oi,of,nop,poly);
  #pragma omp parallel
  { Cand c;cand_init(&c);
    #pragma omp for schedule(dynamic,256)
    for(int i=0;i<n;i++){ float x=P[3*i],y=P[3*i+1],z=P[3*i+2]; float b[6]={x,y,z,x,y,z}; cand_build(&F,&c,b,band); float f=BIG,base=BIG; float*m=mat+(long)nm*i; for(int q=0;q<nm;q++)m[q]=0; cid[i]=-1;T[i]=PH[i]=R[i]=0;
      for(int j=0;j<c.nop;j++){ int o=c.op[j]; const int*O=oi+o*OI; const float*Of=of+o*OF; if(O[0]==2){base=f;continue;}
        float g=BIG,bph=0,bt=0,br=0; if(O[0]==3) g=plate_d(&F,O,Of,base,x,y,z); else if(O[0]==4) g=loft_d(seg,O[1],O[2],Of[1],x,y,z,&bph,&bt,&br); else { int b; chain_d(seg,c.segs+c.s0[j],c.sn[j],Of[1],O[0]==5?Of:0,x,y,z,&b); g=O[0]==5?shard_d(seg+b*SF,Of,x,y,z,&bph,&bt,&br):seg_d(seg+b*SF,Of[1],x,y,z,&bph,&bt,&br); }
        if(O[0]==1){ f=smax(f,-g,Of[0]); if(O[3]>=0 && -g>f-0.3f*Of[0]-0.05f){ float w=0.8f; for(int q=0;q<nm;q++)m[q]*=1-w; m[O[3]]+=w; } continue; }
        float k=Of[0]>1e-3f?Of[0]:1e-3f; float w=0.5f+0.5f*(f-g)/k; if(w<0)w=0;if(w>1)w=1; f=smin(f,g,Of[0]);
        if(O[3]>=0){ for(int q=0;q<nm;q++)m[q]*=1-w; m[O[3]]+=w; }
        if(w>0.5f&&(O[0]==0||O[0]==5)){cid[i]=o;T[i]=bt;PH[i]=bph;R[i]=br;} } }
    cand_free(&c); } }

// ---------------- 光栅：正交投影，出深度和面号/重心 ----------------
void raster(const float*S,int nv,const int*Q,int nq,int W,int H,float*Z,int*TID,float*B){
  // S: 每顶点屏幕 x,y 和深度 z（小=近）
  long N=(long)W*H; for(long i=0;i<N;i++){Z[i]=1e30f; if(TID)TID[i]=-1;}
  int nt=omp_get_max_threads(); 
  #pragma omp parallel num_threads(nt)
  { int id=omp_get_thread_num(); int y0=(long)H*id/nt,y1=(long)H*(id+1)/nt;
    for(long f=0;f<(long)nq*2;f++){ const int*q=Q+4*(f/2); int a=q[0],b=(f&1)?q[2]:q[1],c=(f&1)?q[3]:q[2]; if((f&1)&&q[3]==q[2]) continue;
      const float*A=S+3*a,*Bv=S+3*b,*C=S+3*c; float mny=fminf(A[1],fminf(Bv[1],C[1])),mxy=fmaxf(A[1],fmaxf(Bv[1],C[1])); int iy0=(int)ceilf(mny-0.5f),iy1=(int)floorf(mxy-0.5f); if(iy0<y0)iy0=y0; if(iy1>=y1)iy1=y1-1; if(iy0>iy1)continue;
      float mnx=fminf(A[0],fminf(Bv[0],C[0])),mxx=fmaxf(A[0],fmaxf(Bv[0],C[0])); int ix0=(int)ceilf(mnx-0.5f),ix1=(int)floorf(mxx-0.5f); if(ix0<0)ix0=0; if(ix1>=W)ix1=W-1; if(ix0>ix1)continue;
      float ar=(Bv[0]-A[0])*(C[1]-A[1])-(Bv[1]-A[1])*(C[0]-A[0]); if(fabsf(ar)<1e-12f)continue; float ia=1/ar;
      for(int y=iy0;y<=iy1;y++){ float py=y+0.5f; for(int x=ix0;x<=ix1;x++){ float px=x+0.5f; float w1=((px-A[0])*(C[1]-A[1])-(py-A[1])*(C[0]-A[0]))*ia; float w2=((Bv[0]-A[0])*(py-A[1])-(Bv[1]-A[1])*(px-A[0]))*ia; float w0=1-w1-w2; if(w0<-1e-5f||w1<-1e-5f||w2<-1e-5f)continue;
          float z=w0*A[2]+w1*Bv[2]+w2*C[2]; long p=(long)y*W+x; if(z<Z[p]){Z[p]=z; if(TID){TID[p]=(int)f; B[2*p]=w1;B[2*p+1]=w2;}} } } } } }

// 逐顶点 AO：从 nd 个方向各打一张深度图；返回 可见方向的余弦加权占比（两种偏置：近、远）
void vertex_ao(const float*V,const float*Nn,int nv,const int*Q,int nq,const float*D,int nd,int R,float bias,float*out){
  float mn[3]={1e30f,1e30f,1e30f},mx[3]={-1e30f,-1e30f,-1e30f}; for(int i=0;i<nv;i++)for(int k=0;k<3;k++){ if(V[3*i+k]<mn[k])mn[k]=V[3*i+k]; if(V[3*i+k]>mx[k])mx[k]=V[3*i+k]; }
  float c[3]={(mn[0]+mx[0])/2,(mn[1]+mx[1])/2,(mn[2]+mx[2])/2}; float rad=0; for(int k=0;k<3;k++)rad+=(mx[k]-mn[k])*(mx[k]-mn[k]); rad=sqrtf(rad)/2*1.01f;
  float*S=malloc(12L*nv),*Z=malloc(4L*R*R); double*sw=calloc(nv,8),*sv=calloc(nv,8); float sc=R/(2*rad);
  for(int d=0;d<nd;d++){ float dx=D[3*d],dy=D[3*d+1],dz=D[3*d+2]; float ux,uy,uz; if(fabsf(dz)<0.9f){ux=-dy;uy=dx;uz=0;}else{ux=0;uy=-dz;uz=dy;} float l=sqrtf(ux*ux+uy*uy+uz*uz);ux/=l;uy/=l;uz/=l; float vx=dy*uz-dz*uy,vy=dz*ux-dx*uz,vz=dx*uy-dy*ux;
    #pragma omp parallel for
    for(int i=0;i<nv;i++){ float x=V[3*i]-c[0],y=V[3*i+1]-c[1],z=V[3*i+2]-c[2]; S[3*i]=(x*ux+y*uy+z*uz)*sc+R/2.0f; S[3*i+1]=(x*vx+y*vy+z*vz)*sc+R/2.0f; S[3*i+2]=-(x*dx+y*dy+z*dz); }
    raster(S,nv,Q,nq,R,R,Z,0,0);
    #pragma omp parallel for
    for(int i=0;i<nv;i++){ float cs=Nn[3*i]*dx+Nn[3*i+1]*dy+Nn[3*i+2]*dz; if(cs<=0.02f)continue; float px=S[3*i]+0,py=S[3*i+1]; 
      // 沿法线抬一点再比
      float ox=(Nn[3*i]*ux+Nn[3*i+1]*uy+Nn[3*i+2]*uz)*bias*sc,oy=(Nn[3*i]*vx+Nn[3*i+1]*vy+Nn[3*i+2]*vz)*bias*sc; float zz=S[3*i+2]-cs*bias-bias*0.5f; int ix=(int)(px+ox),iy=(int)(py+oy); if(ix<0||iy<0||ix>=R||iy>=R){sw[i]+=cs;sv[i]+=cs;continue;}
      sw[i]+=cs; if(zz<=Z[(long)iy*R+ix]+1.0f/sc)sv[i]+=cs; } }
  for(int i=0;i<nv;i++)out[i]=sw[i]>0?(float)(sv[i]/sw[i]):0; free(S);free(Z);free(sw);free(sv); }

// 面光软阴影：对 nd 个抖动过的方向各打一张深度图（只盖住要着色的点，分辨率跟着机位走），P 各点双线性比深度后取平均
void soft_shadow(const float*V,int nv,const int*Q,int nq,const float*P,int np,const float*D,int nd,int R,float kmax,float bias,float*out){
  float*S=malloc(12L*nv),*Z=malloc(4L*R*R); for(int i=0;i<np;i++)out[i]=0;
  for(int d=0;d<nd;d++){ float dx=D[3*d],dy=D[3*d+1],dz=D[3*d+2]; float ux,uy,uz; if(fabsf(dz)<0.9f){ux=-dy;uy=dx;uz=0;}else{ux=0;uy=-dz;uz=dy;} float l=sqrtf(ux*ux+uy*uy+uz*uz);ux/=l;uy/=l;uz/=l; float vx=dy*uz-dz*uy,vy=dz*ux-dx*uz,vz=dx*uy-dy*ux;
    float x0=1e30f,x1=-1e30f,y0=1e30f,y1=-1e30f;
    #pragma omp parallel for reduction(min:x0,y0) reduction(max:x1,y1)
    for(int i=0;i<np;i++){ const float*p=P+3*i; float a=p[0]*ux+p[1]*uy+p[2]*uz,b=p[0]*vx+p[1]*vy+p[2]*vz; if(a<x0)x0=a; if(a>x1)x1=a; if(b<y0)y0=b; if(b>y1)y1=b; }
    float ext=fmaxf(x1-x0,y1-y0)+4; float k=(R-4)/ext; if(k>kmax)k=kmax; float cx=(x0+x1)/2,cy=(y0+y1)/2;
    #pragma omp parallel for
    for(int i=0;i<nv;i++){ float x=V[3*i],y=V[3*i+1],z=V[3*i+2]; S[3*i]=(x*ux+y*uy+z*uz-cx)*k+R/2.0f; S[3*i+1]=(x*vx+y*vy+z*vz-cy)*k+R/2.0f; S[3*i+2]=-(x*dx+y*dy+z*dz); }
    raster(S,nv,Q,nq,R,R,Z,0,0);
    #pragma omp parallel for
    for(int i=0;i<np;i++){ const float*p=P+3*i; float a=(p[0]*ux+p[1]*uy+p[2]*uz-cx)*k+R/2.0f-.5f,b=(p[0]*vx+p[1]*vy+p[2]*vz-cy)*k+R/2.0f-.5f,z=-(p[0]*dx+p[1]*dy+p[2]*dz)-bias; int ix=(int)floorf(a),iy=(int)floorf(b); float fx=a-ix,fy=b-iy,s=0;
      for(int j=0;j<2;j++)for(int g=0;g<2;g++){ int X=ix+g,Y=iy+j; if(X<0)X=0; if(X>=R)X=R-1; if(Y<0)Y=0; if(Y>=R)Y=R-1; if(z<Z[(long)Y*R+X])s+=(g?fx:1-fx)*(j?fy:1-fy); }
      out[i]+=s/nd; } }
  free(S);free(Z); }

// 拉普拉斯平滑：x、y、z 各占一个线程
void lap_smooth(float*V,int nv,const int*Q,int nq,int it,float lam){
  float*dg=calloc(nv,4); for(long i=0;i<4L*nq;i++) dg[Q[i]]+=2;
  #pragma omp parallel for num_threads(3)
  for(int k=0;k<3;k++){ float*S=malloc(4L*nv);
    for(int t=0;t<it;t++){ memset(S,0,4L*nv);
      for(long f=0;f<nq;f++){ const int*q=Q+4*f; float a=V[3L*q[0]+k],b=V[3L*q[1]+k],c=V[3L*q[2]+k],d=V[3L*q[3]+k]; S[q[0]]+=b+d; S[q[1]]+=a+c; S[q[2]]+=b+d; S[q[3]]+=a+c; }
      for(int i=0;i<nv;i++) if(dg[i]>0) V[3L*i+k]+=(S[i]/dg[i]-V[3L*i+k])*lam; }
    free(S); }
  free(dg); }
