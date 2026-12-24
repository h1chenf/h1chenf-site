"""隐式体雕刻的 Python 层：曲线、链、甲片、出网格、快速预览和 AO。单位：参考图像素（1 = 1 px）。
坐标：X 右（正视图里画面右 = 角色左手边），Y 向后（角色脸朝 -Y），Z 向上，地面 Z=0。"""
import ctypes as C, numpy as np, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
SO = os.environ.get('SDFKIT_SO', os.path.expanduser('~/.cache/taper_sdfkit.so'))
def _lib():
    src = os.path.join(HERE, 'sdfkit.c')
    if not os.path.exists(SO) or os.path.getmtime(SO) < os.path.getmtime(src):
        os.makedirs(os.path.dirname(SO), exist_ok=True)
        subprocess.check_call(['gcc','-O3','-march=native','-ffast-math','-fopenmp','-shared','-fPIC','-o',SO,src,'-lm'])
    L = C.CDLL(SO); L.sdf_mesh.restype = C.c_void_p
    for f in ('mesh_nv','mesh_nq'): getattr(L,f).argtypes=[C.c_void_p]
    L.mesh_copy.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p]
    return L
L = _lib()
SF, OI, OF = 34, 8, 24
def _p(a): return a.ctypes.data_as(C.c_void_p)
def V3(*a): return np.array(a, float)
def unit(v, axis=-1):
    v = np.asarray(v, float); n = np.linalg.norm(v, axis=axis, keepdims=True); return v/np.maximum(n, 1e-12)

# ---------- 曲线 ----------
def curve(pts, n=None, step=2.0, closed=False):
    """过点的向心 Catmull-Rom，返回等弧长采样点。pts: (m,d)。"""
    P = np.asarray(pts, float)
    if len(P) == 2 and not closed: Q = np.linspace(P[0], P[1], 33)
    else:
        if closed: E = np.vstack([P[-1], P, P[0], P[1]])
        else: E = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]])
        out = []
        for i in range(1, len(E)-2):
            p0,p1,p2,p3 = E[i-1:i+3]
            t0=0; t1=t0+max(np.linalg.norm(p1-p0),1e-6)**.5; t2=t1+max(np.linalg.norm(p2-p1),1e-6)**.5; t3=t2+max(np.linalg.norm(p3-p2),1e-6)**.5
            t=np.linspace(t1,t2,24,endpoint=False)[:,None]
            A1=(t1-t)/(t1-t0)*p0+(t-t0)/(t1-t0)*p1; A2=(t2-t)/(t2-t1)*p1+(t-t1)/(t2-t1)*p2; A3=(t3-t)/(t3-t2)*p2+(t-t2)/(t3-t2)*p3
            B1=(t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2; B2=(t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3
            out.append((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
        Q = np.vstack(out+[E[-2][None] if not closed else P[0][None]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q[:,:3],axis=0),axis=1))]
    if n is None: n = max(3, int(np.ceil(s[-1]/step))+1)
    u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, Q[:,k]) for k in range(Q.shape[1])], 1)
def arclen(P): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1))]
def lerpk(t, ks):
    """按关键点插值：ks=[(t,v),...]，平滑（单调三次近似用余弦）。"""
    ks = sorted(ks); T=[k[0] for k in ks]; Vv=np.array([k[1] for k in ks], float)
    t=np.asarray(t,float); i=np.clip(np.searchsorted(T,t,side='right')-1,0,len(T)-2)
    T=np.array(T); u=np.clip((t-T[i])/np.maximum(T[i+1]-T[i],1e-9),0,1)
    # Hermite，端点斜率取中心差分并限幅
    d=np.zeros_like(Vv); 
    if len(T)>2:
        sl=(Vv[1:]-Vv[:-1]).T/np.maximum(T[1:]-T[:-1],1e-9); sl=sl.T
        m=np.where(sl[1:]*sl[:-1]>0, 2*sl[1:]*sl[:-1]/np.where(np.abs(sl[1:]+sl[:-1])<1e-12,1,sl[1:]+sl[:-1]), 0); d[1:-1]=m; d[0]=sl[0]; d[-1]=sl[-1]
    else: d[:]=(Vv[1]-Vv[0])/(T[1]-T[0])
    h=(T[i+1]-T[i]); 
    if Vv.ndim>1: u=u[:,None]; h=h[:,None]
    return (2*u**3-3*u**2+1)*Vv[i]+(u**3-2*u**2+u)*h*d[i]+(-2*u**3+3*u**2)*Vv[i+1]+(u**3-u**2)*h*d[i+1]
