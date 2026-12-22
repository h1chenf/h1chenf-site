"""参数化骨片：顺着脊线直接铺网格，纹理线和网格线同向，所以沟和刃都是利的（体素做不到）。骨翼、面纱、蜡滴都用它。"""
import numpy as np
from sdfkit import curve, tangents, unit, arclen, transport
def _h(i,s): 
    n=(np.asarray(i,np.int64)*374761393+int(s)*668265263)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffffff)/16777215.0
def vnoise(x,y,s=0):
    """二维值噪声 0..1。"""
    x,y=np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float)); xi,yi=np.floor(x),np.floor(y); fx,fy=x-xi,y-yi; fx=fx*fx*(3-2*fx); fy=fy*fy*(3-2*fy); k=lambda a,b: _h((xi+a)*7919+(yi+b)*104729,s)
    return (k(0,0)*(1-fx)+k(1,0)*fx)*(1-fy)+(k(0,1)*(1-fx)+k(1,1)*fx)*fy
def noise3(P,s=0):
    """三维值噪声 0..1。"""
    P=np.asarray(P,float); I=np.floor(P); F=P-I; F=F*F*(3-2*F); I=I.astype(np.int64); o=0.0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1): o=o+_h((I[:,0]+a)*7919+(I[:,1]+b)*104729+(I[:,2]+c)*15485863,s)*(F[:,0] if a else 1-F[:,0])*(F[:,1] if b else 1-F[:,1])*(F[:,2] if c else 1-F[:,2])
    return o
def grain(V,N,amp=.3,seed=0,lam=(3.4,1.5)):
    """骨面的粗糙：大的起伏、细的疙瘩，再零星啄出小坑。"""
    a=noise3(V/lam[0],seed)-.5; b=noise3(V/lam[1],seed+3)-.5; p=np.clip((noise3(V/(lam[1]*1.15),seed+9)-.70)/.3,0,1)**.8; return (V+N*(amp*(.9*a+.8*b-1.5*p))[:,None]).astype(np.float32)
def fibre(x,t,lam,s,run=16.0,warp=.35):
    """顺 t 走的纤维起伏 0..1：谷窄而深、脊圆而宽；每条谷自己忽深忽浅。x、t 是实际长度。"""
    w=(vnoise(x/(lam*5),t/(lam*run*.9),s+5)-.5)*2*warp*3; f=x/lam+w; i=np.round(f); a=vnoise(i*3.7,t/(lam*run),s+11); a=np.clip(a*1.7-.35,0,1); g=1-np.abs(np.sin(np.pi*f))**.62; return g*a
def jag(t,rng,every=16.0,depth=.22,start=.12):
    """朝尖端倒的锯齿：慢慢鼓出去，再一下收回来。返回沿 t 的宽度倍数。"""
    L=t[-1]; m=np.zeros_like(t); x=L*start+rng.uniform(0,every)
    while x<L*.97:
        ln=every*rng.uniform(.45,1.5)*(1-.45*x/L); d=depth*rng.uniform(.3,1.15); k=(t>=x)&(t<x+ln); q=(t[k]-x)/ln; m[k]=np.maximum(m[k],d*np.where(q<.86,(q/.86)**1.6,(1-q)/.14)); x+=ln*rng.uniform(.75,1.5)
    return 1+m-depth*.30
def grid_quads(nt,nr,o=0):
    """nt 圈、每圈 nr 点（首尾相接）。"""
    i=np.arange(nt-1)[:,None]*nr; j=np.arange(nr)[None]; a=i+j; b=i+(j+1)%nr; return (np.stack([a,b,b+nr,a+nr],-1).reshape(-1,4)+o).astype(np.int32)
def punch(cell,n,nr,m,Qd):
    """从正反两层网格里删掉 cell 标出的格子，孔沿补上侧壁。"""
    ct=np.zeros((n-1,nr),bool); ct[:,:m]=cell; ct[:,m+1:2*m+1]=cell[:,::-1]; Qd=Qd[~ct.ravel()]; tp=lambda i,j: i*nr+j; bt=lambda i,j: i*nr+(2*m+1-j); W=[]
    for (di,dj,e0,e1) in ((0,1,(0,1),(1,1)),(0,-1,(1,0),(0,0)),(1,0,(1,1),(1,0)),(-1,0,(0,0),(0,1))):
        i,j=np.nonzero(cell); i2,j2=i+di,j+dj; ok=(i2>=0)&(i2<n-1)&(j2>=0)&(j2<m); i,j,i2,j2=i[ok],j[ok],i2[ok],j2[ok]; k=~cell[i2,j2]; i,j=i[k],j[k]; A=(i+e0[0],j+e0[1]); B=(i+e1[0],j+e1[1]); W.append(np.stack([tp(*A),tp(*B),bt(*B),bt(*A)],1))
    return np.vstack([Qd]+W) if W else Qd
