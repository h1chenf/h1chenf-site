// 大壳的内核：一只蛋形的壳，照龟裂纹切成片，挖掉豁口和裂缝，再出网格。
// 形状全由 Python 那边给：竖着的外形表、绕一圈的几张图（挖哪里、哪里鼓起来、缝线在哪）、龟裂的种子点。
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define BIG 1e6f
typedef struct { // 一层龟裂：种子点按格子放好
  const float*P; const int*start; const int*idx; float org[3],cell; int dim[3]; } Seeds;
typedef struct {
  const float*prof; int np; float z0,dz;            // 外形：每一行 cx cy a b
  const float*map; int nphi,nz; float mz0,mdz;      // 绕一圈的图：每格 5 个数：挖(正=挖掉) 鼓 缝(离缝线多远) 薄 宽(附近的缺口最宽处的一半)
  Seeds big,small; const float*binfo; const float*sinfo; // 每片：抬高、挖不挖(种子那儿的 挖)、碎不碎、随机
  float thick; } Husk;
typedef struct { float d,skin,crack,cut,phi,seam; int plate; } Hit;

static inline float hashf(int x,int y,int z,int s){ uint32_t h=(uint32_t)x*374761393u+(uint32_t)y*668265263u+(uint32_t)z*2147483647u+(uint32_t)s*1274126177u; h=(h^(h>>13))*1274126177u; h^=h>>16; return (h&0xffffff)/16777215.0f; }
static inline float pairf(int a,int b,int s){ return a<b?hashf(a,b,7,s):hashf(b,a,7,s); }
static float vnoise(float x,float y,float z,int s){ // -1..1
  float fx=floorf(x),fy=floorf(y),fz=floorf(z); int i=(int)fx,j=(int)fy,k=(int)fz; float u=x-fx,v=y-fy,w=z-fz; u=u*u*u*(u*(u*6-15)+10); v=v*v*v*(v*(v*6-15)+10); w=w*w*w*(w*(w*6-15)+10);
  #define H(a,b,c) hashf(i+a,j+b,k+c,s)
  float r=((H(0,0,0)*(1-u)+H(1,0,0)*u)*(1-v)+(H(0,1,0)*(1-u)+H(1,1,0)*u)*v)*(1-w)+((H(0,0,1)*(1-u)+H(1,0,1)*u)*(1-v)+(H(0,1,1)*(1-u)+H(1,1,1)*u)*v)*w; return r*2-1; }
static float fbm(float x,float y,float z,int s,int oct){ float a=.5f,r=0; for(int o=0;o<oct;o++){ r+=a*vnoise(x,y,z,s+o*17); a*=.5f; x=x*2.03f+3.1f; y=y*2.03f+1.7f; z=z*2.03f+5.3f; } return r; }
static inline float ss(float a,float b,float x){ float t=(x-a)/(b-a); t=t<0?0:t>1?1:t; return t*t*(3-2*t); }

static void nearest(const Seeds*S,const float*p,int K,int*id,float*d2){ // 最近的 K 个种子，近的在前
  int c[3]; for(int a=0;a<3;a++) c[a]=(int)floorf((p[a]-S->org[a])/S->cell);
  for(int R=1;R<=3;R++){ for(int q=0;q<K;q++){ id[q]=-1; d2[q]=BIG; }
    for(int k=c[2]-R;k<=c[2]+R;k++) if(k>=0&&k<S->dim[2]) for(int j=c[1]-R;j<=c[1]+R;j++) if(j>=0&&j<S->dim[1]) for(int i=c[0]-R;i<=c[0]+R;i++) if(i>=0&&i<S->dim[0]){ int g=(k*S->dim[1]+j)*S->dim[0]+i;
      for(int q=S->start[g];q<S->start[g+1];q++){ int n=S->idx[q]; const float*s=S->P+3*n; float x=p[0]-s[0],y=p[1]-s[1],z=p[2]-s[2],e=x*x+y*y+z*z; if(e>=d2[K-1]) continue; int t=K-1; while(t>0&&d2[t-1]>e){ d2[t]=d2[t-1]; id[t]=id[t-1]; t--; } d2[t]=e; id[t]=n; } }
    if(id[2]>=0&&d2[2]<S->cell*S->cell*R*R) break; } }
static inline float bis(const Seeds*S,int a,int b,float da,float db){ const float*p=S->P+3*a,*q=S->P+3*b; float x=p[0]-q[0],y=p[1]-q[1],z=p[2]-q[2]; return (db-da)/(2*sqrtf(x*x+y*y+z*z)+1e-6f); } // 离两片交界多远

