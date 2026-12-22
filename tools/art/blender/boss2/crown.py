"""骨冠：先搭一圈光滑的头壳、冠口的齿和刺根，再把三张造型图里梳出来的骨肋压上去，图上暗的地方往里沉成缝和孔。
大刺和小荆刺另用参数骨片，保证尖是利的。壳里是一颗暗色的颅。
极坐标 a：0 正前，+90 角色左（+X），180 正后。"""
import numpy as np
from sdfkit import *
from body import *
from shards import *
from chisel import chisel
from comb import comb, strand
from scipy import ndimage as ndi
BONE=2
# 头壳外形：(py, 半宽, 前Y, 后Y)。前壁直上到冠口，后面是斜下去的颅顶
SHELL=[(196,29.0,-47.5,31),(182,29.8,-49.5,33),(172,30.8,-51.2,33),(160,31.9,-52.2,31.5),(150,32.4,-52.4,28.5),(143,32.2,-52,22),(138,31.2,-51,14),(134.5,29.0,-49,6),(132.3,22.5,-42,-2),(131.2,13,-32,-9),(130.7,.6,-21,-20)]
_S=np.array(SHELL,float); _O=np.argsort(_S[:,0])
def _row(py): py=np.asarray(py,float); return [np.interp(py,_S[_O,0],_S[_O,c]) for c in (1,2,3)]
def ring(py,ang,off=0.0):
    """头壳上一点；off 向外。"""
    py=np.asarray(py,float); a=np.radians(np.asarray(ang,float)); w,yf,yb=_row(py); cy=(yf+yb)/2; ry=(yb-yf)/2; B=np.broadcast(py,a).shape
    return np.stack([np.broadcast_to((w+off)*np.sin(a),B),np.broadcast_to(cy-(ry+off)*np.cos(a),B),np.broadcast_to(fz(py),B)],-1)
def surf(py,a,off=0.0,wall=False):
    """头壳表面点和朝外的法线（穹顶处自动转成朝上）。wall=True 时冠口以上沿前壁直上。"""
    py,a=np.broadcast_arrays(np.asarray(py,float),np.asarray(a,float))
    if wall and (py<136).any():
        q=np.maximum(py,136); P,N=surf(q,a,off); P[...,2]+=q-py; return P,N
    P=ring(py,a); U=ring(py,a+.6)-ring(py,a-.6); D=ring(np.minimum(py+.9,205),a)-ring(np.maximum(py-.9,130.8),a); N=unit(np.cross(D,U)); c=np.array([0,-11,fz(166)]); s=np.sign(((P-c)*N).sum(-1,keepdims=True)); N=N*np.where(s==0,1,s); return P+N*np.asarray(off,float)[...,None],N
MX,MB=506.8,518.0          # 正视图、背视图里骨冠的中线
def va(view,x,py):
    """视图像素 → 头壳角度（右半边为正）。超出轮廓的夹在轮廓线上。"""
    w,yf,yb=_row(py if view=='b' else np.maximum(py,136)); x=np.asarray(x,float)
    if view=='f': return np.degrees(np.arcsin(np.clip(np.abs(x-MX)/w,0,1)))
    if view=='b': return 180-np.degrees(np.arcsin(np.clip(np.abs(MB-x)/w,0,1)))
    return np.degrees(np.arccos(np.clip(((yf+yb)/2-(x-450))/((yb-yf)/2),-1,1)))
class Sculpt:
    """往场里加骨条。坐标是视图像素。"""
    def __init__(s,f,rng): s.f=f; s.rng=rng
    def path(s,view,pts,sg,off=.4,step=.9):
        p=np.array(pts,float); C=curve(np.c_[p,np.zeros(len(p))],step=.6)[:,:2]; P,_=surf(C[:,1],va(view,C[:,0],C[:,1])*sg,off,wall=view!='b'); P=curve(P,step=step); return P,s.nrm(P)
    def nrm(s,P):
        """三维点朝外的方向：前壁朝外、顶上朝上。"""
        c=np.array([0,-12,0.]); d=np.c_[P[:,:2]-c[:2],np.zeros(len(P))]; up=np.clip((P[:,2]-fz(141))/9,0,1)[:,None]; return unit(unit(d)*(1-.8*up)+np.array([0,0,1.])*up)
    def rod(s,P,N,w,t=1.0,k=1.15,e=1.12,fib=(5,.30),rough=.20,tag='rib'):
        n=len(P); u=np.linspace(0,1,n); w=np.interp(u,np.linspace(0,1,len(np.atleast_1d(w))),np.atleast_1d(w)); l=arclen(P); R=w*(1+rough*(vnoise(l/4.2,0*l,int(s.rng.integers(1,9999)))*2-1))
        s.f.shard(P,N,np.cross(tangents(P),N),R,R,R*t,R*.9,k=k,e=e,mat=BONE,fib=fib,seed=int(s.rng.integers(1,9999)),rnd=.10,tag=tag)