def feather(P,N,wl,wr,ht,hb,rng,step=.9,res=.55,ridge=1.0,lam=(6.5,3.1,1.5),amp=(1.15,.75,.34),curl=.10,fray=(18.0,.20),lower=None,twist=0.0,seed=None,under=.55,holes=(),flat=None,cap=None):
    """骨片：P 脊线关键点(x,y,z)，N 正面朝向；wl/wr 上缘/下缘半宽，ht/hb 正/反面厚（都按脊线等分给，或给 (u,值) 列表）。
    holes=[(沿 u, 横 q, 半长, 半宽),...] 挖叶形孔。返回 V,Q,uv(沿,横,是否正面),info。"""
    seed=int(rng.integers(1,1<<20)) if seed is None else seed; C=curve(np.asarray(P,float),step=step); t=arclen(C); n=len(C); u=t/t[-1]
    def g(a):
        if not np.ndim(a): return np.full(n,float(a))
        a=np.asarray(a,float); return np.interp(u,a[:,0],a[:,1]) if a.ndim==2 else np.interp(u,np.linspace(0,1,len(a)),a)
    wl,wr,ht,hb=map(g,(wl,wr,ht,hb)); T=tangents(C); N=np.asarray(N,float); N=np.stack([np.interp(u,np.linspace(0,1,len(N)),N[:,k]) for k in range(3)],1) if N.ndim==2 else np.repeat(N[None],n,0); N=unit(N-(N*T).sum(1,keepdims=True)*T); S=np.cross(T,N); lo=np.array([0,0,-1.0]) if lower is None else np.asarray(lower,float)
    if (S@lo).mean()<0: S=-S
    if twist: a=twist*(u-.3); N,S=N*np.cos(a)[:,None]+S*np.sin(a)[:,None],S*np.cos(a)[:,None]-N*np.sin(a)[:,None]
    if fray: wl=wl*jag(t,rng,fray[0]*1.3,fray[1]*.8); wr=wr*jag(t,rng,fray[0],fray[1]*1.15)
    if cap:      # 两头不留平口：在一小段里收成尖
        c=np.ones(n)
        for a,x in ((cap[0]*max(wl[0],wr[0]),t),(cap[1]*max(wl[-1],wr[-1]),t[-1]-t)):
            if a>.6: c=np.minimum(c,np.clip(x/a,.02,1)**.8)
        wl,wr=wl*c,wr*c; ht,hb=ht*c**.6,hb*c**.6
    m=int(np.clip(np.ceil((wl+wr).max()/res),10,100)); q=np.linspace(-1,1,m+1); q=np.sign(q)*np.abs(q)**.92; X=np.where(q[None]<0,q[None]*wl[:,None],q[None]*wr[:,None]); tt=np.repeat(t[:,None],m+1,1); aq=np.abs(q)[None]
    sub=.20*(1-np.abs(((q[None]*1.6+.35*np.sin(tt/47+seed%7))%1.0)*2-1))*(1-aq); prof=(1-aq**(1.0+.35*ridge))**.82*(.86+sub) if flat is None else (1-aq**flat)**.75; fade=np.clip((wl+wr)/9.0,0,1)[:,None]; edge=np.clip((1-aq)*3.2,0,1)**.7; hd=np.full((n,m+1),9.0); wob=(vnoise(X/3.1,tt/6.0,seed+7)-.5)*1.6
    for hu,hq,hl,hw in holes:
        c=t[-1]*hu; k=np.argmin(np.abs(u-hu)); x0=hq*(wl[k] if hq<0 else wr[k]); a=(tt-c)/hl; b=(X-x0-.12*hw*np.sin(tt/3.0+seed))/np.maximum(hw*np.sqrt(np.clip(1-a*a,.04,1)),.2); r=np.sqrt(a*a*.6+b*b); hd=np.minimum(hd,(r-1)*hw*.9+wob*.35)
    thin=np.clip(hd/2.2,0,1)**.55; gone=hd<0
    def face(sd): return sum(A*fibre(X,tt,l,seed+sd+i*17) for i,(l,A) in enumerate(zip(lam,amp))),vnoise(X/9.0,tt/70.0,seed+sd+91)-.5
    d1,r1=face(0); d2,r2=face(500); hT=(ht[:,None]*prof*(1+.45*r1)-np.minimum(d1*edge*(.35+.65*fade),.62*ht[:,None]*prof+.05))*thin; hB=(hb[:,None]*prof**under*(1+.4*r2)-np.minimum(d2*edge*(.35+.65*fade),.5*hb[:,None]*prof+.05))*thin
    cv=-curl*(X*X)/np.maximum((wl+wr)[:,None]*.5,1.0); R=.16+.10*np.clip((wl+wr)/8,0,1)[:,None]; base=C[:,None]+S[:,None]*X[...,None]; top=base+N[:,None]*(cv+np.maximum(hT,0)+R)[...,None]; bot=base+N[:,None]*(cv-np.maximum(hB,0)-R)[...,None]
    nr=2*(m+1); ring=np.concatenate([top,bot[:,::-1]],1); V=ring.reshape(-1,3); Qd=grid_quads(n,nr); U=np.concatenate([np.stack([np.repeat(u[:,None],m+1,1),np.repeat(q[None],n,0),np.ones((n,m+1))],-1),np.stack([np.repeat(u[:,None],m+1,1),np.repeat(q[None,::-1],n,0),np.zeros((n,m+1))],-1)],1).reshape(-1,3)
    if gone.any():      # 挖孔：正反两面同一格一起删，孔沿补上侧壁
        Qd=punch(gone[:-1,:-1]&gone[1:,:-1]&gone[:-1,1:]&gone[1:,1:],n,nr,m,Qd)
    k=len(V); V=np.vstack([V,ring[0].mean(0),ring[-1].mean(0)+T[-1]*.35]); U=np.vstack([U,[0,0,1],[1,0,1]]); j=np.arange(nr); a=j; b=(j+1)%nr; Qd=np.vstack([Qd,np.stack([b,a,np.full(nr,k),np.full(nr,k)],1),np.stack([a+(n-1)*nr,b+(n-1)*nr,np.full(nr,k+1),np.full(nr,k+1)],1)]).astype(np.int32)
    if np.einsum('ij,ij->i',np.cross(N,S),T).mean()<0: Qd=Qd[:,::-1].copy()
    return V,Qd,U,dict(C=C,N=N,S=S,T=T,wl=wl,wr=wr,ht=ht,t=t,u=u)
