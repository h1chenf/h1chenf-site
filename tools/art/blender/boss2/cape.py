"""两片硬披风尾 + 腿间两条窄布尾。按裁片思路做：先定内外两条边在空间里的走向，再按撕裂的下摆轮廓收长度，最后压上刀褶。"""
import numpy as np
from scipy import ndimage as ndi
from sdfkit import *
from body import *
INNER=[(50,46,246),(45,43,266),(46,40,292),(49,39,350),(57,37,400),(62,36,480),(70,38,560),(76,43,630),(84,54,715),(91,64,782),(100,78,842),(113,94,892),(129,110,935)]
OUTER=[(72,50,246),(81,53,266),(86,54,292),(89,56,345),(100,59.5,400),(105.5,63,440),(113,71,500),(122,80,560),(129,90,633),(143.5,108,717),(158,126,780),(177,149,843),(200,180,905),(224,213,951)]
HEM=[(91,801),(95,797),(105.5,829),(110,822),(125.5,866),(131,849),(178,935),(173.5,909),(224,951)]     # 背视图里量的 (X,py)：尖、缺口、尖……
def surf(n=400):
    a=curve(xyz(INNER),n=n); b=curve(xyz(OUTER),n=n); return a,b
def xyz(p): a=np.asarray(p,float); return np.stack([a[...,0],a[...,1],GZ-a[...,2]],-1)
def smst(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
#      起点u 终点u 宽0 宽1 高0  高1  生  灭  偏    （沿披风从上到下；生灭是这道褶出现和化开的位置）
FOLD=[(.15,.11,.034,.066,2.8,5.6,-1,2,.35),(.37,.31,.040,.082,3.4,7.6,-1,2,.45),(.61,.55,.038,.060,3.0,4.6,-1,2,-.30),(.83,.79,.040,.078,3.2,6.6,-1,2,.40),
 (.07,.12,.018,.030,1.9,1.0,-1,.40,0),(.255,.21,.020,.034,2.2,1.3,-1,.52,.2),(.49,.45,.020,.030,2.3,1.4,-1,.36,-.2),(.72,.71,.020,.036,2.1,1.4,-1,.48,.2),(.93,.90,.018,.030,1.8,1.2,-1,.58,0),
 (.24,.20,.026,.034,1.8,2.6,.44,2,-.3),(.44,.43,.024,.040,1.6,3.0,.30,.86,.3),(.70,.67,.026,.036,1.6,2.8,.52,2,.3),(.93,.93,.02,.030,1.2,2.2,.60,2,-.3)]
def pleat(u,t,s=0.0):
    """褶子：肩头收得又细又密，往下几道并成一道、越来越宽；每道的脊线都会左右游一点，褶背缓、褶腹陡。"""
    h=np.zeros_like(u)
    for k,(c0,c1,w0,w1,a0,a1,b,d,sk) in enumerate(FOLD):
        ph=k*2.1+s*3.7; c=c0+(c1-c0)*t**.8+(.010+.020*t)*np.sin(t*(5.2+.7*(k%3))+ph)+.010*np.sin(t*13+ph*1.7)*t; w=(w0+(w1-w0)*smst(t,0,.8))*(1+.22*np.sin(t*7+ph)); a=(a0+(a1-a0)*smst(t,.02,.75))*smst(t,b,b+.16)*(1-smst(t,d-.18,d))*(1+.18*np.sin(t*9+ph*.6)); x=(u-c)/w; x=np.where(x>0,x*(1+sk),x*(1-sk)); h+=a*np.exp(-np.abs(x)**1.7)
    h+=.45*np.sin(u*9+t*6+s)*smst(t,.1,.4)+.22*np.sin(u*23-t*17+s*2)*smst(t,.05,.3)
    return h-1.4*np.exp(-(u/.03)**2)-1.8*np.exp(-((1-u)/.03)**2)      # 两条布边往里卷一点
def panel(sg=1,nu=260,nv=560,thick=0.95,seed=0.0):
    a,b=surf(); tt=np.linspace(0,1,len(a)); 
    # 把量来的下摆点反查成 (u,t)
    U,Tt=np.meshgrid(np.linspace(0,1,241),tt,indexing='ij'); G=a[None]*(1-U[...,None])+b[None]*U[...,None]; pts=[]
    for x,py in HEM:
        d=(G[...,0]-x)**2+(G[...,2]-(GZ-py))**2; i=np.unravel_index(np.argmin(d),d.shape); pts.append((U[i],Tt[i]))
    pts=np.array(pts); pts[0,0]=0; pts[-1]=(1,1); o=pts[:,0]; o=np.maximum.accumulate(o+np.arange(len(o))*1e-4); o=o/o[-1]
    us=np.unique(np.r_[np.linspace(0,1,nu),o]); te=np.interp(us,o,pts[:,1])
    # 尖角稍微内弯，不是直线锯齿
    for k in range(len(o)-1):
        m=(us>o[k])&(us<o[k+1]); q=(us[m]-o[k])/(o[k+1]-o[k]); te[m]+=(-.016 if pts[k+1,1]>pts[k,1] else .006)*np.sin(q*np.pi)*min(1,(o[k+1]-o[k])/.12)
    rg=np.random.default_rng(int(seed*10)+3); te+=.0011*np.sin(us*41+seed)-.0042*np.interp(us,np.linspace(0,1,90),np.abs(rg.normal(0,1,90))**1.6*.5)      # 撕口上细碎的毛边
    v=np.linspace(0,1,nv); T=v[None]*te[:,None]; Uu=np.repeat(us[:,None],nv,1); ia=np.stack([np.interp(T,tt,a[:,k]) for k in range(3)],-1); ib=np.stack([np.interp(T,tt,b[:,k]) for k in range(3)],-1); P=ia*(1-Uu[...,None])+ib*Uu[...,None]
    dt=np.gradient(P,axis=1); du=np.gradient(P,axis=0); N=unit(np.cross(du,dt)); N*=np.sign((N*np.array([-.6,.8,0])).sum(-1,keepdims=True)+1e-9)   # 朝后内侧
    bow=5.0*np.sin(np.pi*Uu)*smst(T,.05,.5); H=pleat(Uu,T,seed); P=P+N*(H-4.0+bow)[...,None]
    dt=np.gradient(P,axis=1); du=np.gradient(P,axis=0); N2=unit(np.cross(du,dt)); N2*=np.sign((N2*N).sum(-1,keepdims=True)+1e-9)
    return shell(P,N2,thick*(1+.5*np.exp(-((1-v)[None]*te[:,None]*40)**2)),sg)
def shell(P,N,th,sg=1):
    """给曲面网格加厚并封边，返回四边面。"""
    n,m=P.shape[:2]; th=np.broadcast_to(th,(n,m)) if np.ndim(th) else np.full((n,m),th); A=(P+N*th[...,None]/2).reshape(-1,3); B=(P-N*th[...,None]/2).reshape(-1,3); V=np.vstack([A,B]); k=n*m; id=np.arange(k).reshape(n,m)
    q=np.stack([id[:-1,:-1],id[1:,:-1],id[1:,1:],id[:-1,1:]],-1).reshape(-1,4); Q=[q,q[:,::-1]+k]
    for l in (id[0,:],id[-1,::-1],id[::-1,0],id[:,-1]): Q.append(np.stack([l[:-1],l[1:],l[1:]+k,l[:-1]+k],1))
    Q=np.vstack(Q); c=np.cross(V[q[:,2]]-V[q[:,0]],V[q[:,3]]-V[q[:,1]]).sum(0)
    # 法线朝外：正面 q 的法线应与 N 同向
    if (np.cross(V[q[:,2]]-V[q[:,0]],V[q[:,3]]-V[q[:,1]])*N[:-1,:-1].reshape(-1,3)).sum()<0: Q=Q[:,::-1]
    if sg<0: V=V*np.array([-1,1,1]); Q=Q[:,::-1]
    return V.astype(np.float32),Q.astype(np.int32)
def tail(x0,x1,tip,y0,y1,w,seed,top=462,nu=26,nv=260):
    """腿间窄布尾：上宽下尖，边缘微卷。"""
    v=np.linspace(0,1,nv); u=np.linspace(-1,1,nu); py=top+(tip-top)*v; c=lerpk(v,[(0,x0),(.4,(x0+x1)/2+1),(1,x1)]); y=lerpk(v,[(0,y0),(.5,(y0+y1)/2-1.5),(1,y1)])+1.2*np.sin(v*9+seed); W=w*np.clip(1-v,0,1)**.62*(1+.05*np.sin(v*23+seed))+.12
    X=c[None]+u[:,None]*W[None]; Y=y[None]-2.2*(1-u[:,None]**2)*(W/w)[None]+.8*np.sin(u[:,None]*5+v[None]*6+seed)*(W/w)[None]; P=np.stack([X,Y,np.repeat(fz(py)[None],nu,0)],-1); N=unit(np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1))); N*=np.sign(-N[...,1:2]+1e-9); return shell(P,N,.9)