LOW=[(0,187),(9,186),(16,183),(27,180),(38,177.5),(52,172.5),(62,169),(72,167),(80,163.5),(92,165.5),(105,170),(120,174),(134,180),(150,184),(168,186),(180,190)]      # 骨壁下沿
def low(a): L=np.array(LOW,float); return np.interp(np.abs(a),L[:,0],L[:,1])
def shell(rng):
    """光滑的底形：头壳、冠口一圈高低不齐的齿、眉心那道脊、太阳穴的骨节和往后甩的两根角。"""
    f=Field(); loft(f,[(fz(p),0,(a+b)/2,w,(b-a)/2) for p,w,a,b in SHELL],k=0,e=2.0,mat=BONE,step=1.5,sm=2.0); S=Sculpt(f,rng)
    for a in np.r_[np.arange(-56,57,8.6),np.arange(74,150,15),-np.arange(74,150,15)]:
        a=a+rng.uniform(-2.4,2.4); t=np.interp(abs(a),[0,12,24,36,60,100,146],[113,117,122,126,129,132,134])+rng.uniform(-3.5,3.5); p=np.r_[np.linspace(150,t,8)]; P,_=surf(p,np.full(8,a)+np.linspace(0,rng.uniform(-3,3),8),.1,wall=True); P=curve(P,step=1.0); S.rod(P,S.nrm(P),[2.2,2.4,2.0,1.3,.2],t=.7,k=1.3,e=1.2)
    P,_=S.path('f',[(MX,128),(MX,146),(MX,164),(MX,182),(MX,194)],1,.5); S.rod(P,S.nrm(P),[3.0,2.6,2.0,2.0,1.0],k=2.0); P,_=S.path('b',[(MB,133),(MB,150),(MB,168),(MB,180),(MB,192),(MB,203)],1,.5); S.rod(P,S.nrm(P),[2.0,2.4,3.0,4.0,2.4,1.4],k=2.0)
    for sg in (1,-1):
        P,_=S.path('s',[(434,160.5),(441,159.6),(448,160.4)],sg,.5); S.rod(P,S.nrm(P),[2.8,4.0,2.8],k=2.6)
        P,_=S.path('s',[(441,160.5),(447,155.6),(453,152)],sg,1.0); P=curve(np.vstack([P[:-1],np.array([(31.4,7,fz(149.6)),(32.2,14.5,fz(146.6)),(33.6,22.5,fz(143)),(36,31,fz(137.8)),(39.4,39.4,fz(130.6))])*[sg,1,1]]),step=.9); S.rod(P,S.nrm(P),[2.9,2.5,2.4,2.3,1.9,1.3,.55],k=1.9)      # 斜着往后上方甩出去的角：正侧背三张图里都是它
        P=curve(np.array([(17.5,24.5,fz(178)),(22.6,18.4,fz(173)),(27.6,21.6,fz(169)),(35,29,fz(165)),(44,36.4,fz(160.4)),(50,41,fz(157))])*[sg,1,1],step=.9); S.rod(P,S.nrm(P),[1.4,2.5,2.9,2.5,1.5,.7],k=2.2)
    return f
BOX={'front':(436,56,580,208),'side':(380,56,508,208),'back':(452,56,584,216)}; RS=6; _M={}
def img(v):
    if v not in _M: _M[v]=(comb(v,BOX[v],RS,it=2,run=1.8,sharp=.55)[0],strand(v,BOX[v],RS))
    return _M[v]
def views(V,N):
    """每个顶点归哪张图管（正、侧、背的权），和它在那张图上的像素。侧视图管左右两边。"""
    hz=np.hypot(N[:,0],N[:,1])+1e-6; ca=-N[:,1]/hz; st=lambda x,a,b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); f,b=st(ca,.36,.62),st(-ca,.36,.62); k=st(hz,.12,.38); py=GZ-V[:,2]
    return ((f*k,'front',V[:,0]+MX,py),((1-f-b)*k,'side',V[:,1]+450,py),(b*k,'back',MB-V[:,0],py))
def at(M,v,px,py): b=BOX[v]; return ndi.map_coordinates(M,[(np.asarray(py)-b[1])*RS-.5,(np.asarray(px)-b[0])*RS-.5],order=1,mode='nearest')
def tone(V,N):
    T=np.zeros(len(V)); W=np.zeros(len(V))
    for w,v,px,py in views(V,N): T+=w*at(ndi.gaussian_filter(img(v)[0],.25*RS),v,px,py); W+=w
    return np.where(W>.3,T/np.maximum(W,1e-3),-1).astype(np.float32)