def drop(a,d,ln,r,rng,S=None,flat=.7,nr=10,flare=.9,bend=.05,step=.9):
    """蜡滴/倒刺：根部张开贴住母体，往下收成利尖。a 起点 d 方向。"""
    d=unit(np.asarray(d,float)); a=np.asarray(a,float); side=unit(np.cross(d,[.31,.9,.12]) if S is None else np.asarray(S,float)-d*(np.asarray(S,float)@d)); b=np.cross(d,side); w=rng.uniform(-1,1,2)*bend*ln; n=max(7,int(ln/step)+4); u=np.linspace(0,1,n); C=a+d*((u*1.16-.16)*ln)[:,None]+side*(w[0]*np.sin(u*2.6))[:,None]+b*(w[1]*np.sin(u*2.2))[:,None]
    R=r*(np.clip(1-u,0,1)**1.05*(1+.12*np.sin(u*9+w[0]))+flare*np.exp(-(u/.10)**1.2)*.55)+.10; th=np.linspace(0,2*np.pi,nr,endpoint=False); V=(C[:,None]+side*(np.cos(th)[None]*(R*(1+flare*.6*np.exp(-(u/.12)**1.2)))[:,None])[...,None]+b*(np.sin(th)[None]*(R*flat)[:,None])[...,None]).reshape(-1,3); Q=grid_quads(n,nr); k=len(V); V=np.vstack([V,C[-1]+d*.3]); j=np.arange(nr); Q=np.vstack([Q,np.stack([j+(n-1)*nr,(j+1)%nr+(n-1)*nr,np.full(nr,k),np.full(nr,k)],1)]).astype(np.int32)
    uv=np.zeros((len(V),3)); uv[:-1,0]=np.repeat(u,nr); uv[-1,0]=1; uv[:,2]=1; return V,Q,uv