static float base(const Husk*H,const float*p,float*phi){ // 没碎的时候的壳面，外正内负
  float t=(p[2]-H->z0)/H->dz; if(t<0)t=0; if(t>H->np-1.001f)t=H->np-1.001f; int i=(int)t; float u=t-i; const float*A=H->prof+4*i,*B=A+4; float v[4],g[4]; for(int k=0;k<4;k++){ v[k]=A[k]+(B[k]-A[k])*u; g[k]=(B[k]-A[k])/H->dz; if(g[k]>3)g[k]=3; if(g[k]<-3)g[k]=-3; }
  float x=p[0]-v[0],y=p[1]-v[1],a=v[2],b=v[3],r=sqrtf(x*x/(a*a)+y*y/(b*b))+1e-6f; *phi=atan2f(x/a,-y/b);
  float R=r>1.5f?1.5f:r,gx=x/(a*a*r),gy=y/(b*b*r),gz=-(x*g[0]/(a*a)+y*g[1]/(b*b))/r-(x*x/(a*a)*g[2]/a+y*y/(b*b)*g[3]/b)/(r*r)*R; float d=(r-1)/sqrtf(gx*gx+gy*gy+gz*gz); // 离得远时不让坡度把距离压没
  float top=p[2]-(H->z0+(H->np-1)*H->dz); return top>0?(d>top?d:top):d; }
static void look(const Husk*H,float phi,float z,float*o){ // 查绕一圈的图
  float u=(phi/6.2831853f+.5f)*H->nphi-.5f,v=(z-H->mz0)/H->mdz; if(v<0)v=0; if(v>H->nz-1.001f)v=H->nz-1.001f; int i=(int)floorf(u),j=(int)v; float a=u-i,b=v-j; int i0=((i%H->nphi)+H->nphi)%H->nphi,i1=(i0+1)%H->nphi; const float*M=H->map;
  for(int k=0;k<5;k++) o[k]=(M[5*(j*H->nphi+i0)+k]*(1-a)+M[5*(j*H->nphi+i1)+k]*a)*(1-b)+(M[5*((j+1)*H->nphi+i0)+k]*(1-a)+M[5*((j+1)*H->nphi+i1)+k]*a)*b; }

typedef struct { float d,phi,m[5],e,e3,s,s2,se,t; int I[5],J[3],lead; float D[5],E[3]; } Near;
#define LEAD(i) ((int)(H->binfo[5*(i)+4]))
static void around(const Husk*H,const float*p,Near*n){ // 这一点挨着哪几片、离裂纹多远
  n->d=base(H,p,&n->phi); look(H,n->phi,p[2],n->m);
  float w[3]; for(int a=0;a<3;a++) w[a]=p[a]+.42f*vnoise(p[0]*.55f+11*a,p[1]*.55f,p[2]*.55f,31+a)+.10f*vnoise(p[0]*2.3f,p[1]*2.3f+7*a,p[2]*2.3f,41+a)+.035f*vnoise(p[0]*7.f,p[1]*7.f+7*a,p[2]*7.f,45+a); // 裂纹别走直线
  nearest(&H->big,w,5,n->I,n->D); nearest(&H->small,w,3,n->J,n->E); int*I=n->I,*J=n->J,l=LEAD(I[0]),A=-1; n->lead=l; n->e=n->e3=9; n->s=n->s2=0; float eb=9;
  for(int k=1;k<5;k++) if(I[k]>=0){ int q=LEAD(I[k]); if(q==l) continue; float e=fmaxf(bis(&H->big,I[0],I[k],n->D[0],n->D[k]),0); if(e<n->e){ if(A>=0&&A!=q){ n->e3=n->e; eb=A; } n->e=e; A=q; } else if(q!=A&&e<n->e3){ n->e3=e; eb=q; } }
  if(A>=0) n->s=pairf(l,A,3); if(A>=0&&n->e3<9) n->s2=pairf(A,(int)eb,4);
  n->se=fmaxf(bis(&H->small,J[0],J[1],n->E[0],n->E[1]),0); n->t=pairf(J[0],J[1],5); }
static inline float dots(const float*S,const float*p,int id,int s){ return (hashf(id,1,0,s)-.5f)*(p[0]-S[0])+(hashf(id,2,0,s)-.5f)*(p[1]-S[1])+(hashf(id,3,0,s)-.5f)*(p[2]-S[2]); } // 每块断面朝向各不一样
static inline float lift(const Husk*H,const Near*n,const float*p){ // 每片高低、歪斜各差一点，受光才不一样
  const float*bi=H->binfo+5*n->lead,*sp=H->big.P+3*n->lead; float tilt=.030f*((bi[2]-.5f)*2*(p[0]-sp[0])+(bi[3]-.5f)*2*(p[2]-sp[2])); return (bi[0]*.62f+tilt)*ss(0,.045f,n->e); }