def tangents(P):
    T=np.gradient(P,axis=0); return unit(T)
def transport(T, s0):
    """平行移动一条横向量。"""
    S=np.zeros_like(T); s=np.asarray(s0,float); 
    for i in range(len(T)):
        s=s-np.dot(s,T[i])*T[i]; 
        if np.linalg.norm(s)<1e-6: s=np.cross(T[i],[0.3,0.5,0.8])
        s=unit(s); S[i]=s
    return S

class Field:
    def __init__(s): s.seg=[]; s.oi=[]; s.of=[]; s.poly=[]; s.nseg=0; s.npoly=0; s.info=[]
    def copy(s):
        f=Field(); f.seg=list(s.seg); f.oi=list(s.oi); f.of=list(s.of); f.poly=list(s.poly); f.nseg=s.nseg; f.npoly=s.npoly; f.info=list(s.info); return f
    def chain(s, P, r, ry=None, side=None, k=1.0, e=2.0, mat=0, sub=False, tag=None, vert=False):
        P=np.asarray(P,float); n=len(P); r=np.broadcast_to(np.asarray(r,float),(n,)).copy(); ry=r.copy() if ry is None else np.broadcast_to(np.asarray(ry,float),(n,)).copy()
        T=tangents(P)
        if side is None: S=transport(T, np.cross(T[0],[0.12,0.97,0.2]) if abs(T[0][1])<0.9 else np.cross(T[0],[1,0,0]))
        else:
            S=np.asarray(side,float); S=np.broadcast_to(S,(n,3)); S=S-(S*T).sum(1,keepdims=True)*T; S=unit(S)
        t=arclen(P); sg=np.zeros((n-1,SF),np.float32)
        sg[:,0:3]=P[:-1]; sg[:,3:6]=P[1:]; sg[:,6:9]=S[:-1]; sg[:,9:12]=S[1:]; sg[:,12]=r[:-1]; sg[:,13]=r[1:]; sg[:,14]=ry[:-1]; sg[:,15]=ry[1:]; sg[:,16]=t[:-1]; sg[:,17]=t[1:]
        if n>2:
            dl=np.maximum(np.diff(t),1e-6); gx=np.gradient(r,np.maximum.accumulate(t+np.arange(n)*1e-7)); gy=np.gradient(ry,t+np.arange(n)*1e-7); sg[:,26]=gx[:-1]*dl; sg[:,27]=gx[1:]*dl; sg[:,28]=gy[:-1]*dl; sg[:,29]=gy[1:]*dl
        m=np.maximum(np.maximum(r[:-1],r[1:]),np.maximum(ry[:-1],ry[1:]))*(1.0 if e>=2 else 1.0)*(1.42 if e>2 else 1.0)
        # 剔除用的包围盒：半径取附近各段里够得着这里的最大值，免得把本该最近的轴段剔掉
        tm=(t[:-1]+t[1:])/2; mm=m.copy()
        if n>3: D=np.abs(tm[:,None]-tm[None]); mm=np.where(D<=m[None]*1.05+1e-6,m[None],0).max(1); mm=np.maximum(mm,m)
        sg[:,18:21]=np.minimum(P[:-1],P[1:])-mm[:,None]; sg[:,21:24]=np.maximum(P[:-1],P[1:])+mm[:,None]
        s.seg.append(sg); oi=np.zeros(OI,np.int32); of=np.zeros(OF,np.float32)
        oi[:4]=[1 if sub else (4 if vert else 0), s.nseg, n-1, mat]; of[0]=k; of[1]=e; of[2:5]=sg[:,18:21].min(0); of[5:8]=sg[:,21:24].max(0)
        s.nseg+=n-1; s.oi.append(oi); s.of.append(of); s.info.append(dict(tag=tag,len=t[-1])); return len(s.oi)-1
    def shard(s,P,N,S,wr,wl,ht,hb,k=1.0,e=1.12,mat=0,fib=(0,0),seed=0,warp=.10,sharp=.75,flen=26.0,rnd=.28,tag='shard'):
        """骨片：P 是脊线，N 正面朝向，S 横向（wr 在 +S 那边，wl 在另一边），ht/hb 正反面厚。fib=(纤维数, 沟深)。"""
        P=np.asarray(P,float); n=len(P); T=tangents(P); S=np.broadcast_to(np.asarray(S,float),(n,3)); S=unit(S-(S*T).sum(1,keepdims=True)*T); f=lambda a: np.broadcast_to(np.asarray(a,float),(n,)).copy(); wr,wl,ht,hb=map(f,(wr,wl,ht,hb))
        kn=np.cross(T,S); up=(kn*np.broadcast_to(np.asarray(N,float),(n,3))).sum(1).mean()>0; ry,rb=(ht,hb) if up else (hb,ht); i=s.chain(P,wr,ry,side=S,k=k,e=e,mat=mat,tag=tag); sg=s.seg[-1]; sg[:,30]=wl[:-1]; sg[:,31]=wl[1:]; sg[:,32]=rb[:-1]; sg[:,33]=rb[1:]
        a=np.maximum(np.maximum(wr,wl),np.maximum(ht,hb))+rnd; m=np.maximum(a[:-1],a[1:]); t=arclen(P); tm=(t[:-1]+t[1:])/2; D=np.abs(tm[:,None]-tm[None]); mm=np.maximum(np.where(D<=m[None]*1.05+1e-6,m[None],0).max(1),m); sg[:,18:21]=np.minimum(P[:-1],P[1:])-mm[:,None]; sg[:,21:24]=np.maximum(P[:-1],P[1:])+mm[:,None]
        s.oi[-1][0]=5; of=s.of[-1]; of[2:5]=sg[:,18:21].min(0); of[5:8]=sg[:,21:24].max(0); of[8]=fib[0]; of[9]=fib[1]; of[10]=seed; of[11]=warp; of[12]=sharp; of[13]=flen; of[14]=rnd; return i
    def ball(s,c,r,k=1.0,**kw):
        """椭球近似：很短的链，r=(rx,ry,rz) 里 rz 沿 axis。"""
        c=np.asarray(c,float); return s.chain(np.array([c-[0,0,1e-2],c+[0,0,1e-2]]),r,k=k,**kw)
    def ellipsoid(s,c,r,axis=(0,0,1),side=None,k=1.0,e=2.0,n=25,**kw):
        """r=(rx 沿 side, ry, rz 沿 axis)。用变半径链拼，端点收圆。"""
        a=unit(np.array(axis,float)); u=np.sin(np.linspace(-np.pi/2,np.pi/2,n))*0.985; P=np.asarray(c,float)+u[:,None]*a*r[2]; w=np.sqrt(1-u**2)
        if side is None: side=np.cross(a,[0,1,0]) if abs(a[1])<0.9 else [1,0,0]
        return s.chain(P,np.maximum(w*r[0],.05),np.maximum(w*r[1],.05),side=side,k=k,e=e,**kw)
    def mark(s):
        oi=np.zeros(OI,np.int32); oi[0]=2; of=np.zeros(OF,np.float32); of[2:5]=-1e5; of[5:8]=1e5; s.oi.append(oi); s.of.append(of); s.info.append({})
    def plate(s, view, poly, h=1.2, grad=(0,0), hmin=0.2, hmax=3.0, split=0.0, bevel=0.6, k=0.3, mat=0, bb=None):
        """在标记过的底面上贴一块甲片。view 0前 1侧(+X) 2后 3侧(-X)；poly 为该视图里的 2D 点（前/后:(x,z)；侧:(y,z)）。"""
        P=np.asarray(poly,np.float32); oi=np.zeros(OI,np.int32); of=np.zeros(OF,np.float32); c=P.mean(0)
        oi[0]=3; oi[3]=mat; oi[4]=s.npoly; oi[5]=len(P); oi[6]=view; of[0]=k; of[8]=split; of[9]=h; of[10:12]=grad; of[12:14]=c; of[14]=hmin; of[15]=hmax; of[16]=bevel
        lo=P.min(0)-2; hi=P.max(0)+2
        if bb is None: bb=(-300,300)
        if view in (0,2): of[2:8]=[lo[0],bb[0],lo[1],hi[0],bb[1],hi[1]]
        else: of[2:8]=[bb[0],lo[0],lo[1],bb[1],hi[0],hi[1]]
        if view==0: of[6]=split+2
        if view==2: of[3]=split-2
        if view==1: of[2]=split-2
        if view==3: of[5]=split+2
        s.poly.append(P); s.npoly+=len(P); s.oi.append(oi); s.of.append(of); s.info.append({}); return len(s.oi)-1
    def _a(s):
        seg=np.ascontiguousarray(np.vstack(s.seg) if s.seg else np.zeros((1,SF),np.float32),np.float32); oi=np.ascontiguousarray(np.array(s.oi,np.int32).reshape(-1,OI)); of=np.ascontiguousarray(np.array(s.of,np.float32).reshape(-1,OF)); po=np.ascontiguousarray(np.vstack(s.poly) if s.poly else np.zeros((1,2),np.float32),np.float32); s._k=(seg,oi,of,po); return seg,oi,of,po
    def eval(s,P,band=30.0):
        P=np.ascontiguousarray(P,np.float32).reshape(-1,3); out=np.zeros(len(P),np.float32); a=s._a(); L.sdf_points(_p(a[0]),_p(a[1]),_p(a[2]),len(a[1]),_p(a[3]),_p(P),len(P),C.c_float(band),_p(out)); return out
    def grad(s,P,h=0.3,band=6.0):
        P=np.asarray(P,float).reshape(-1,3); g=[]
        for a in range(3):
            d=np.zeros(3); d[a]=h; g.append(s.eval(P+d,band)-s.eval(P-d,band))
        return unit(np.stack(g,1))
    def trace(s,P,D,tmax=600.0):
        P=np.ascontiguousarray(P,np.float32).reshape(-1,3); D=np.ascontiguousarray(np.broadcast_to(np.asarray(D,np.float32),P.shape)); out=np.zeros(len(P),np.float32); a=s._a(); L.sdf_trace(_p(a[0]),_p(a[1]),_p(a[2]),len(a[1]),_p(a[3]),_p(P),_p(D),len(P),C.c_float(tmax),_p(out)); return out
    def stick(s,P,off=0.0,it=12,band=60.0):
        """把点沿梯度吸到表面外 off 处。"""
        P=np.asarray(P,float).copy()
        for _ in range(it):
            f=s.eval(P,band); g=s.grad(P,0.4,band); st=np.clip(f-off,-6,6); P-=g*st[:,None]
        return P
    def bounds(s):
        of=np.array(s.of); oi=np.array(s.oi); m=(oi[:,0]==0)|(oi[:,0]>=4); return of[m,2:5].min(0),of[m,5:8].max(0)
    def mesh(s,h=0.5,lo=None,hi=None,newton=3):
        a=s._a(); b0,b1=s.bounds(); lo=b0 if lo is None else np.asarray(lo,float); hi=b1 if hi is None else np.asarray(hi,float); lo=lo-3*h; dim=np.ceil((hi+3*h-lo)/h).astype(np.int32)+1
        org=np.ascontiguousarray(lo,np.float32); m=L.sdf_mesh(_p(a[0]),_p(a[1]),_p(a[2]),len(a[1]),_p(a[3]),_p(org),_p(np.ascontiguousarray(dim)),C.c_float(h),newton)
        nv,nq=L.mesh_nv(m),L.mesh_nq(m); V=np.zeros((max(nv,1),3),np.float32); Q=np.zeros((max(nq,1),4),np.int32); L.mesh_copy(m,_p(V),_p(Q)); return V[:nv],Q[:nq]
    def attr(s,P,nm=6,band=3.0):
        P=np.ascontiguousarray(P,np.float32); n=len(P); a=s._a(); mat=np.zeros((n,nm),np.float32); cid=np.zeros(n,np.int32); T=np.zeros(n,np.float32); PH=np.zeros(n,np.float32); R=np.zeros(n,np.float32)
        L.sdf_attr(_p(a[0]),_p(a[1]),_p(a[2]),len(a[1]),_p(a[3]),_p(P),n,C.c_float(band),nm,_p(mat),_p(cid),_p(T),_p(PH),_p(R)); return mat,cid,T,PH,R

