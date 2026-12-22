"""蜡面纱：一整片梳出来的竖蜡条，从眉棱底下挂出来，绕着脸、到胸口收成窄板，末端长短不一地拉成尖；眉下留眼缝。
外加鬓侧的骨质垂片，和从鬓边披到肩甲上的骨丝。"""
import numpy as np
from sdfkit import *
from body import *
from shards import *
from crown import ring, BONE
from shards import fibre, vnoise, grid_quads
WAX=5
FRONT=[(168,-52.5),(200,-51.5),(235,-49.5),(262,-49.5),(285,-54.5),(300,-58),(330,-60.5),(380,-61.5),(440,-61.5),(520,-62),(600,-62.5),(720,-63.5)]   # 面纱前表面 Y（侧视图量的）
def yfront(py): a=np.array(FRONT,float); return lerpk(np.asarray(py,float),[(p,y) for p,y in a])
def ss(x,a,b): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def vtop(a): return np.interp(np.abs(a),[0,7,13,30,50,80],[172,174,181,178.5,175,169.5])      # 面纱上沿：正中连着眉心，两边让出眼缝
def mid(a,py,lay=0.0):
    """整片面纱的中面：上端贴着脸的半圈，往下慢慢收成一片窄帘。a 是脸上的角度（决定这一缕的位置），返回三维点。"""
    a,py=np.broadcast_arrays(np.asarray(a,float),np.asarray(py,float)); s=ss(py,184,302); T=ring(np.minimum(py,200),a,1.4-lay); xb=np.sign(a)*np.interp(np.abs(a),[0,44,47,80],[0,17.8,19.6,25.6])-.8; c=np.interp(py,[262,300,430],[.017,.0035,.006]); yb=yfront(py.ravel()).reshape(py.shape)+lay+c*xb*xb
    X=T[...,0]*(1-s)+xb*s; Y=T[...,1]*(1-s)+yb*s; g=ss(py,196,230)*(1-ss(py,262,322)); X=np.where(np.abs(a)<45.5,X*(1-.13*g),X*(1+.03*g)); am=ss(py,200,380); X=X+(.75*np.sin(py/43+a*.045)+.35*np.sin(py/18+a*.11+1))*am; Y=Y+(.6*np.sin(py/49+a*.05+2)+.3*np.sin(py/21+a*.09))*am
    return np.stack([X,Y,fz(py)],-1)
