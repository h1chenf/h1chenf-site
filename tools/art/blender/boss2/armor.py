"""胸前的骨脊和肋（胸口骨网在 chest.py，背在 back.py，胯和腰在 hips.py，腿和靴在 legs.py）。
全是贴着底形走的参数骨片（shards.py）：只在角色左侧（+X）算一遍位置，右侧镜像、换一套随机数。"""
import numpy as np
from sdfkit import *
from body import *
from shards import *
from strands import lift
DARK,STEEL,BONE=0,1,2
def on(b,view,pts,off,s=1):
    """视图像素点列 → 表面外 off 处的 3D 点。front 用图左半（角色右侧），s=+1 时翻到左侧；side 默认左侧。
    落在剪影外的点：先找最近的剪影内点，再往外补回差的距离（甲件翘出身体的部分就是这么来的）。"""
    P=np.asarray(pts,float); off=np.broadcast_to(off,(len(P),)); Q=P.copy()
    if view=='front' and s>0: Q[:,0]=2*CXF-Q[:,0]
    X,N,fc=lift(b,view,Q,flip=(view=='side' and s<0)); bad=np.isnan(X[:,0])
    if bad.any():
        c={'front':(CXF+(58 if s>0 else -58)) if P[:,1].mean()>500 else CXF,'back':CXB,'side':CYS+(10 if P[:,1].mean()>660 else -4)}[view]
        for i in np.flatnonzero(bad):
            d=np.sign(c-Q[i,0]); q=np.repeat(Q[i:i+1],60,0); q[:,0]+=d*np.linspace(.4,24,60); Xi,Ni,_=lift(b,view,q,flip=(view=='side' and s<0)); ok=np.flatnonzero(~np.isnan(Xi[:,0]))
            if len(ok): j=min(ok[0]+2,59); j=j if not np.isnan(Xi[j,0]) else ok[0]; sh=abs(q[j,0]-Q[i,0]); X[i]=Xi[j]+unit(Ni[j])*sh*.9; N[i]=Ni[j]
        ok=~np.isnan(X[:,0]); i=np.arange(len(X)); X=np.stack([np.interp(i,i[ok],X[ok,k]) for k in range(3)],1); N=np.stack([np.interp(i,i[ok],N[ok,k]) for k in range(3)],1)
    k=min(9,len(N)//2*2-1); k=max(k,1); N=unit(np.stack([np.convolve(np.pad(N[:,c],k//2,mode='edge'),np.ones(k)/k,'valid') for c in range(3)],1)); return X+N*off[:,None],N
def ndi_smooth(x,k=9):
    k=min(k,max(1,len(x)//2*2-1)); return np.convolve(np.pad(x,k//2,mode='edge'),np.ones(k)/k,'valid')
class Kit:
    def __init__(s,b): s.b=b; s.st=Bag(); s.bo=Bag(); s.todo=[]
    def add(s,P,N,w,t,mat=STEEL,seed=0,**kw): s.todo.append((np.asarray(P,float),np.asarray(N,float),w,t,mat,kw))
    def view(s,view,pts,w,t,off=1.0,mat=STEEL,mir=True,**kw):
        C=curve(np.asarray(pts,float),step=2.0); u=arclen(np.c_[C,np.zeros(len(C))]); u=u/u[-1]; of=np.interp(u,np.linspace(0,1,len(off)),off) if np.ndim(off) else off; X,N=on(s.b,view,C,of,1); X=np.stack([ndi_smooth(X[:,i],5) for i in range(3)],1); s.todo.append((X,N,w,t,mat,dict(kw,mir=mir)))
    def bake(s,rng):
        for P,N,w,t,mat,kw in s.todo:
            kw=dict(kw); mir=kw.pop('mir',True); wl=kw.pop('wl',None); hb=kw.pop('hb',.5); lo=kw.pop('lower',None)
            for sg in ((1,-1) if mir else (1,)):
                m=(lambda a: np.asarray(a,float)) if sg>0 else mirror; k=dict(fray=(15,.09),lam=(3.0,1.5,.8),amp=(.55,.32,.15),curl=.14,cap=(1.0,1.0)); k.update(kw); j=np.linspace(0,len(P)-1,min(len(P),max(5,len(P)//3))).astype(int); W=np.array(w,float)*rng.uniform(.96,1.04,len(w))
                V,Q,U,I=feather(m(P[j]),m(N),W if wl is None else np.array(wl,float),W,np.array(t,float),np.array(t,float)*hb,rng,lower=None if lo is None else m(np.array(lo,float)),**k); (s.st if mat==STEEL else s.bo).add(V,Q,U)
def armor(b,rng):
    K=Kit(b); V=K.view
    # ---- 胸：骨脊和肋（面纱挡住的地方也做实）
    V('front',[(CXF,p) for p in (252,272,300,340,380,420,446,476)],[.8,4.0,5.6,4.6,3.8,3.2,4.0,.3],[1,2.6,3.4,3.0,2.6,2.2,2.6,.3],off=.6,mir=False,lower=(1,0,0),ridge=1.2)
    for i in range(7):
        p=302+17*i; w=62-abs(p-300)*.20; V('front',[(CXF-2,p+17),(CXF-13,p+12),(CXF-26,p+1),(CXF-w*.72,p-12),(CXF-w*.88,p-24)],[2.4,3.0,2.6,1.9,.2],[1.7,1.9,1.7,1.3,.2],off=.5)
    K.bake(rng); chest(b,rng,K.st,K.bo); return K.st,K.bo
# 胸口的骨网：正视图左半边描的，从肩头的骨结往胸骨收
CHEST=[([(446,262),(457,271),(464.5,280),(468.3,291),(471,300),(476,312)],[1.5,2.2,2.1,1.9,1.6,.3]),([(459,255),(464.5,261),(473.3,268.7),(482,280),(487,288)],[1.4,2.1,2.3,2.0,.9]),([(456,230),(458.3,237.5),(463.3,248.7),(467,261),(471,270)],[1.4,2.0,2.0,2.1,1.4]),([(487,234),(483.3,238.7),(477,246),(471,253.7),(467,261)],[.8,1.7,1.9,1.8,1.6]),([(488,247),(482,250),(474.5,257.5),(468,265)],[.7,1.5,1.6,1.4]),
 ([(450,262),(462,275),(473.3,285),(483.3,295),(488,302)],[1.8,2.4,2.4,1.9,.6]),([(467,295),(477,302.5),(484.5,307.5),(489,313)],[.8,1.7,1.7,.6]),([(464.5,280),(470,281),(477,277),(481,279)],[1.3,1.1,1.1,1.3]),([(468.3,291),(473,287),(476,287.5)],[1.2,1.0,1.2]),([(463,249),(469,250),(475,248.4)],[1.2,1.0,1.1]),([(454,268),(455,276),(459,285),(465,292)],[1.3,1.1,1.0,.4]),([(451,310),(467,323.7),(479.5,333.7),(487,340)],[.3,1.3,1.5,.6]),([(453,318),(460,334),(473,347.5),(486,358)],[.3,1.2,1.4,.5])]
def chest(b,rng,st,bo):
    from legs import Kit as LK, crisp
    K=LK(b)
    for p,w in CHEST: crisp(K,p,K.L.front,w,1.1)
    K.fill(b,rng,26,5,15,r=(.5,.85),box=((8,-70,fz(305)),(66,20,fz(232))),off=.9,kind='l')      # 大筋之间再拉几条细的，孔洞大小不匀
    s,o=K.bake(rng); 
    if s.V: st.add(*s.get())
    bo.add(*o.get())