def tails(): return [tail(-17.5,-21.5,786,-26,-20,8.0,.3),tail(17.5,20.5,702,-26,-21,7.6,1.9)]
def cat(ms):
    Vs,Qs,o=[],[],0
    for V,Q in ms: Vs.append(V); Qs.append(Q+o); o+=len(V)
    return np.vstack(Vs),np.vstack(Qs)
def cape(): return [panel(1,seed=.0),panel(-1,seed=1.3)]
if __name__=='__main__':
    from PIL import Image; import time; t=time.time(); V,Q=cat(cape()+tails()); print(len(V),time.time()-t); N=normals(V,Q); A=ao(V,Q,N,48,1400,bias=.7); W='/home/user/work/b2/'
    ims=[(lambda s:s.image(clay(s,N,A)))(Shot(V,Q,yaw=y,W=520,H=720,cz=fz(620),cx=(60 if y==90 else 0),scale=1.02)) for y in (0,38,90,180)]; Image.fromarray(strip(ims)).save(W+'cape.png')
    for v in ('front','side','back'): overlay_ref(V,Q,v,W,f'cmp_{v}.png',box=(270,260,760,965) if v!='side' else (440,260,680,965),k=.33)
    Image.fromarray(strip([np.asarray(Image.open(W+f'cmp_{v}.png')) for v in ('front','side','back')])).save(W+'cmp_cape.png'); print(time.time()-t)
