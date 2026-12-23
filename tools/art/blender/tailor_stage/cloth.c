// 布：小步长 XPBD（每个小步只解一遍约束），带绑绳、钉子、地面、台面、身子（距离场）、风和自己碰自己。
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef struct {
  int frames, sub, npin, nring, ntri, self_every, nbox, grab_frames;
  float dt, g[3], damp, floor_z, floor_mu, thick, self_mu, col_mu;
  float wind[3], gust, gust_len, drag;
  int sd[3]; float so[3], sh; float cloth_col;   // 距离场
} P;
static float hsh(int x,int y,int z,int s){ uint32_t n=(uint32_t)x*374761393u+(uint32_t)y*668265263u+(uint32_t)z*2147483647u+(uint32_t)s*1274126177u; n=(n^(n>>13))*1274126177u; n^=n>>16; return (n&0xffffff)/8388607.5f-1.0f; }
static float vn(float x,float y,float z,int s){ int i=(int)floorf(x),j=(int)floorf(y),k=(int)floorf(z); float u=x-i,v=y-j,w=z-k; u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w); float r=0;
  for(int a=0;a<2;a++)for(int b=0;b<2;b++)for(int c=0;c<2;c++) r+=(a?u:1-u)*(b?v:1-v)*(c?w:1-w)*hsh(i+a,j+b,k+c,s); return r; }
static float sdf(const P*p,const float*D,const float*x,float*g){
  float q[3]; int c[3]; for(int a=0;a<3;a++){ q[a]=(x[a]-p->so[a])/p->sh; c[a]=(int)floorf(q[a]); if(c[a]<0||c[a]>=p->sd[a]-1) return 1e3f; q[a]-=c[a]; }
  int nx=p->sd[0],ny=p->sd[1]; const float*b=D+c[0]+nx*(c[1]+ny*c[2]); int Y=nx,Z=nx*ny;
  float v[8]={b[0],b[1],b[Y],b[Y+1],b[Z],b[Z+1],b[Z+Y],b[Z+Y+1]}; float u=q[0],w=q[1],t=q[2];
  float a0=v[0]+u*(v[1]-v[0]),a1=v[2]+u*(v[3]-v[2]),a2=v[4]+u*(v[5]-v[4]),a3=v[6]+u*(v[7]-v[6]);
  float d=(a0+w*(a1-a0))*(1-t)+(a2+w*(a3-a2))*t;
  g[0]=((v[1]-v[0])*(1-w)+(v[3]-v[2])*w)*(1-t)+((v[5]-v[4])*(1-w)+(v[7]-v[6])*w)*t; g[1]=(a1-a0)*(1-t)+(a3-a2)*t; g[2]=(a2+w*(a3-a2))-(a0+w*(a1-a0));
  float l=sqrtf(g[0]*g[0]+g[1]*g[1]+g[2]*g[2])+1e-9f; g[0]/=l;g[1]/=l;g[2]/=l; return d; }