def patch(A,B,lift,rng,off=.6,h=1.5,prof=((-1,.0),(0,1),(1,.0)),th=1.4,rim=.35,step=.9,res=.6,lam=(3.2,1.6,.8),amp=(.45,.26,.12),seed=None,sm=1.6,cut=(0,0),ruled=0.0,holes=()):
    """两条边线之间的甲片：A、B 是视图上描出来的两条边（可以在两头碰成尖），lift 把 2D 点放到身体表面。
    prof=横向折面 [(v,高度比),...]，rim=边上起的细棱，cut=两头往外鼓出的尖（像素），ruled=1 时横截面拉直、折面是真平面，holes=[(cx,cy,rx,ry,转角度),...] 按视图像素挖孔。返回 V,Q,uv。"""
    from scipy import ndimage as ndi
    seed=int(rng.integers(1,1<<20)) if seed is None else seed; A,B=np.asarray(A,float),np.asarray(B,float); ln=max(arclen(np.c_[curve(A,step=2.0),np.zeros(len(curve(A,step=2.0)))])[-1],arclen(np.c_[curve(B,step=2.0),np.zeros(len(curve(B,step=2.0)))])[-1]); n=max(8,int(ln/step)+1); u=np.linspace(0,1,n)
    def rs(P): C=curve(P,step=.5); t=arclen(np.c_[C,np.zeros(len(C))]); t/=t[-1]; return np.stack([np.interp(u,t,C[:,0]),np.interp(u,t,C[:,1])],1)
    a,b=rs(A),rs(B); wd=np.linalg.norm(a-b,axis=1); m=int(np.clip(np.ceil(wd.max()/res),8,110)); v=np.linspace(-1,1,m+1); s=(v+1)/2; P=a[:,None]*(1-s[None,:,None])+b[:,None]*s[None,:,None]
    for c,k,uu in ((cut[0],0,1-u),(cut[1],-1,u)):
        if c: c0=(a+b)/2; d=(c0[k]-c0[-6 if k else 5]); d=d/max(np.linalg.norm(d),1e-6); P=P+d[None,None]*(c*(1-np.abs(v))[None]*(uu[:,None]**5))[...,None]
    X,N=lift(P.reshape(-1,2)); X=X.reshape(n,m+1,3); N=N.reshape(n,m+1,3)
    if sm: X=np.stack([ndi.gaussian_filter(X[...,k],(sm/step*.8,sm/max(wd.max()/m,.2)*.6),mode='nearest') for k in range(3)],-1); N=unit(np.stack([ndi.gaussian_filter(N[...,k],(2*sm/step,2*sm/max(wd.max()/m,.2)*.6),mode='nearest') for k in range(3)],-1).reshape(-1,3)).reshape(N.shape)
    if ruled:
        E=X[:,:1]*(1-s[None,:,None])+X[:,-1:]*s[None,:,None]; X=X*(1-ruled)+E*ruled; Nm=unit(N.mean(1)); N=unit((N*(1-ruled)+Nm[:,None]*ruled).reshape(-1,3)).reshape(N.shape)
    g=lambda a: np.interp(u,np.linspace(0,1,len(a)),a) if np.ndim(a) else np.full(n,float(a))
    of,hh,tt=g(off),g(h),g(th); pv=np.interp(v,[p[0] for p in prof],[p[1] for p in prof]); full=np.clip(wd/4,0,1)[:,None]; x=(v[None]*wd[:,None]*.5); t=np.repeat((u*ln)[:,None],m+1,1); ed=np.clip((1-np.abs(v))[None]*wd[:,None]*.5/1.4,0,1); fb=sum(q*fibre(x,t,l,seed+i*17) for i,(l,q) in enumerate(zip(lam,amp))); r=vnoise(x/8,t/50,seed+91)-.5
    H=of[:,None]+hh[:,None]*pv[None]*(1+.35*r)*(.35+.65*full)-fb*ed*np.clip(hh[:,None]/1.6,.3,1)+rim*np.exp(-((1-np.abs(v))[None]*wd[:,None]*.5/.75)**2)*full
    Hb=np.repeat((of-tt)[:,None],m+1,1); hd=np.full((n,m+1),9.0)
    for cx,cy,rx,ry,an in holes:
        an=np.radians(an); dx,dy=P[...,0]-cx,P[...,1]-cy; p,q=dx*np.cos(an)+dy*np.sin(an),dy*np.cos(an)-dx*np.sin(an); hd=np.minimum(hd,(np.sqrt((p/rx)**2+(q/ry)**2)-1)*min(rx,ry)+(vnoise(P[...,0]/1.7,P[...,1]/1.7,seed+int(cx*7))-.5)*.9)
    if len(holes): th_=np.clip(hd/2.4,0,1)**.5; md=(H*.45+Hb*.55); H=md+(H-md)*(.12+.88*th_); Hb=md+(Hb-md)*(.12+.88*th_)
    top=X+N*H[...,None]; bot=X+N*Hb[...,None]; nr=2*(m+1); ring=np.concatenate([top,bot[:,::-1]],1); V=ring.reshape(-1,3); Q=grid_quads(n,nr); U=np.concatenate([np.stack([np.repeat(u[:,None],m+1,1),np.repeat(v[None],n,0),np.ones((n,m+1))],-1),np.stack([np.repeat(u[:,None],m+1,1),np.repeat(v[None,::-1],n,0),np.zeros((n,m+1))],-1)],1).reshape(-1,3)
    if len(holes): gone=hd<0; Q=punch(gone[:-1,:-1]&gone[1:,:-1]&gone[:-1,1:]&gone[1:,1:],n,nr,m,Q)
    j=np.arange(m); e0=np.stack([j+1,j,nr-1-j,nr-2-j],1); e1=np.stack([j,j+1,nr-2-j,nr-1-j],1)+(n-1)*nr; Q=np.vstack([Q,e0,e1]).astype(np.int32); i=n//2; k=m//2; fn=np.cross(top[i+1,k]-top[i,k],top[i,k+1]-top[i,k])
    # grid_quads 的绕向：a(i,j) b(i,j+1) c(i+1,j+1) d(i+1,j)
    if np.cross(top[i,k+1]-top[i,k],top[i+1,k+1]-top[i,k])@N[i,k]<0: Q=Q[:,::-1].copy()
    return V,Q,U
