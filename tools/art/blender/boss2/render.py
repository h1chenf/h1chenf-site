"""出图：正交光栅 + 顶点 AO + 面光软阴影（从灯的方向再光栅几遍深度图）。白模和上色都用它。"""
import numpy as np
from sdfkit import *
from body import fz
def ldir(yaw,el):
    """灯的方向（从物体指向灯）。yaw 0 = 正前方，90 = 角色左侧；el 仰角。"""
    a,e=np.radians([yaw,el]); return np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)])
def shadow(V,Q,P,L,soft=7.0,n=8,res=1400,bias=1.2,seed=0):
    """P 各点对方向光 L 的可见度 0..1；soft 半角（度），n 个抖动样本取平均。"""
    rng=np.random.default_rng(seed); t=unit(np.cross(L,[.13,.31,.94])); b=np.cross(L,t); s=np.tan(np.radians(soft)); i=np.arange(n); rr=np.sqrt((i+.5)/n)*s; ph=i*2.39996+rng.uniform(0,6); return soft_shadow(V,Q,P,unit(L+t*(rr*np.cos(ph))[:,None]+b*(rr*np.sin(ph))[:,None]),res,4.0,bias)
def light(shot,V,Q,N,A,base,rough=.6,spec=.25,lights=(),amb=((.30,.31,.34),(.16,.15,.14)),expo=1.0,shadows=True,ns=8,flip=True,wrap=0.0,env=None):
    """base 每个可见像素的线性颜色 (m,3) 或一个颜色；lights=[(方向,颜色,强度,软度,投影?)]。"""
    n=unit(shot.attr(N)); vd=-shot.R[2]; nv=n@vd; n=np.where(nv[:,None]<0,n-2*nv[:,None]*vd,n) if flip else n; nv=np.clip(n@vd,.02,1); a=np.clip(shot.attr(A),0,1); P=shot.attr(V).astype(np.float32); base=np.broadcast_to(np.asarray(base,float),(len(n),3)); rough=np.broadcast_to(np.asarray(rough,float),(len(n),)); spec=np.broadcast_to(np.asarray(spec,float),(len(n),))
    up=n[:,2:3]*.5+.5; out=base*(np.array(amb[0])*up+np.array(amb[1])*(1-up))*(a**1.25)[:,None]; ex=2/np.maximum(rough,.08)**4-2; ex=np.clip(ex,1,900)
    for i,(L,c,k,soft,cast) in enumerate(lights):
        L=unit(np.asarray(L,float)); nl=np.clip(n@L,0,1); nw=np.clip((n@L+wrap)/(1+np.asarray(wrap)),0,1); sh=shadow(V,Q,P+n.astype(np.float32)*.5,L,soft,ns,seed=i) if (cast and shadows) else 1.0; h=unit(L+vd); nh=np.clip(n@h,0,1); sp=spec*(ex+2)/8*nh**ex*nl*(1+3*(1-nv)**5); sh=sh*(.45+.55*a); out=out+(base*nw[:,None]*(1-spec*.4)[:,None]+sp[:,None])*(np.array(c)*k)[None]*np.broadcast_to(sh,nl.shape)[:,None]
    if env is not None: rf=n*(2*(n@vd))[:,None]-vd; rf=rf@np.stack([shot.R[0],-shot.R[2],shot.R[1]],1); fr=spec+(1-spec)*(1-nv)**5*np.clip(1-rough,0,1)*.8; out=out+(env(rf)*fr*(a**1.5)*(1.1-rough)*.55)[:,None]
    return tone(out*expo)
def tone(x): x=np.maximum(x,0); y=x*(1+x/9)/(1+x*.82); return 255*np.clip(y,0,1)**(1/2.2)      # 肩部压一点高光
def srgb(c): return (np.asarray(c,float)/255)**2.2
STUDIO=[(ldir(-38,46),(1.0,.97,.92),2.35,9,True),(ldir(62,18),(.80,.88,1.0),.42,0,False),(ldir(158,38),(.92,.96,1.0),.95,8,True),(ldir(-150,30),(1.0,.95,.9),.45,0,False)]
