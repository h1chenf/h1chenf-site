// 走线的底子：描边线追成折线、按形体排线、把折线画成有粗细有起收的笔。
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
static inline int imax(int a,int b){return a>b?a:b;} static inline int imin(int a,int b){return a<b?a:b;}
static uint32_t rs=1; static inline float rnd(){ rs^=rs<<13; rs^=rs>>17; rs^=rs<<5; return (rs&0xffffff)/16777216.f; }
// 细线图 → 折线：能直着走就直着走，过岔口不断
int trace(const uint8_t*m,int W,int H,int minlen,float*X,float*Y,int*off,int maxp,int maxl){
  uint8_t*v=(uint8_t*)calloc((size_t)W*H,1); int*q=(int*)malloc(sizeof(int)*(size_t)(W*2+H*2+200000)); int np=0,nl=0; off[0]=0;
  static const int dx[8]={1,1,0,-1,-1,-1,0,1},dy[8]={0,1,1,1,0,-1,-1,-1};
  for(int pass=0;pass<2;pass++) for(int y=1;y<H-1;y++) for(int x=1;x<W-1;x++){ int i=y*W+x; if(!m[i]||v[i]) continue; int deg=0; for(int k=0;k<8;k++) deg+=m[(y+dy[k])*W+x+dx[k]]&&!v[(y+dy[k])*W+x+dx[k]]; if(pass==0&&deg!=1) continue;
    int st=np; int cx=x,cy=y; float ux=0,uy=0; int n0=0; v[i]=1; if(np>=maxp-4||nl>=maxl-2) goto end; X[np]=x;Y[np++]=y;
    for(int side=0;side<2;side++){ if(side==1){ if(pass==0) break; /* 环或中段：反过来接另一头 */ int n=np-st; for(int a=0;a<n/2;a++){ float t=X[st+a];X[st+a]=X[st+n-1-a];X[st+n-1-a]=t; t=Y[st+a];Y[st+a]=Y[st+n-1-a];Y[st+n-1-a]=t; } cx=x;cy=y; ux=uy=0; if(n>3){ ux=X[st+n-1]-X[st+n-4]; uy=Y[st+n-1]-Y[st+n-4]; float l=sqrtf(ux*ux+uy*uy)+1e-6f; ux/=l;uy/=l; } }
      for(;;){ int b=-1; float bs=-9; for(int k=0;k<8;k++){ int nx=cx+dx[k],ny=cy+dy[k]; if(nx<1||ny<1||nx>=W-1||ny>=H-1) continue; int j=ny*W+nx; if(!m[j]||v[j]) continue; float l=(k&1)?.7071f:1.f; float s=(ux==0&&uy==0)?((k&1)?0:.2f):(dx[k]*l*ux+dy[k]*l*uy)+((k&1)?0:.05f); if(s>bs){bs=s;b=k;} }
        if(b<0||(bs<-.3f&&n0>3)) break; cx+=dx[b];cy+=dy[b]; v[cy*W+cx]=1; if(np>=maxp-4) goto end; X[np]=cx;Y[np++]=cy; n0++; float l=(b&1)?.7071f:1.f; ux=ux*.72f+dx[b]*l*.28f; uy=uy*.72f+dy[b]*l*.28f; float q_=sqrtf(ux*ux+uy*uy)+1e-6f; ux/=q_;uy/=q_; } }
    if(np-st<minlen) np=st; else off[++nl]=np; }
  end: free(v);free(q); return nl; }
void smooth(float*X,float*Y,const int*off,int nl,float sig){ int r=(int)ceilf(sig*2.5f); float*w=(float*)malloc(sizeof(float)*(r+1)); for(int i=0;i<=r;i++) w[i]=expf(-.5f*i*i/(sig*sig)); int mx=0; for(int l=0;l<nl;l++) mx=imax(mx,off[l+1]-off[l]); float*A=(float*)malloc(sizeof(float)*mx*2),*B=A+mx;
  for(int l=0;l<nl;l++){ int a=off[l],n=off[l+1]-a; for(int i=0;i<n;i++){ int R=imin(r,imin(i,n-1-i)); float sx=X[a+i]*w[0],sy=Y[a+i]*w[0],sw=w[0]; for(int k=1;k<=R;k++){ sx+=(X[a+i-k]+X[a+i+k])*w[k]; sy+=(Y[a+i-k]+Y[a+i+k])*w[k]; sw+=2*w[k]; } A[i]=sx/sw;B[i]=sy/sw; } memcpy(X+a,A,sizeof(float)*n); memcpy(Y+a,B,sizeof(float)*n); } free(A);free(w); }