static inline float swell(const float*p){ return .34f*fbm(p[0]*.13f,p[1]*.13f,p[2]*.13f,3,2)+.022f*fbm(p[0]*.8f,p[1]*.8f,p[2]*.8f,9,2); }

static float crumb(const float*p,float cell,int s){ // 断口上碎成一小块一小块的：每块凸凹、朝向都不一样
  float x=p[0]/cell,y=p[1]/cell,z=p[2]/cell; int i=(int)floorf(x),j=(int)floorf(y),k=(int)floorf(z); float best=BIG,r=0;
  for(int c=-1;c<=1;c++)for(int b=-1;b<=1;b++)for(int a=-1;a<=1;a++){ int u=i+a,v=j+b,w=k+c; float dx=x-u-hashf(u,v,w,s),dy=y-v-hashf(u,v,w,s+1),dz=z-w-hashf(u,v,w,s+2),e=dx*dx+dy*dy+dz*dz; if(e<best){ best=e; r=(hashf(u,v,w,s+3)-.5f)+.9f*((hashf(u,v,w,s+4)-.5f)*dx+(hashf(u,v,w,s+5)-.5f)*dy+(hashf(u,v,w,s+6)-.5f)*dz); } }
  return r*cell; }
static inline float along(const float*p){ return 1+.75f*vnoise(p[0]*.85f,p[1]*.85f,p[2]*.85f,65); } // 顺着一条缝走，有的地方宽有的地方窄

static Hit field(const Husk*H,const float*p){
  Hit h; Near n; around(H,p,&n); const float*m=n.m; float d=n.d; h.phi=n.phi; h.plate=n.lead;
  float s=n.s, node=ss(.55f,.04f,n.e3)*ss(.25f,.95f,n.s2+.5f*s); // 三片碰头的地方豁开；细的缝模型里不挖，画在贴图上
  float wide=(.050f*ss(.74f,1,s)+.100f*node)*along(p), deep=wide<.036f?0:(.06f+.30f*s*s+.16f*node)*(1-ss(wide*.55f,wide,n.e));
  float out=d-(m[1]+lift(H,&n,p)+swell(p)-deep); // 外皮
  float thick=H->thick*m[3]*(1+.22f*fbm(p[0]*.4f,p[1]*.4f,p[2]*.4f,71,3)); float in=d-m[1]*.6f+thick+.10f*fbm(p[0]*1.6f,p[1]*1.6f,p[2]*1.6f,77,3); // 里皮
  // 挖：沿着片的边断开，再啃掉几小块；断面一块一块的，朝向都不同
  float a0=n.D[0],W=0,C=0; for(int k=0;k<3;k++) if(n.I[k]>=0){ float q=expf(-(sqrtf(n.D[k])-sqrtf(a0))/.07f); W+=q; C+=q*H->binfo[5*n.I[k]+1]; } C/=W;
  float a1=n.E[0],W2=0,C2=0,F=0; for(int k=0;k<3;k++) if(n.J[k]>=0){ float q=expf(-(sqrtf(n.E[k])-sqrtf(a1))/.035f); int j=n.J[k]; W2+=q; C2+=q*H->sinfo[4*j+1]; F+=q*(.30f*(H->sinfo[4*j+2]-.5f)+.55f*dots(H->small.P+3*j,p,j,91)); } C2/=W2; F/=W2; if(fabsf(m[0])<1.1f) F+=.62f*crumb(p,.42f,131)+.45f*crumb(p,.17f,141);
  float far=ss(.4f,2.2f,fabsf(m[0])), c=m[0]*.34f+(C*.26f+C2*.40f)*(1-far)+m[0]*.66f*far+F+.05f*fbm(p[0]*3.1f,p[1]*3.1f,p[2]*3.1f,55,2)+.10f*(d/H->thick+.5f)*vnoise(p[0]*.35f,p[1]*.35f,p[2]*.35f,57);
  float core=m[0]-.55f*m[4]+F*.5f; if(core>c) c=core; // 窄的地方也要断得开
  float slit=-m[0]-.9f; if(m[0]<-.9f&&c>-.02f) c=fminf(c,-.02f+slit*0); // 离豁口远的地方别凭空掉一块
  float gap=.10f+.07f*vnoise(p[0]*.8f,p[1]*.8f,p[2]*.8f,61)-m[2]; if(gap>c) c=gap; // 缝住的那道，是一条细口子
  float pit=n.s2>.70f?(.06f+.20f*ss(.70f,1,n.s2))*along(p)-n.e3:-1; if(pit>c&&m[2]>.9f&&m[0]<-.6f&&p[2]>1.5f) c=pit; // 三片碰头的地方有的掉了一块，透了：外头看是个黑点，里头看漏一点光
  h.cut=c; float f=out>-in?out:-in; if(c>f) f=c; h.d=f; h.skin=-out; h.crack=deep; h.seam=m[2]; return h; }