class Bag:
    """把许多小网格攒成一个。"""
    def __init__(s): s.V=[];s.Q=[];s.U=[];s.n=0
    def add(s,V,Q,uv=None): s.V.append(np.asarray(V,np.float32)); s.Q.append(np.asarray(Q)+s.n); s.U.append(np.zeros((len(V),3)) if uv is None else uv); s.n+=len(V)
    def get(s): return np.vstack(s.V),np.vstack(s.Q).astype(np.int32),np.vstack(s.U).astype(np.float32)
def gable(R,F,G,rng,step=.9,res=.55,bulge=(.10,.10),th=1.3,lam=(7.5,3.4,1.5),amp=(.55,.32,.16),jg=(20,.14),streak=3,holes=(),rid=.9,up=None,seed=None,rel=(None,None)):
    """屋脊形的骨刃：R 脊线、F 前坡下缘、G 后坡下缘（三条同长的三维折线，末端并成尖）。两面坡都朝上，前后看都受光。
    holes=[(u, 坡位 v（负=后坡）, 半长, 半宽),...]。rel=(前坡, 后坡) 各是 f(u, q, 宽)→起伏高度，从造型图取的沟脊走这里。返回 V,Q,uv,info。"""
    seed=int(rng.integers(1,1<<20)) if seed is None else seed; R,F,G=[np.asarray(a,float) for a in (R,F,G)]; n=max(12,int(arclen(curve(R,step=1.0))[-1]/step)); 
    def rs(P): C=curve(P,step=.6); t=arclen(C); return np.stack([np.interp(np.linspace(0,t[-1],n),t,C[:,k]) for k in range(3)],1)
    R,F,G=rs(R),rs(F),rs(G); t=arclen(R); u=t/t[-1]; T=tangents(R); wf=np.linalg.norm(F-R,axis=1); wg=np.linalg.norm(G-R,axis=1)
    ja,jb=(jag(t,rng,jg[0],jg[1]),jag(t,rng,jg[0]*1.2,jg[1])) if jg else (np.ones(n),np.ones(n))
    m=int(np.clip(np.ceil(max(wf.max(),wg.max())/res),8,80)); q=np.linspace(0,1,m+1); up=np.array([0,0,1.0]) if up is None else np.asarray(up,float)
    def slope(E,w,sd,bg,jm):
        d=unit(E-R); nn=np.cross(T,d); nn*=np.sign((nn@up).sum() or 1); nn=unit(nn); X=q[None]*w[:,None]; tt=np.repeat(t[:,None],m+1,1); qj=q[None]+(jm[:,None]-1)*q[None]**7; P=R[:,None]+(E-R)[:,None]*qj[...,None]+nn[:,None]*(bg*4*(q*(1-q))[None]*w[:,None])[...,None]
        ed=np.clip((1-q)[None]*w[:,None]/1.6,0,1); fb=sum(A*fibre(X,tt,l,seed+sd+i*17,run=34,warp=.18) for i,(l,A) in enumerate(zip(lam,amp))); st=np.zeros_like(X)
        for k in range(streak):      # 几条顺长的脊，像拉丝
            q0=rng.uniform(.15,.85); u0=rng.uniform(-.1,.45); ln=rng.uniform(.3,.7); c=q0+.10*np.sin(u*5+k); a=np.clip((u-u0)/.08,0,1)*np.clip((u0+ln-u)/.2,0,1); st+=a[:,None]*.75*np.exp(-((q[None]-c[:,None])*w[:,None]/.75)**2)
        hh=(st-fb*ed+(vnoise(X/8,tt/40,seed+sd+5)-.5)*1.0*np.clip(w/8,0,1)[:,None]); rf=rel[1 if sd else 0]; hh=hh if rf is None else hh+rf(u,q,w)*np.clip((1-q)[None]*w[:,None]/1.1,0,1)**.7*np.clip(w/5,.12,1)[:,None]; ridge=rid*np.exp(-(X/1.1)**2)*np.clip(w/5,.2,1)[:,None]; tk=((th(u) if callable(th) else np.full(n,th))[:,None]*(1-.72*q)[None]+.12)*np.clip(w/6,.25,1)[:,None]; hd=np.full_like(X,9.)
        for hu,hv,hl,hw in holes:
            if (hv<0)!=(sd>0): continue
            k=np.argmin(np.abs(u-hu)); a=(tt-t[k])/hl; b=(X-abs(hv)*w[k])/np.maximum(hw*np.sqrt(np.clip(1-a*a,.04,1)),.2); hd=np.minimum(hd,(np.sqrt(a*a*.6+b*b)-1)*hw*.9+(vnoise(X/2.6,tt/4,seed+9)-.5)*.7)
        k=np.clip(hd/2,0,1)**.55; o=(hh*.9+ridge)*k; return P+nn[:,None]*o[...,None],P+nn[:,None]*(np.minimum(o,0)-tk*(.15+.85*k))[...,None],hd<0
    Fo,Fi,hf=slope(F,wf,0,bulge[0],ja); Go,Gi,hg=slope(G,wg,500,bulge[1],jb); O=np.concatenate([Go[:,::-1],Fo[:,1:]],1); I=np.concatenate([Gi[:,::-1],Fi[:,1:]],1); O[:,m]=(Go[:,0]+Fo[:,0])/2; I[:,m]=(Gi[:,0]+Fi[:,0])/2-up*((th(u) if callable(th) else np.full(n,th))*.4)[:,None]; M=2*m; ring=np.concatenate([O,I[:,::-1]],1); nr=2*(M+1); V=ring.reshape(-1,3); Q=grid_quads(n,nr); gone=np.concatenate([hg[:,::-1],hf[:,1:]],1)
    if gone.any(): Q=punch(gone[:-1,:-1]&gone[1:,:-1]&gone[:-1,1:]&gone[1:,1:],n,nr,M,Q)
    k=len(V); V=np.vstack([V,ring[0].mean(0),ring[-1].mean(0)+T[-1]*.6]); j=np.arange(nr); b=(j+1)%nr; Q=np.vstack([Q,np.stack([b,j,np.full(nr,k),np.full(nr,k)],1),np.stack([j+(n-1)*nr,b+(n-1)*nr,np.full(nr,k+1),np.full(nr,k+1)],1)]).astype(np.int32)
    c=V.mean(0); p=[V[Q[:,i]]-c for i in range(4)]
    if (np.einsum('ij,ij->i',np.cross(p[0],p[1]),p[2])+np.einsum('ij,ij->i',np.cross(p[0],p[2]),p[3])).sum()<0: Q=Q[:,::-1].copy()
    U=np.zeros((len(V),3)); U[:-2,0]=np.repeat(u,nr); U[-1,0]=1; U[:,2]=1; return V,Q,U,dict(R=R,F=F,G=G,T=T,u=u,wf=wf,wg=wg)