// 沿方向场排线：间距 sp（<=0 不排），同一块里走，碰到别的线就停
int hatch(int W,int H,const float*th,const int*rg,const float*sp,const float*ln,float minlen,float turn,float close_,uint32_t seed,float*X,float*Y,int*off,int maxp,int maxl){
  rs=seed|1; int N=W*H; uint8_t*A=(uint8_t*)calloc(N,1),*B=(uint8_t*)calloc(N,1); int np=0,nl=0; off[0]=0; int*perm=(int*)malloc(sizeof(int)*N); int M=0; for(int i=0;i<N;i++) if(sp[i]>0) perm[M++]=i; for(int i=M-1;i>0;i--){ int j=(int)(rnd()*(i+1)); if(j>i)j=i; int t=perm[i];perm[i]=perm[j];perm[j]=t; }
  int qc=1<<22; int*q=(int*)malloc(sizeof(int)*qc); int qh=0,qt=0; float*bx=(float*)malloc(sizeof(float)*40000),*by=bx+20000; int pi=0;
  while(1){ int s; if(qh!=qt){ s=q[qh]; qh=(qh+1)%qc; } else { while(pi<M&&B[perm[pi]]) pi++; if(pi>=M) break; s=perm[pi++]; }
    if(B[s]||sp[s]<=0) continue; int R=rg[s]; float L=ln[s]*(.65f+.7f*rnd()); float sx=s%W+.5f,sy=s/W+.5f; int nb=0,nf=0;
    for(int side=0;side<2;side++){ float x=sx,y=sy; float a=th[s]; float ux=cosf(a),uy=sinf(a); if(side){ux=-ux;uy=-uy;} float hx=ux,hy=uy; float half=L*.5f; float*ox=side?bx+10000:bx,*oy=side?by+10000:by; int n=0; float d=0;
      while(d<half&&n<9990){ x+=ux;y+=uy;d+=1; int ix=(int)x,iy=(int)y; if(ix<0||iy<0||ix>=W||iy>=H) break; int j=iy*W+ix; if(rg[j]!=R||sp[j]<=0||A[j]) break; ox[n]=x;oy[n++]=y; a=th[j]; float vx=cosf(a),vy=sinf(a); if(vx*ux+vy*uy<0){vx=-vx;vy=-vy;} if(vx*ux+vy*uy<turn) break; ux=ux*.6f+vx*.4f; uy=uy*.6f+vy*.4f; float l=sqrtf(ux*ux+uy*uy)+1e-6f; ux/=l;uy/=l; if(ux*hx+uy*hy<-.2f) break; }
      if(side) nb=n; else nf=n; }
    int n=nb+nf+1; if(n<minlen){ B[s]=1; continue; } if(np+n>=maxp||nl>=maxl-2) break; int st=np; for(int i=nb-1;i>=0;i--){ X[np]=bx[10000+i];Y[np++]=by[10000+i]; } X[np]=sx;Y[np++]=sy; for(int i=0;i<nf;i++){ X[np]=bx[i];Y[np++]=by[i]; } off[++nl]=np;
    for(int i=st;i<np;i+=1){ int ix=(int)X[i],iy=(int)Y[i]; float S=sp[iy*W+ix]; float ra=S*close_,rb=S*.97f; int r=(int)ceilf(rb); for(int b=-r;b<=r;b++) for(int c=-r;c<=r;c++){ int u=ix+c,w=iy+b; if(u<0||w<0||u>=W||w>=H) continue; int j=w*W+u; if(rg[j]!=R) continue; float d2=b*b+c*c; if(d2<=ra*ra) A[j]=1; if(d2<=rb*rb) B[j]=1; } }
    for(int i=st+2;i<np-2;i+=imax(2,(int)(sp[(int)Y[i]*W+(int)X[i]]))){ float ux=X[i+2]-X[i-2],uy=Y[i+2]-Y[i-2]; float l=sqrtf(ux*ux+uy*uy)+1e-6f; float S=sp[(int)Y[i]*W+(int)X[i]]*1.02f; for(int k=-1;k<=1;k+=2){ int u=(int)(X[i]-uy/l*S*k),w=(int)(Y[i]+ux/l*S*k); if(u<0||w<0||u>=W||w>=H) continue; int j=w*W+u; if(rg[j]==R&&!B[j]&&sp[j]>0){ int nt=(qt+1)%qc; if(nt!=qh){ q[qt]=j; qt=nt; } } } } }
  free(A);free(B);free(perm);free(q);free(bx); return nl; }