void husk_tex(const Husk*H,const float*P,const float*N,int n,float*out){ // 贴图用。给没碎的壳面上的点和朝向，出：起伏(米) 缝有多黑 片的编号 细片的编号 缺口 掉釉 离大缝多远
  #pragma omp parallel for schedule(dynamic,1024)
  for(int i=0;i<n;i++){ float p[3]; Near a; float up=0; for(int k=0;k<2;k++){ for(int c=0;c<3;c++) p[c]=P[3*i+c]+N[3*i+c]*up; around(H,p,&a); up=a.m[1]+swell(p); }
    float s=a.s,node=ss(.42f,.03f,a.e3)*ss(.25f,.95f,a.s2+.5f*s), w=(.011f+.025f*s*s+.095f*node)*along(p), dark=(1-ss(w*.45f,w,a.e))*(.40f+.60f*fmaxf(ss(.1f,.6f,s),node));
    float near=fmaxf(ss(1.5f,.1f,a.m[2]),ss(1.4f,.0f,-a.m[0])); // 缝线和豁口旁边碎得细
    float t=a.t+.42f*near+.34f*expf(-a.e/.32f)-.13f, w2=.012f+.020f*ss(.7f,1.2f,t), fine=t>.66f?ss(.66f,1.0f,t)*(1-ss(w2*.5f,w2,a.se)):0;
    float r=H->sinfo[4*a.J[0]+3], chip=ss(.10f,.0f,fminf(a.e,a.se)-.04f)*0+((r<.025f+.17f*near)?ss(.0f,.05f,a.se-.015f):0); // 掉了釉的小片
    float hgt=lift(H,&a,p)-.010f*expf(-a.e/.03f)-.024f*dark-.008f*fine-.014f*chip+.0015f*vnoise(p[0]*9,p[1]*9,p[2]*9,83)+.008f*(2*H->sinfo[4*a.J[0]+2]-1)*near;
    float*o=out+7*(long)i; o[0]=hgt; o[1]=fmaxf(dark,.75f*fine); o[2]=a.lead; o[3]=a.J[0]; o[4]=a.m[0]; o[5]=chip; o[6]=a.e; } }

void husk_eval(const Husk*H,const float*P,int n,float*out){ // 每点：d skin crack cut phi seam plate
  #pragma omp parallel for schedule(dynamic,1024)
  for(int i=0;i<n;i++){ Hit h=field(H,P+3*i); float*o=out+7*(long)i; o[0]=h.d;o[1]=h.skin;o[2]=h.crack;o[3]=h.cut;o[4]=h.phi;o[5]=h.seam;o[6]=h.plate; } }
void husk_base(const Husk*H,const float*P,int n,float*out){
  #pragma omp parallel for
  for(int i=0;i<n;i++) out[2*i]=base(H,P+3*i,out+2*i+1); }