def press(f,rng,h):
    """把图上的骨肋压到底形上。返回 (V, Q, 洞的深浅)。"""
    V,Q=f.mesh(h); V=smoothc(V,Q,3,.5); N=normals(smoothc(V,Q,int(12*(.5/h)**2),.5),Q); H=np.zeros(len(V)); G=np.zeros(len(V)); E=np.zeros(len(V)); py=GZ-V[:,2]
    for w,v,px,p in views(V,N):
        M,fb=img(v); a1=ndi.gaussian_filter(M,.3*RS); g=np.clip((.47-a1)/.20,0,1); g=g*g*(3-2*g); di=ndi.distance_transform_edt(g<.35)/RS; near=np.exp(-(di/4.0)**2); R=chisel(M,RS,big=(1.35,.13,1.3,4.6),amp=1.05,sc=.8,slope=(.7,1.0),minlen=3,soft=.10)+.14*fb+near*(.55*np.minimum(di,1.6)-.8); H+=w*at(R,v,px,p); G+=w*at(g,v,px,p); E+=w*at(np.clip((.26-a1)/.12,0,1),v,px,p)
    a=np.degrees(np.arctan2(V[:,0],-(V[:,1]+12))); lo=low(a)+2.2*(noise3(np.stack([a/7,0*a,0*a],1),5)-.5)*2; cut=np.clip((py-lo+.6)/1.8,0,1); cut=cut*cut*(3-2*cut); G=np.clip(G,0,1)*(1-cut)      # 下沿以下往里收，塞在面纱和鬓片后面
    V=V+N*((H*(1-G)-(1.7+4.0*E)*G)*(1-cut)-4.2*cut)[:,None]; V=smoothc(V,Q,1,.3); return grain(V,normals(V,Q),.12,7),Q,np.maximum(np.clip(E*1.2,0,1)*(1-cut),cut)