// 画：hw 半宽、rgb 每点颜色、al 不透明度；prof 横截面明暗表 32 档（-1..1），gl 顺着法向偏光（描金、丝线用）
void raster(float*im,int W,int H,const float*X,const float*Y,const int*off,int nl,const float*hw,const float*rgb,const float*al,const float*prof,float lx,float ly,float bev){
  for(int l=0;l<nl;l++) for(int i=off[l];i+1<off[l+1];i++){ float x0=X[i],y0=Y[i],x1=X[i+1],y1=Y[i+1]; float w=.5f*(hw[i]+hw[i+1]); if(w<=.02f) continue; float dx=x1-x0,dy=y1-y0,L2=dx*dx+dy*dy; if(L2<1e-8f) continue; float L=sqrtf(L2); float nx=-dy/L,ny=dx/L; float lit=nx*lx+ny*ly; int xa=imax(0,(int)floorf(fminf(x0,x1)-w-1)),xb=imin(W-1,(int)ceilf(fmaxf(x0,x1)+w+1)),ya=imax(0,(int)floorf(fminf(y0,y1)-w-1)),yb=imin(H-1,(int)ceilf(fmaxf(y0,y1)+w+1));
      int first=i==off[l],last=i+2==off[l+1];
      for(int y=ya;y<=yb;y++) for(int x=xa;x<=xb;x++){ float px=x+.5f-x0,py=y+.5f-y0; float t=(px*dx+py*dy)/L2; if((t<0&&!first)||(t>=1&&!last)) { if(t<-.5f/L||t>1+.5f/L) continue; } float tc=t<0?0:t>1?1:t; float ex=px-tc*dx,ey=py-tc*dy; float d=sqrtf(ex*ex+ey*ey); float c=w+.5f-d; if(c<=0) continue; if(c>1)c=1; if(w<.5f) c*=w*2; float s=(ex*nx+ey*ny)/(w+.35f); s=s<-1?-1:s>1?1:s; float k=prof[(int)((s+1)*15.5f)]*(1+bev*s*lit); float A=al[i]*c; if(!(t>=0&&t<1)) A*=1.f; float*p=im+(size_t)(y*W+x)*3; for(int e=0;e<3;e++){ float v=rgb[i*3+e]*k; p[e]=p[e]*(1-A)+v*A; } } } }
/* 宽的、一边陡一边缓的刀痕：同一个点取最深的那一下，接头处不起疙瘩 */
void rastmax(float*im,int W,int H,const float*X,const float*Y,const int*off,int nl,const float*hw,const float*val,const float*prof){
  for(int l=0;l<nl;l++) for(int i=off[l];i+1<off[l+1];i++){ float x0=X[i],y0=Y[i],dx=X[i+1]-x0,dy=Y[i+1]-y0,L2=dx*dx+dy*dy; if(L2<1e-8f) continue; float w0=hw[i],w1=hw[i+1],wm=w0>w1?w0:w1; if(wm<=.02f) continue; float L=sqrtf(L2),nx=-dy/L,ny=dx/L; int xa=imax(0,(int)floorf(fminf(x0,x0+dx)-wm-1)),xb=imin(W-1,(int)ceilf(fmaxf(x0,x0+dx)+wm+1)),ya=imax(0,(int)floorf(fminf(y0,y0+dy)-wm-1)),yb=imin(H-1,(int)ceilf(fmaxf(y0,y0+dy)+wm+1));
      for(int y=ya;y<=yb;y++) for(int x=xa;x<=xb;x++){ float px=x+.5f-x0,py=y+.5f-y0,t=(px*dx+py*dy)/L2,tc=t<0?0:t>1?1:t,ex=px-tc*dx,ey=py-tc*dy,d=sqrtf(ex*ex+ey*ey),w=w0+(w1-w0)*tc,c=w+.5f-d; if(c<=0) continue; if(c>1)c=1; if(w<.5f)c*=w*2; float s=(ex*nx+ey*ny)/(w+.35f); s=s<-1?-1:s>1?1:s; float q=(s+1)*15.5f; int k=(int)q; if(k>30)k=30; float pr=prof[k]+(prof[k+1]-prof[k])*(q-k); float v=(val[i]+(val[i+1]-val[i])*tc)*pr*c; float*p=im+(size_t)y*W+x; if(v>*p)*p=v; } } }