# ---------- 网格工具 ----------
def normals(V,Q):
    V=np.asarray(V,np.float64); a,b,c,d=(V[Q[:,i]] for i in range(4)); n=np.cross(c-a,d-b); N=np.zeros_like(V)
    for i in range(4): 
        for k in range(3): N[:,k]+=np.bincount(Q[:,i],n[:,k],len(V))
    return unit(N).astype(np.float32)
def smooth(V,Q,it=1,lam=0.5,w=None):
    V=np.asarray(V,np.float64).copy(); E=np.vstack([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]); n=len(V); deg=np.bincount(E.ravel(),minlength=n).clip(1)
    for _ in range(it):
        S=np.stack([np.bincount(E[:,0],V[E[:,1],k],n)+np.bincount(E[:,1],V[E[:,0],k],n) for k in range(3)],1)/deg[:,None]; d=(S-V)*lam
        V+= d if w is None else d*w[:,None]
    return V.astype(np.float32)
def smoothc(V,Q,it=1,lam=0.5):
    """smooth 的 C 版，几百万点的整只用。"""
    V=np.array(V,np.float32,order='C'); Q=np.ascontiguousarray(Q,np.int32); L.lap_smooth(_p(V),len(V),_p(Q),len(Q),int(it),C.c_float(lam)); return V