# ---- 刺：(根,尖,半宽,半厚,正面朝向,弯) 参数骨片；根部在场里先铺好喇叭口 ----
def spikes(rng,f):
    B=Bag(); S=Sculpt(f,rng); j=lambda a=1.0: rng.uniform(-a,a)
    def sp(pts,w,t,n,sl=1,fr=.12,edge=(1,0,0),root=.45,fl=1.35):
        """pts 从根到尖的关键点；w/t 沿程半宽/半厚。"""
        P=np.array([(x,y,fz(p)) for x,y,p in pts],float); V,Q,U,I=feather(P,n,w,w,t,np.array(t)*.75,rng,step=.6,res=.42,fray=(12,fr) if fr else None,lam=(3.0,1.5,.8),amp=(.5,.32,.17),lower=edge,curl=.05,ridge=.8); B.add(V,Q,U); C=I['C']; m=len(C); k=max(6,int(m*root)); u=np.linspace(0,1,k); g=1+(fl-1)*(1-u)**2-.30*np.clip((u-.55)/.45,0,1)
        f.shard(C[:k],I['N'][:k],I['S'][:k],I['wr'][:k]*g*.93+.3*(1-u),I['wl'][:k]*g*.93+.3*(1-u),I['ht'][:k]*g,I['ht'][:k]*g*.9,k=2.6,e=1.18,mat=BONE,fib=(5,.25),seed=int(rng.integers(1,9999)),rnd=.12)
        for i in range(sl):
            a=int(rng.uniform(.28,.55)*m); sd=1 if i%2 else -1; e=C[a]+I['S'][a]*sd*I['wr'][a]*.7; B.add(*drop(e,I['T'][a]+I['S'][a]*sd*rng.uniform(.18,.42),I['t'][-1]*rng.uniform(.12,.24),np.mean(w[:2])*rng.uniform(.2,.3),rng,S=I['S'][a],flat=.8))
    sp([(0,-51,152),(0,-52.4,132),(.1,-53.4,116),(-.3,-54.6,96),(-1.2,-55.8,67)],[2.6,3.9,3.4,2.4,.12],[2.2,3.2,2.6,1.7,.1],(0,-1,.05),sl=0,fr=.07,root=.6,fl=1.25)
    sp([(-5.6,-50.8,140),(-7.8,-51.4,126),(-8.4,-52,114),(-9.2,-52,101)],[1.7,1.7,1.2,.1],[1.5,1.3,.9,.1],(-.2,-1,0),sl=0,fr=.1,root=.7); sp([(6.4,-50.8,138),(8.0,-51.4,126),(5.6,-52.6,114.6),(4.0,-53.4,108)],[1.7,1.6,1.0,.1],[1.4,1.2,.8,.1],(.2,-1,0),sl=0,fr=.1,root=.7); sp([(4.6,-53,113),(6.0,-53,110.6),(9.0,-52.4,106)],[.9,.7,.08],[.8,.6,.08],(0,-1,0),sl=0,fr=0,root=.5)
    for s in (1,-1):
        n=(s*.72,-.69,.05); e=(s*.69,.72,0)
        sp([(s*22.4,-37.6,148),(s*24.4,-34.4,134),(s*26.4,-31.4,122),(s*29.0,-28.2,106),(s*31.6,-25.6,91),(s*34.0,-24.0,73+j(1.5))],[4.6,5.4,4.2,2.7,1.6,.12],[3.0,3.6,3.0,2.1,1.3,.1],n,sl=2,edge=e,fr=.10,root=.5,fl=1.3)      # 前侧两根大刺
        sp([(s*15.4,-45.6,138),(s*17.8,-43.6,127),(s*19.6+j(.5),-42,115+j(2))],[2.2,1.5,.1],[1.7,1.1,.1],(s*.5,-.85,0),sl=0,edge=e,root=.6); sp([(s*30.4,-23,140),(s*30.4,-29.4,126),(s*31+j(.5),-31,112+j(2))],[1.9,1.3,.1],[1.5,1.0,.1],(s*.9,-.4,0),sl=0,edge=(0,1,0),root=.6)
        sp([(s*30.6,-4,146),(s*30.2,-1.6,132),(s*30.0,-.4,116),(s*30.4,1.2,95+j(1.5))],[3.0,2.7,1.6,.1],[2.4,2.0,1.2,.1],(s,-.1,0),sl=1,edge=(0,1,0),root=.55); sp([(s*27.6,8.2,143),(s*26.8,8.6,131),(s*27.2,10.2,112+j(2))],[2.5,1.9,.1],[1.9,1.4,.1],(s,.1,0),sl=1,edge=(0,1,0),root=.6)
        sp([(s*33.2,21,143.6),(s*36,31,137.8),(s*39.4,39.4,130.6),(s*43.8,47.4,121)],[1.8,1.8,1.15,.1],[1.5,1.5,1.0,.1],(s*.7,-.6,.35),sl=1,edge=(0,0,-1),root=.35,fl=1.0)     # 斜后上角
        sp([(s*35,29,165),(s*44,36.4,160.4),(s*50,41,157),(s*56,45.8,154.4)],[2.0,1.5,.95,.1],[1.7,1.3,.8,.1],(s*.35,-.35,.87),sl=1,edge=(0,0,-1),root=.35,fl=1.0)       # 斜后下角
        sp([(s*18,21,143),(s*19,25.6,136),(s*20.4,31.4,122+j(2))],[1.7,1.2,.08],[1.4,1.0,.08],(s*.6,.6,.5),sl=0,edge=(0,1,0),root=.5); sp([(s*8.6,17,140),(s*9.6,20,133),(s*11,24,124+j(2))],[1.4,1.0,.08],[1.2,.8,.08],(s*.4,.8,.4),sl=0,edge=(0,1,0),root=.5)
    for i in range(54):   # 骨肋上的小荆刺
        a=rng.uniform(-180,180); p=rng.choice([133,135.5,139,145,152,159,166])
        if abs(a)<30 and p>150: continue
        P,N=surf(np.array([p]),np.array([a]),.6); d=unit(N[0]*rng.uniform(.35,.9)+np.array([0,0,rng.uniform(.4,1.3)])+rng.normal(0,.25,3)); B.add(*drop(P[0],d,rng.uniform(3.5,9.5),rng.uniform(.6,1.1),rng,flat=.75))
    return B
def skull():
    """壳里的暗颅：比骨壳缩进去几个单位，孔里看进去是黑的；脸是一块凹进去的暗面。"""
    f=Field(); f.ellipsoid((0,-13,fz(164.5)),(27.4,35,31.2),k=0,mat=4,n=61,tag='skull'); rows=[(fz(p),0,(a+b)/2,w-3.6,(b-a)/2-4.4) for p,w,a,b in SHELL[:2]]; loft(f,rows,k=8,e=2.0,mat=4,step=1.5,sm=2.0,tag='skull'); return f
def crown(rng,h=.42):
    """返回 骨壳 (V,Q,洞的深浅) 和 参数刺 Bag。"""
    f=shell(rng); B=spikes(rng,f); return press(f,rng,h),B