def lock(B,rng,a0,a1,e,lay=0.0,th=.95,tail=.32,seam=.40,start=None,lift=0.0,res=.42,sway=1.0,lam=(2.7,1.3),amp=(.5,.28)):
    """一缕蜡：占脸上 a0–a1 这一段，和左右两缕严丝合缝，往下到自己的 tail 段才收窄、分开、拉成尖。"""
    ac=(a0+a1)/2; p0=float(vtop(ac)) if start is None else start; py=np.r_[np.arange(p0,e-1,1.7),e]; n=len(py); u=(py-p0)/(e-p0); r=np.clip((1-u)/tail,0,1); tp=np.maximum(r**.80,.02); da=(a1-a0)/2; w0=np.linalg.norm(mid(a1,205.)-mid(a0,205.)); m=int(np.clip(np.ceil(w0/res),7,40)); q=np.linspace(-1,1,m+1)
    top0=vtop(ac+q*da)-vtop(ac) if start is None else 0*q; A=ac+q[None]*da*tp[:,None]; PY=py[:,None]+top0[None]*np.exp(-(py-p0)/14)[:,None]; M=mid(A,PY,lay); d=.4; Du=mid(A+d,PY,lay)-mid(A-d,PY,lay); Dv=mid(A,PY+1,lay)-mid(A,PY-1,lay); N=unit(np.cross(Dv,Du)); N=np.where((N*np.array([0,-1.0,0])).sum(-1,keepdims=True)<-.3,-N,N)
    X=q[None]*(np.linalg.norm(mid(ac+da,py)-mid(ac-da,py),axis=-1)/2*tp)[:,None]; tt=np.repeat((py-p0)[:,None],m+1,1); sd=int(rng.integers(1,1<<20)); aq=np.abs(q)[None]; free=(1-ss(r,.55,1.0))[:,None]; prof=1-(1-(seam*(1-free)))*aq**(7-4*free); fib=sum(k*fibre(X,tt,l,sd+i*13,run=26) for i,(l,k) in enumerate(zip(lam,amp))); bow=.35*(1-aq**2)*(vnoise(tt/60,0*tt+ac,sd)-.3)
    T_=th*np.clip(r*1.6,0,1)**.6; hT=np.maximum(T_[:,None]*prof*(1+bow)-np.minimum(fib*np.clip((1-aq)*4,0,1),.6*T_[:,None]*prof),0)+.13+lift*np.clip(r*2,0,1)[:,None]; hB=T_[:,None]*prof*.6+.13; sw=(rng.normal(0,1,2)*sway*np.array([1.7,.9]))[None]*(np.clip((u-(1-tail))/tail,0,1)**1.7)[:,None]; M=M+np.concatenate([sw,0*sw[:,:1]],1)[:,None]
    ring_=np.concatenate([M+N*hT[...,None],(M-N*hB[...,None])[:,::-1]],1); nr=2*(m+1); V=ring_.reshape(-1,3); Q=grid_quads(n,nr); k=len(V); V=np.vstack([V,ring_[0].mean(0),ring_[-1].mean(0)-[0,0,.5]]); j=np.arange(nr); b=(j+1)%nr; Q=np.vstack([Q,np.stack([b,j,np.full(nr,k),np.full(nr,k)],1),np.stack([j+(n-1)*nr,b+(n-1)*nr,np.full(nr,k+1),np.full(nr,k+1)],1)]).astype(np.int32)
    c0=ring_[n//2]; ctr=c0.mean(0); g=np.cross(c0-ctr,np.roll(c0,-1,0)-ctr).sum(0); 
    if g@(M[min(n//2+1,n-1)].mean(0)-M[n//2].mean(0))<0: Q=Q[:,::-1].copy()
    U=np.zeros((len(V),3)); U[:,2]=1; U[:-2,0]=np.repeat(u,nr); U[-1,0]=1; B.add(V,Q,U)
def split(a,b,n,rng,jit=.32):
    x=np.linspace(a,b,n+1); w=(b-a)/n; x[1:-1]+=rng.uniform(-jit,jit,n-1)*w; return x
def veil(rng):
    B=Bag(); j=lambda a: rng.uniform(-a,a); E=np.array([(-44,565),(-36,545),(-30,588),(-22,534),(-14,560),(-7,612),(0,718),(6,646),(13,560),(21,590),(30,538),(37,574),(44,556)],float)
    x=np.array([-44,-34,-23,-11.5,11.5,22,33.5,44])+np.r_[0,rng.uniform(-1.6,1.6,6),0]; ee=(568,543,592,718,598,552,576)      # 七大缕：缕里再分细沟，末端是宽而长的尖
    for i in range(7): c=i==3; lock(B,rng,x[i],x[i+1],ee[i]+(0 if c else j(10)),lay=0 if c else (.35 if i%2 else 0),th=1.55 if c else rng.uniform(1.0,1.25),tail=.58 if c else rng.uniform(.30,.44),lift=.2 if c else 0,sway=.4 if c else 1.0,lam=(2.9,1.35),amp=(.85,.36))
    for lay,n,lo,hi in ((1.8,6,470,600),(3.2,5,430,530)):           # 后面两层，补住前排分开以后的空
        y=split(-43,43,n,rng)
        for a0,a1 in zip(y[:-1],y[1:]): lock(B,rng,a0,a1,rng.uniform(lo,hi),lay=lay,tail=rng.uniform(.28,.42),start=182+j(2),lam=(2.9,1.35),amp=(.8,.3))
    for s in (1,-1):                                                   # 两边单挂的几缕，和主片之间有一道黑缝
        y=split(47,79,3,rng,.25); ee=(566,604 if s<0 else 538,476)
        for i in range(3): a,b=sorted((s*y[i],s*y[i+1])); lock(B,rng,a,b,ee[i]+j(10),lay=.2 if i<2 else .9,tail=rng.uniform(.30,.42),th=1.1,lam=(2.7,1.3),amp=(.75,.3))
        # 下眼睑：压住蜡条上端的一道细骨边
        a=np.linspace(11,82,24); L=ring(vtop(a)+.6,s*a,1.75); L[0]=ring(np.array(176.5),np.array(s*8.0),1.6); V,Q,U,_=feather(L,unit(L-np.array([0,-9,0])-np.c_[np.zeros((24,2)),L[:,2]]),[.4,.95,1.05,1.15,1.5,2.0],[.4,.95,1.05,1.15,1.5,2.0],[.5,.9,.9,1.0,1.3],.6,rng,step=.8,lam=(2.0,1.0),amp=(.3,.15),fray=(9,.12)); B.add(V,Q,U)
        P=np.array([ring(np.array(p),np.array(s*g),o) for p,g,o in ((168.5,33,.6),(173.5,31.5,1.1),(180,30.5,1.7),(190,30,1.9))]); V,Q,U,_=feather(P,unit(P[1]*[1,1,0]+[0,9,0]),[1.1,.6,.75,.1],[1.1,.6,.75,.1],[.9,.6,.6,.1],.4,rng,step=.6,fray=None,lower=(1,0,0)); B.add(V,Q,U)      # 横过眼缝的一根
    for i in range(9):                                                 # 面上另挂的几根细丝
        a=rng.uniform(-40,40); w=rng.uniform(1.0,1.9); lock(B,rng,a-w,a+w,rng.uniform(430,640),lay=-.75,th=.55,tail=.6,start=rng.uniform(196,300),lam=(1.1,),amp=(.2,))
    return B
def temple(rng):
    B=Bag(); fzz=lambda P: [(x,y,fz(p)) for x,y,p in P]
    for s in (1,-1):
        j=lambda a: rng.uniform(-a,a)
        # 鬓侧骨片：上宽下尖，下半裂成几股
        for P,w,t,h,sl in (([(31,-7,160),(32.3,-5,176),(33.4,-2,194),(36.5,1,212),(43,4,236)],[6.5,8.6,6.2,3.6,.2],[2.2,2.6,2.2,1.6,.2],[(.52,.1,7,1.8)],4),([(31,4,163),(32.5,7,180),(34,11,198),(38,16,216),(45,22,238)],[4.5,6.2,4.8,2.8,.2],[2,2.2,1.8,1.3,.2],[(.45,0,6,1.6)],3),([(30.6,-15,166),(31.2,-15,180),(31.6,-14,196),(33.5,-13,214),(38,-14,238)],[2.2,3.2,2.6,1.7,.2],[1.6,1.8,1.5,1.1,.2],[],1)):
            Q0=np.array(P,float)*[s,1,1]; V,Q,U,I=feather(np.array(fzz(Q0)),(s,-.12,.12),w,w,t,np.array(t)*.6,rng,lam=(3.2,1.6),amp=(.8,.4),fray=(14,.12),lower=(0,1,0),holes=h); B.add(V,Q,U); C=I['C']; m=len(C)
            for k in range(sl):
                i=int(rng.uniform(.4,.7)*m); sd=1 if k%2 else -1; e=C[i]+I['S'][i]*sd*I['wr'][i]*.6; B.add(*drop(e,I['T'][i]+I['S'][i]*sd*rng.uniform(.1,.3)+np.array([s*.1,0,0]),rng.uniform(16,34),rng.uniform(.9,1.5),rng,S=I['S'][i],flat=.6))
        # 披到肩甲上的骨丝：从面纱外侧和鬓边一路散到锁骨
        for i in range(11):
            q=i/10; a=np.array([s*(29.5+j(.8)),-26+14*q+j(1),188+26*q]); b=np.array([s*(45+15*np.sin(q*2.2)+j(2.5)),-13+7*q+j(2),236+26*(1-q)+j(4)]); m1=np.array([s*(30.5+1.5*q),-26+12*q,a[2]+16]); m2=a*.32+b*.68+np.array([s*-3.5,-2.5,5.0]); w=rng.choice([1.0,1.6,2.3]); V,Q,U,I=feather(np.array(fzz([a,m1,m2,b])),(s*.55,-.8,.25),[w*.5,w,w*.9,w*.8,.12],[w*.5,w,w*.9,w*.8,.12],[w*.6,w*.6,w*.55,w*.5,.1],w*.35,rng,lam=(1.8,.9),amp=(.4,.2),fray=(16,.10),lower=(0,0,-1)); B.add(V,Q,U)
    return B
if __name__=='__main__':
    import time; from PIL import Image; from crown import shell,spikes,skull; t=time.time(); rng=np.random.default_rng(11); W='/home/user/work/b2/'; Vs=[];Qs=[];o=0
    f=skull(); a=f.mesh(.9); b=base(arms=False,boots=False).mesh(1.0,lo=(-90,-70,fz(420)),hi=(90,60,fz(196))); sh=shell(rng)[:2]; parts=[sh,spikes(rng).get()[:2],a,b,veil(np.random.default_rng(7)).get()[:2],temple(np.random.default_rng(9)).get()[:2]]
    for x,y in parts: Vs.append(np.asarray(x,np.float32)); Qs.append(y+o); o+=len(x)
    V=np.vstack(Vs);Q=np.vstack(Qs).astype(np.int32); print([len(p[0]) for p in parts],round(time.time()-t,1)); N=normals(V,Q); A=ao(V,Q,N,56,1700,bias=.35)
    ims=[(lambda s:s.image(clay(s,N,A)))(Shot(V,Q,yaw=y,W=440,H=760,cx=cx,cz=fz(185),scale=2.9)) for y,cx in ((0,0),(38,0),(90,-10),(180,0))]; Image.fromarray(strip(ims)).save(W+'head.png')
    ims=[(lambda s:s.image(clay(s,N,A)))(Shot(V,Q,yaw=y,W=300,H=800,cx=cx,cz=fz(430),scale=1.35)) for y,cx in ((0,0),(38,0),(90,-40))]; Image.fromarray(strip(ims)).save(W+'veil.png'); print(round(time.time()-t,1))