def fib_dirs(n,seed=0):
    i=np.arange(n)+.5; z=1-2*i/n; ph=np.pi*(1+5**.5)*i+seed; r=np.sqrt(1-z*z); return np.stack([r*np.cos(ph),r*np.sin(ph),z],1).astype(np.float32)
def ao(V,Q,N=None,dirs=64,res=1400,bias=0.8):
    V=np.ascontiguousarray(V,np.float32); N=normals(V,Q) if N is None else N; N=np.ascontiguousarray(N,np.float32); Q=np.ascontiguousarray(Q,np.int32); D=fib_dirs(dirs); out=np.zeros(len(V),np.float32)
    L.vertex_ao(_p(V),_p(N),len(V),_p(Q),len(Q),_p(D),dirs,res,C.c_float(bias),_p(out)); return out

# ---------- 预览 ----------
def soft_shadow(V,Q,P,dirs,res=1400,kmax=4.0,bias=1.4):
    """P 各点朝 dirs 各方向（从物体指向灯）的平均可见度。"""
    V=np.ascontiguousarray(V,np.float32); P=np.ascontiguousarray(P,np.float32); Q=np.ascontiguousarray(Q,np.int32); D=np.ascontiguousarray(dirs,np.float32); out=np.empty(len(P),np.float32)
    L.soft_shadow(_p(V),len(V),_p(Q),len(Q),_p(P),len(P),_p(D),len(D),res,C.c_float(kmax),C.c_float(bias),_p(out)); return out