// x:n*3 位置  w:n 质量倒数  uv:n*3 布本来的样子（平的裁片第三个数是 0），判断两点本来离多远  ci/rest/comp:m 约束
// pin: 下标、起点、终点、起止帧(2)；松开帧<0 表示一直钉着
// ring: 起始下标 ro[nring+1], ri[], 中心起点终点(6) 半径起终(2) 起止帧(2)
int cloth_run(const P*p,int n,float*x,const float*w0,const float*uv,const int*layer,int m,const int*ci,const float*rest,const float*comp,
  const int*pi,const float*pa,const float*pb,const float*pf,const int*ro,const int*ri,const float*rp,const int*tri,const float*SD,const float*box){
  float*v=calloc(n*3,4),*q=malloc(n*12),*w=malloc(n*4),*f=malloc(n*12); memcpy(w,w0,n*4);
  int H=n*2+1; int*hs=malloc((H+1)*4),*he=malloc(n*4),*key=malloc(n*4); float dt=p->dt/p->sub; int step=0;
  for(int fr=0;fr<p->frames;fr++){
    // 风按三角面算，每帧一次
    memset(f,0,n*12); float time=fr*p->dt;
    if(p->ntri&&(p->wind[0]||p->wind[1]||p->wind[2]||p->gust)) for(int t=0;t<p->ntri;t++){ const int*T=tri+3*t; float a[3],b[3],vm[3],c[3]; for(int k=0;k<3;k++){ a[k]=x[3*T[1]+k]-x[3*T[0]+k]; b[k]=x[3*T[2]+k]-x[3*T[0]+k]; vm[k]=(v[3*T[0]+k]+v[3*T[1]+k]+v[3*T[2]+k])/3; c[k]=(x[3*T[0]+k]+x[3*T[1]+k]+x[3*T[2]+k])/3; }
      float N[3]={a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]}; float A=sqrtf(N[0]*N[0]+N[1]*N[1]+N[2]*N[2])+1e-12f; float L=p->gust_len, gs=1+p->gust*vn(c[0]/L+time*.7f,c[1]/L,c[2]/L-time*.4f,7);
      float r[3]; for(int k=0;k<3;k++) r[k]=p->wind[k]*gs-vm[k]; float d=(r[0]*N[0]+r[1]*N[1]+r[2]*N[2])/A; float s=p->drag*d*.5f/3; for(int e=0;e<3;e++) for(int k=0;k<3;k++) f[3*T[e]+k]+=s*N[k]; }
    for(int s=0;s<p->sub;s++,step++){
      float F=fr+(s+1.0f)/p->sub;
      for(int i=0;i<n;i++) if(w[i]>0){ for(int k=0;k<3;k++){ v[3*i+k]+=dt*(p->g[k]+f[3*i+k]*w[i]); } }
      float mx=p->thick/dt*.9f; 
      for(int i=0;i<n;i++){ float*V=v+3*i; float sp=sqrtf(V[0]*V[0]+V[1]*V[1]+V[2]*V[2]); if(sp>mx*4){ float r=mx*4/sp; V[0]*=r;V[1]*=r;V[2]*=r; } for(int k=0;k<3;k++){ q[3*i+k]=x[3*i+k]; if(w[i]>0) x[3*i+k]+=dt*V[k]; } }
      for(int a=0;a<p->npin;a++){ int i=pi[a]; float t0=pf[3*a],t1=pf[3*a+1],t2=pf[3*a+2]; if(t2>=0&&F>t2){ w[i]=w0[i]>0?w0[i]:1; continue; } float u=t1>t0?(F-t0)/(t1-t0):1; u=u<0?0:u>1?1:u; u=u*u*(3-2*u); w[i]=0; for(int k=0;k<3;k++) x[3*i+k]=pa[3*a+k]+u*(pb[3*a+k]-pa[3*a+k]); }
      for(int c=0;c<m;c++){ int i=ci[2*c],j=ci[2*c+1]; float wi=w[i],wj=w[j],W=wi+wj; if(W==0) continue; float dx=x[3*i]-x[3*j],dy=x[3*i+1]-x[3*j+1],dz=x[3*i+2]-x[3*j+2]; float l=sqrtf(dx*dx+dy*dy+dz*dz)+1e-9f; float C=l-rest[c]; float cp=comp[c]; if(cp<0){ if(C<0) continue; cp=-cp; } float la=-C/(W+cp/(dt*dt))/l; x[3*i]+=wi*la*dx;x[3*i+1]+=wi*la*dy;x[3*i+2]+=wi*la*dz; x[3*j]-=wj*la*dx;x[3*j+1]-=wj*la*dy;x[3*j+2]-=wj*la*dz; }
      for(int r=0;r<p->nring;r++){ const float*R=rp+10*r; float u=(F-R[8])/(R[9]-R[8]+1e-6f); if(u<=0) continue; if(u>1)u=1; u=u*u*(3-2*u); float c[3]={R[0]+u*(R[3]-R[0]),R[1]+u*(R[4]-R[1]),R[2]+u*(R[5]-R[2])}, rad=R[6]+u*(R[7]-R[6]);
        for(int a=ro[r];a<ro[r+1];a++){ int i=ri[a]; if(w[i]==0) continue; float d[3]={x[3*i]-c[0],x[3*i+1]-c[1],(x[3*i+2]-c[2])}; float l=sqrtf(d[0]*d[0]+d[1]*d[1]+d[2]*d[2]); if(l>rad){ float e=rad/l; for(int k=0;k<3;k++) x[3*i+k]=c[k]+d[k]*e; } } }
      if(p->self_every&&step%p->self_every==0){ float h=p->thick,ih=1/h; memset(hs,0,(H+1)*4);
        for(int i=0;i<n;i++){ int a=(int)floorf(x[3*i]*ih),b=(int)floorf(x[3*i+1]*ih),c=(int)floorf(x[3*i+2]*ih); uint32_t k=((uint32_t)a*92837111u)^((uint32_t)b*689287499u)^((uint32_t)c*283923481u); key[i]=k%H; hs[key[i]]++; }
        int acc=0; for(int k=0;k<H;k++){ acc+=hs[k]; hs[k]=acc; } hs[H]=acc; for(int i=0;i<n;i++) he[--hs[key[i]]]=i;
        for(int i=0;i<n;i++){ int a=(int)floorf(x[3*i]*ih),b=(int)floorf(x[3*i+1]*ih),c=(int)floorf(x[3*i+2]*ih);
          for(int A=a-1;A<=a+1;A++)for(int B=b-1;B<=b+1;B++)for(int C=c-1;C<=c+1;C++){ uint32_t k=((uint32_t)A*92837111u)^((uint32_t)B*689287499u)^((uint32_t)C*283923481u); k%=H;
            for(int e=hs[k];e<hs[k+1];e++){ int j=he[e]; if(j<=i) continue; float W=w[i]+w[j]; if(W==0) continue; float dx=x[3*i]-x[3*j],dy=x[3*i+1]-x[3*j+1],dz=x[3*i+2]-x[3*j+2]; float d2=dx*dx+dy*dy+dz*dz; if(d2>=h*h||d2==0) continue; float md=h;
              if(layer[i]==layer[j]){ float du=uv[3*i]-uv[3*j],dv=uv[3*i+1]-uv[3*j+1],dw=uv[3*i+2]-uv[3*j+2]; float r2=du*du+dv*dv+dw*dw; if(d2>=r2) continue; if(r2<h*h) md=sqrtf(r2); }
              float d=sqrtf(d2),s=(md-d)/d/W; if(s>0){ s*=.8f; x[3*i]+=w[i]*s*dx;x[3*i+1]+=w[i]*s*dy;x[3*i+2]+=w[i]*s*dz; x[3*j]-=w[j]*s*dx;x[3*j+1]-=w[j]*s*dy;x[3*j+2]-=w[j]*s*dz;
                float mu=p->self_mu; for(int z=0;z<3;z++){ float vi=x[3*i+z]-q[3*i+z],vj=x[3*j+z]-q[3*j+z],av=.5f*(vi+vj); if(w[i]>0) x[3*i+z]+=mu*(av-vi); if(w[j]>0) x[3*j+z]+=mu*(av-vj); } } } } } }
      for(int i=0;i<n;i++){ if(w[i]==0) continue; float*X=x+3*i,*Q=q+3*i;
        for(int b=0;b<p->nbox;b++){ const float*B=box+6*b; float e=p->thick*.5f; if(X[0]>B[0]-e&&X[0]<B[3]+e&&X[1]>B[1]-e&&X[1]<B[4]+e&&X[2]>B[2]-e&&X[2]<B[5]+e){ float d[6]={X[0]-B[0]+e,B[3]+e-X[0],X[1]-B[1]+e,B[4]+e-X[1],X[2]-B[2]+e,B[5]+e-X[2]}; int k=0; for(int z=1;z<6;z++) if(d[z]<d[k]) k=z; X[k/2]+=(k&1)?d[k]:-d[k]; for(int z=0;z<3;z++) if(z!=k/2) X[z]-=(X[z]-Q[z])*p->floor_mu; } }
        if(X[2]<p->floor_z+p->thick*.5f){ X[2]=p->floor_z+p->thick*.5f; X[0]-=(X[0]-Q[0])*p->floor_mu; X[1]-=(X[1]-Q[1])*p->floor_mu; }
        if(p->sd[0]>0){ float g[3]; float d=sdf(p,SD,X,g); if(d<p->cloth_col){ float e=p->cloth_col-d; for(int z=0;z<3;z++) X[z]+=e*g[z]; float vn_=0,D[3]; for(int z=0;z<3;z++){ D[z]=X[z]-Q[z]; vn_+=D[z]*g[z]; } for(int z=0;z<3;z++) X[z]-=(D[z]-vn_*g[z])*p->col_mu; } } }
      float k=1-p->damp*dt; if(k<0)k=0; for(int i=0;i<n*3;i++) v[i]=(x[i]-q[i])/dt*k;
    } }
  free(v);free(q);free(w);free(f);free(hs);free(he);free(key); return step; }