typedef struct { float*V; int*Q; long nv,nq; } Mesh;
void* husk_mesh(const Husk*H,const float*org,const int*dim,float h){ // 表面网：每个有面的格子放一个点
  long nx=dim[0],ny=dim[1],nz=dim[2],N=nx*ny*nz; const int B=8; float*G=malloc(4*N); long bx=(nx+B-1)/B,by=(ny+B-1)/B,bz=(nz+B-1)/B; uint8_t*act=calloc(bx*by*bz,1);
  #pragma omp parallel for collapse(3) schedule(dynamic,16)
  for(long k=0;k<bz;k++)for(long j=0;j<by;j++)for(long i=0;i<bx;i++){ float c[3]={org[0]+(i*B+B*.5f)*h,org[1]+(j*B+B*.5f)*h,org[2]+(k*B+B*.5f)*h},phi,d=base(H,c,&phi); int on=d<1.7f+B*h&&d>-H->thick*1.7f-1.0f-B*h; act[(k*by+j)*bx+i]=on;
    for(long z=k*B;z<(k+1)*B&&z<nz;z++)for(long y=j*B;y<(j+1)*B&&y<ny;y++)for(long x=i*B;x<(i+1)*B&&x<nx;x++){ float p[3]={org[0]+x*h,org[1]+y*h,org[2]+z*h}; G[(z*ny+y)*nx+x]=on?field(H,p).d:1; } }
  int*I=malloc(4*N); long*cnt=calloc(nz+1,sizeof(long));
  #define g(x,y,z) G[((z)*ny+(y))*nx+(x)]
  #define id(x,y,z) I[((z)*ny+(y))*nx+(x)]
  #define ON(x,y,z) act[(((z)/B)*by+((y)/B))*bx+((x)/B)]
  #pragma omp parallel for schedule(dynamic,4)
  for(long z=0;z<nz;z++){ long c=0; for(long y=0;y<ny;y++)for(long x=0;x<nx;x++){ id(x,y,z)=-1; if(x+1>=nx||y+1>=ny||z+1>=nz) continue; if(!ON(x,y,z)&&!ON(x+1,y+1,z+1)&&!ON(x+1,y,z)&&!ON(x,y+1,z)&&!ON(x,y,z+1)) continue; int m=0; for(int q=0;q<8;q++) m|=(g(x+(q&1),y+((q>>1)&1),z+(q>>2))<0)<<q; if(m&&m!=255) id(x,y,z)=(int)c++; } cnt[z+1]=c; }
  for(long z=0;z<nz;z++) cnt[z+1]+=cnt[z];
  Mesh*M=calloc(1,sizeof(Mesh)); M->nv=cnt[nz]; M->V=malloc(12*(M->nv+1));
  #pragma omp parallel for schedule(dynamic,4)
  for(long z=0;z<nz;z++)for(long y=0;y<ny;y++)for(long x=0;x<nx;x++){ if(id(x,y,z)<0) continue; id(x,y,z)+=(int)cnt[z]; float v[8]; for(int q=0;q<8;q++) v[q]=g(x+(q&1),y+((q>>1)&1),z+(q>>2));
    static const int E[12][2]={{0,1},{2,3},{4,5},{6,7},{0,2},{1,3},{4,6},{5,7},{0,4},{1,5},{2,6},{3,7}}; float s[3]={0,0,0}; int c=0;
    for(int q=0;q<12;q++){ int a=E[q][0],b=E[q][1]; if((v[a]<0)==(v[b]<0)) continue; float t=v[a]/(v[a]-v[b]); s[0]+=(a&1)+t*((b&1)-(a&1)); s[1]+=((a>>1)&1)+t*(((b>>1)&1)-((a>>1)&1)); s[2]+=(a>>2)+t*((b>>2)-(a>>2)); c++; }
    float*o=M->V+3*(long)id(x,y,z); o[0]=org[0]+(x+s[0]/c)*h; o[1]=org[1]+(y+s[1]/c)*h; o[2]=org[2]+(z+s[2]/c)*h; }
  long cap=M->nv*2+16; M->Q=malloc(16*cap); long nq=0;
  #define Q4(a,b,c,d) { if(nq<cap&&a>=0&&b>=0&&c>=0&&d>=0){ int*f_=M->Q+4*nq++; f_[0]=a;f_[1]=b;f_[2]=c;f_[3]=d; } }
  for(long z=1;z+1<nz;z++)for(long y=1;y+1<ny;y++)for(long x=1;x+1<nx;x++){ if(id(x,y,z)<0) continue; int s=g(x,y,z)<0;
    // 只看本格三条起始棱；它们两边的格子都一定有点
    if(s!=(g(x+1,y,z)<0)){ int p=id(x,y-1,z-1),q=id(x,y,z-1),r=id(x,y,z),u=id(x,y-1,z); if(s) Q4(p,q,r,u) else Q4(u,r,q,p) }
    if(s!=(g(x,y+1,z)<0)){ int p=id(x-1,y,z-1),q=id(x,y,z-1),r=id(x,y,z),u=id(x-1,y,z); if(s) Q4(u,r,q,p) else Q4(p,q,r,u) }
    if(s!=(g(x,y,z+1)<0)){ int p=id(x-1,y-1,z),q=id(x,y-1,z),r=id(x,y,z),u=id(x-1,y,z); if(s) Q4(p,q,r,u) else Q4(u,r,q,p) } }
  M->nq=nq; free(G);free(I);free(act);free(cnt); return M; }
long mesh_nv(void*m){ return ((Mesh*)m)->nv; } long mesh_nq(void*m){ return ((Mesh*)m)->nq; }
void mesh_copy(void*m,float*V,int*Q){ Mesh*M=m; memcpy(V,M->V,12*M->nv); memcpy(Q,M->Q,16*M->nq); free(M->V); free(M->Q); free(M); }
