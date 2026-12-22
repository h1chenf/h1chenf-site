"""蜡面纱：一整片梳出来的竖蜡条，从眉棱底下挂出来，绕着脸、到胸口收成窄板，末端长短不一地拉成尖；眉下留眼缝。
外加鬓侧的骨质垂片，和从鬓边披到肩甲上的骨丝。"""
import numpy as np
from sdfkit import *
from body import *
from shards import *
from crown import ring, BONE
WAX=5
FRONT=[(168,-52.5),(200,-51.5),(235,-49.5),(262,-49.5),(285,-54.5),(300,-58),(330,-60.5),(380,-61.5),(440,-61.5),(520,-62),(600,-62.5),(720,-63.5)]   # 面纱前表面 Y（侧视图量的）
def yfront(py): a=np.array(FRONT,float); return lerpk(np.asarray(py,float),[(p,y) for p,y in a])
def ss(x,a,b): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def vtop(a): return np.interp(np.abs(a),[0,7,13,30,50,80],[172,174,181,178.5,175,169.5])      # 面纱上沿：正中连着眉心，两边让出眼缝
def ribbon(B,rng,a0,Xb,e,wt,wb,lay=0.0,s0=184,s1=236,th=1.05,tail=.30,lift=0.0,start=None,flat=2.4,fr=.05,am=1.0):
    """一条蜡带：上端贴着脸的角度 a0，下端正视 X=Xb，末端 py=e；lay 往后退几个单位。"""
    p0=vtop(a0) if start is None else start; py=np.arange(p0,e,7.0); py=np.r_[py,e]; s=ss(py,s0,s1+abs(a0)*.35); T=ring(np.minimum(py,200),a0,1.3-lay); yb=yfront(py)+lay+.013*Xb*Xb*(1-.55*ss(py,300,420)); X=T[:,0]*(1-s)+Xb*s; Y=T[:,1]*(1-s)+yb*s-lift
    am_=ss(py,190,360)*am; ph=rng.uniform(0,6.28,4); X=X+(.55*np.sin(py/41+ph[0])+.32*np.sin(py/17+ph[1]))*am_; Y=Y+(.5*np.sin(py/47+ph[2])+.25*np.sin(py/19+ph[3]))*am_; P=np.stack([X,Y,fz(py)],1)
    sa=np.radians(a0); n0=np.array([np.sin(sa),-np.cos(sa)*.85,0]); n1=np.array([np.clip(Xb/40,-.6,.6)*.7,-1,0]); N=n0*(1-s)[:,None]+n1*s[:,None]; q=(py-p0)/(e-p0); W=(wt*(1-s)+wb*s)*np.clip((1-q)/tail,0,1)**.62; W=np.maximum(W,.06); H=th*np.clip((1-q)/tail,.0,1)**.5+.05; H[0]*=.7
    V,Q,U,I=feather(P,N,W,W,H,H*.8,rng,step=1.6,res=.50,lam=(2.6,1.25),amp=(.62,.34),curl=.05,fray=(34,fr),lower=(1,0,0),flat=flat); B.add(V,Q,U); return I
def veil(rng):
    B=Bag(); j=lambda a: rng.uniform(-a,a)
    ends={-8:600,-7:545,-6:566,-5:528,-4:578,-3:540,-2:606,-1:560,0:718,1:640,2:556,3:586,4:534,5:572,6:545,7:590,8:552}
    for i in range(-4,5):       # 主片：九条宽带
        ribbon(B,rng,i*10.2+j(1),i*4.15-.8+j(.3),ends[i]+j(5),3.35+j(.3),2.55+j(.35),lay=.25*(i%2),lift=.0 if i else .7,th=1.2 if i else 1.7,tail=rng.uniform(.22,.36) if i else .5)
    for i in range(-4,4):       # 压在缝后面的一层
        ribbon(B,rng,(i+.5)*10.2,(i+.5)*4.15-.8+j(.5),rng.uniform(470,585),3.2,2.4,lay=1.5,tail=rng.uniform(.25,.45))
    for i in range(-3,4): ribbon(B,rng,i*11,i*4.6-.8+j(.8),rng.uniform(430,520),3.6,2.9,lay=2.7,tail=.3)
    for i in range(12):         # 面上的细蜡丝
        a=rng.uniform(-38,38); ribbon(B,rng,a,a*.41-.8,rng.uniform(420,640),.75,.6,lay=-.75,th=.6,tail=.6,start=rng.uniform(186,260),flat=None,am=1.6)
    for s in (1,-1):            # 外侧单独挂着的几条：和主片之间有一道黑缝
        for a0,xb,e,w in ((50,20.3,560,2.7),(60,22.6,520,2.6),(70,24.6,600 if s<0 else 548,2.4),(78,25.4,470,1.8)): ribbon(B,rng,s*a0+j(1),s*xb-.8+j(.3),e+j(8),w*1.25,w*.72,lay=.6 if a0<75 else 1.6,s0=196,s1=276,tail=.34,fr=.07)
        ribbon(B,rng,s*31,s*13,215,.55,.4,lay=-.2,start=170.5,th=.7,tail=.7,flat=None)      # 横过眼缝的一根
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
            q=i/10; a=np.array([s*(29.5+j(.8)),-26+14*q+j(1),188+26*q]); b=np.array([s*(45+15*np.sin(q*2.2)+j(2.5)),-13+7*q+j(2),236+26*(1-q)+j(4)]); m1=np.array([s*(30.5+1.5*q),-26+12*q,a[2]+16]); m2=a*.32+b*.68+np.array([s*-3.5,-2.5,5.0]); w=rng.choice([1.0,1.6,2.3]); V,Q,U,I=feather(np.array(fzz([a,m1,m2,b])),(s*.55,-.8,.25),[w*.4,w,w*.9,w*1.1,w*.5],[w*.4,w,w*.9,w*1.1,w*.5],w*.55,w*.35,rng,lam=(1.8,.9),amp=(.4,.2),fray=(16,.10),lower=(0,0,-1)); B.add(V,Q,U)
    return B
if __name__=='__main__':
    import time; from PIL import Image; from crown import shell,spikes,skull; t=time.time(); rng=np.random.default_rng(11); W='/home/user/work/b2/'; Vs=[];Qs=[];o=0
    f=skull(); a=f.mesh(.9); b=base(arms=False,boots=False).mesh(1.0,lo=(-90,-70,fz(420)),hi=(90,60,fz(196))); sh=shell(rng)[:2]; parts=[sh,spikes(rng).get()[:2],a,b,veil(np.random.default_rng(7)).get()[:2],temple(np.random.default_rng(9)).get()[:2]]
    for x,y in parts: Vs.append(np.asarray(x,np.float32)); Qs.append(y+o); o+=len(x)
    V=np.vstack(Vs);Q=np.vstack(Qs).astype(np.int32); print([len(p[0]) for p in parts],round(time.time()-t,1)); N=normals(V,Q); A=ao(V,Q,N,56,1700,bias=.35)
    ims=[(lambda s:s.image(clay(s,N,A)))(Shot(V,Q,yaw=y,W=440,H=760,cx=cx,cz=fz(185),scale=2.9)) for y,cx in ((0,0),(38,0),(90,-10),(180,0))]; Image.fromarray(strip(ims)).save(W+'head.png')
    ims=[(lambda s:s.image(clay(s,N,A)))(Shot(V,Q,yaw=y,W=300,H=800,cx=cx,cz=fz(430),scale=1.35)) for y,cx in ((0,0),(38,0),(90,-40))]; Image.fromarray(strip(ims)).save(W+'veil.png'); print(round(time.time()-t,1))