def raster(S,Q,Z,T,B):
    """S 屏幕坐标 (x,y,深度)；写入深度、三角号、重心坐标。"""
    h,w=Z.shape; L.raster(_p(np.ascontiguousarray(S,np.float32)),len(S),_p(np.ascontiguousarray(Q,np.int32)),len(Q),w,h,_p(Z),_p(T),_p(B))
VIEWS={'front':0,'side':90,'back':180,'q':38,'bq':142}  # yaw：side=从角色左侧看（脸朝画面左）
class Shot:
    """yaw=0 正面，90=从角色左侧看（脸朝画面左）。cx,cz 画面中心（世界坐标），scale=每单位像素。"""
    def __init__(s,V,Q,yaw=0,pitch=0,W=700,H=1000,cx=0,cz=445,scale=1.0,ss=2):
        V=np.ascontiguousarray(V,np.float32); Q=np.ascontiguousarray(Q,np.int32); a=np.radians(yaw); p=np.radians(pitch)
        right=np.array([np.cos(a),np.sin(a),0.0]); d=np.array([-np.sin(a)*np.cos(p),np.cos(a)*np.cos(p),-np.sin(p)]); up=np.cross(right,d)
        s.R=np.stack([right,up,d]); s.ss=ss; w,h=W*ss,H*ss; k=scale*ss; c=np.array([0,0,cz],float); X=(V-c)@s.R.T; S=np.empty((len(V),3),np.float32); S[:,0]=(X[:,0]-cx)*k+w/2; S[:,1]=h/2-X[:,1]*k; S[:,2]=X[:,2]*k
        s.Z=np.empty((h,w),np.float32); s.T=np.empty((h,w),np.int32); s.B=np.empty((h,w,2),np.float32); L.raster(_p(np.ascontiguousarray(S)),len(V),_p(Q),len(Q),w,h,_p(s.Z),_p(s.T),_p(s.B)); s.hit=s.T>=0; s.V=V; s.Q=Q; s.w,s.h=w,h; s.k=k
        t=s.T[s.hit]; q=Q[t//2]; o=t&1; s.i=np.stack([q[:,0],np.where(o,q[:,2],q[:,1]),np.where(o,q[:,3],q[:,2])],1); b=s.B[s.hit]; s.b=np.stack([1-b[:,0]-b[:,1],b[:,0],b[:,1]],1)
    def attr(s,A): 
        A=np.asarray(A); return sum(A[s.i[:,k]]*(s.b[:,k] if A.ndim==1 else s.b[:,k:k+1]) for k in range(3))
    def image(s,col,bg=(222,221,219)):
        im=np.empty((s.h,s.w,3),np.float32); im[:]=np.array(bg,np.float32); im[s.hit]=col; n=s.ss
        return im.reshape(s.h//n,n,s.w//n,n,3).mean((1,3)).clip(0,255).astype(np.uint8)
def clay(shot,N,A=None,base=(196,192,186),key=(-0.45,-0.75,0.6)):
    """白模打光：左上主光 + 天光(AO) + 轮廓光。key 在视图坐标：右、向相机为负的前后、上。"""
    n=unit(shot.attr(N)); kv=unit(np.array(key,float)); kd=shot.R[0]*kv[0]+shot.R[2]*kv[1]+shot.R[1]*kv[2]
    d=np.clip(n@kd,0,1); up=np.clip(n[:,2]*.5+.5,0,1); a=shot.attr(A) if A is not None else 1.0; v=-(n@shot.R[2]); rim=np.clip(1-np.abs(v),0,1)**3
    lum=(0.62*d*(0.35+0.65*a)+(0.18+0.30*up)*a+0.10*rim*a); hv=unit(kd-shot.R[2]); sp=np.clip(n@hv,0,1)**30*0.12*a
    c=np.asarray(base,float) if np.ndim(base)==1 else shot.attr(base); lin=(c/255.0)**2.2; out=lin*lum[:,None]*1.35+sp[:,None]; return 255*np.clip(out,0,1)**(1/2.2)
def strip(ims,pad=8,bg=222):
    h=max(i.shape[0] for i in ims); out=[]
    for i in ims:
        if i.shape[0]<h: i=np.vstack([i,np.full((h-i.shape[0],i.shape[1],3),bg,np.uint8)])
        out+= [i,np.full((h,pad,3),bg,np.uint8)]
    return np.hstack(out[:-1])
