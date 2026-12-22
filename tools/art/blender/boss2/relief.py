"""浮雕层：从三张造型图里把“骨筋/骨网”抠成遮罩，按到边缘的距离堆成有脊线的高度（不是拿明暗当高度，那样会糊成泥）。
两种模式：line = 深色甲面上的细骨筋；web = 骨网，亮处起脊、暗处挖洞。被面纱、披风、手臂挡住的地方按边界反射补齐。"""
import numpy as np, os
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from skimage.filters import apply_hysteresis_threshold
from skimage.morphology import remove_small_objects, remove_small_holes
from sdfkit import *
from body import *
from strands import REG, mx, back_xz, BK
from scipy.interpolate import RBFInterpolator
from comb import comb, strand
S=4; VER='d'; REF='/home/user/work/b2/ref/'; CACHE='/home/user/work/b2/cache/'
_fw=RBFInterpolator(BK[:,2:],BK[:,:2],smoothing=2.0,kernel='thin_plate_spline')
def poly_mask(polys,shape=(1024*S,1024*S)):
    im=Image.new('L',shape[::-1],0); d=ImageDraw.Draw(im)
    for p in polys: d.polygon([(x*S,y*S) for x,y in p],fill=1)
    return np.asarray(im)>0
def view_mask(v,parts):
    P=[]
    for n in parts:
        if n not in REG[v]: continue
        P.append(REG[v][n])
        if v=='front' and n not in ('crown','veil'): P.append(mx(REG[v][n]))
        if v=='back' and n not in ('torso','crown','neck','hip','spine'): P.append(mx(REG[v][n],2*CXB))
    m=poly_mask(P)
    if 'hand' in parts and v!='side': m&=np.asarray(Image.open(REF+f'alpha_{v}.png').resize((1024*S,1024*S),Image.BILINEAR))>150      # 手指细，不能带进背景
    return m
def soft_edge(o,m,dist,k):
    """遮罩外面反射过来的内容带锯齿，离边越远抹得越匀；高度（第 0 层）再往外渐弱。"""
    a=ndi.gaussian_filter(o,.7*S); b=ndi.gaussian_filter(o,1.8*S); t=np.clip(dist/(1.2*S),0,1); u=np.clip((dist-1.2*S)/(8*S),0,1); r=np.where(m,o,o*(1-t)+(a*(1-u)+b*u)*t); return (r*np.where(m,1,np.exp(-np.maximum(dist-3*S,0)/(9*S))) if k==0 else r).astype(np.float32)
def reflect_fill(D,m,reach=70*S,fade=True,fade_edge=False):
    """遮罩外按最近边界反射取值（逐次往外折返）。D 可以是多层。"""
    dist,(iy,ix)=ndi.distance_transform_edt(~m,return_indices=True); H,W=m.shape; need=(~m)&(dist<reach); y,x=np.nonzero(need); qy,qx=iy[need],ix[need]; done=np.zeros(len(y),bool); sy_=np.zeros(len(y),int); sx_=np.zeros(len(y),int)
    for f in (1.0,0.6,0.3,0.12,0.0):
        ry=np.clip(np.round(qy+(qy-y)*f).astype(int),0,H-1); rx=np.clip(np.round(qx+(qx-x)*f).astype(int),0,W-1); ok=m[ry,rx]&~done; sy_[ok]=ry[ok]; sx_[ok]=rx[ok]; done|=ok
    out=[]
    k=0; att=np.exp(-np.maximum(dist[need][done]-4*S,0)/(16*S)).astype(np.float32)
    for d in D: o=d.copy(); o[~m]=0; o[y[done],x[done]]=d[sy_[done],sx_[done]]*(att if fade else 1); out.append(o if not fade_edge else soft_edge(o,m,dist,k)); k+=1
    return out
def G_(l,m,s): return ndi.gaussian_filter(np.where(m,l,0).astype(np.float32),s*S,truncate=3)/np.maximum(ndi.gaussian_filter(m.astype(np.float32),s*S,truncate=3),1e-3)
def detail(view,parts,tag,mode):
    fn=CACHE+f'relief4_{view}_{tag}_{mode}{VER if mode=="comb" else ""}.npz'
    if os.path.exists(fn): z=np.load(fn); return z['h'].astype(np.float32),z['m'].astype(np.float32),z['box']
    im=Image.open(REF+view+'.png').convert('L'); m0=view_mask(view,parts); ys,xs=np.where(m0); pad=72*S; y0,y1,x0,x1=max(ys.min()-pad,0),min(ys.max()+pad,m0.shape[0]),max(xs.min()-pad,0),min(xs.max()+pad,m0.shape[1])
    L=np.asarray(im.resize((im.width*S,im.height*S),Image.BICUBIC),np.float32)[y0:y1,x0:x1]; m=m0[y0:y1,x0:x1]; l=np.log(np.clip(L,0,255)+14); fm=m.astype(np.float32)
    def G(s): return ndi.gaussian_filter(np.where(m,l,0),s*S,truncate=3)/np.maximum(ndi.gaussian_filter(fm,s*S,truncate=3),1e-3)
    g0,g1,g2,g3=G(.42),G(1.7),G(3.6),G(9.0); fine=np.tanh((g0-g1)/.30)
    if mode=='comb':     # 梳清楚的整张图：细脊 + 中等起伏 + 亮骨筋整条抬起来、最暗的缝往下挖；第二张图是明暗本身，上材质用
        m=ndi.distance_transform_edt(m)>(1.0 if tag=='hand' else 2.0)*S      # 贴着轮廓的两像素混进了背景色，不用
        M=comb(view,(0,0,1024,1024),S,it=2,run=1.8,sharp=.55)[0][y0:y1,x0:x1]; fb=strand(view,(0,0,1024,1024),S)[y0:y1,x0:x1]; l=np.log(np.clip(M*255,0,255)+42); a0,a1,a4=G_(l,m,.3),G_(l,m,1.35),G_(l,m,4.8); B=(M>.47)&m; B=remove_small_objects(B,max_size=int(5*S*S)); B=remove_small_holes(B,max_size=int(1.5*S*S)); di=ndi.distance_transform_edt(B)/S
        sf=lambda x: x/(1+.45*np.abs(x)); h=.52*sf((a0-a1)/.17)+.62*sf((a1-a4)/.30)+1.25*np.minimum(di,2.2)**.75+.15*fb-.9*np.clip((.27-M)/.17,0,1)*np.clip((a4-np.log(103))/.4,0,1); h=ndi.gaussian_filter(h.astype(np.float32),.10*S); h,mm=reflect_fill([h,np.clip(M+.7*(M-G_(M,m,2.6)),0,1).astype(np.float32)],m,fade=False,fade_edge=True); box=np.array([x0,y0,x1,y1]); np.savez(fn,h=h.astype(np.float16),m=mm.astype(np.float16),box=box); return h,mm,box
    if mode=='lat':      # 骨格子：描线起脊，线之间的暗格往里挖
        h,M=strokes(view,parts,m,(x0,y0)); v=l[m]; lo,hi=np.percentile(v,(12,90)); D=(G(.6)<.5*(lo+(hi-lo)*.42)+.5*(g3-.12))&m&(h<.45); D=remove_small_objects(D,max_size=int(4*S*S)); do=ndi.distance_transform_edt(D)/S; h=1.45*h-1.15*np.minimum(do,2.6)**.7; h+=.22*np.where(M>.2,fine,0)
    elif mode=='web':
        v=l[m]; lo,hi=np.percentile(v,(12,90)); T=.55*(lo+(hi-lo)*.60)+.45*(g3+.05); M=(G(.55)>T)&m; M=remove_small_objects(M,max_size=int(7*S*S)); M=remove_small_holes(M,max_size=int(2.5*S*S)); di=ndi.distance_transform_edt(M)/S; do=ndi.distance_transform_edt(~M)/S; h=np.where(M,1.25*np.minimum(di,4.0)**.72+.42*fine,-1.35*np.minimum(do,3.0)**.75+.15*fine)
    else: h,M=strokes(view,parts,m,(x0,y0)); fine=np.where(M>.2,fine,0)
    h=ndi.gaussian_filter(h.astype(np.float32),.16*S); mm=ndi.gaussian_filter(M.astype(np.float32),.25*S); h,mm=reflect_fill([h,mm],m); box=np.array([x0,y0,x1,y1]); np.savez(fn,h=h.astype(np.float16),m=mm.astype(np.float16),box=box); return h,mm,box
def strokes(view,parts,m,org):
    """描出来的骨筋线画成高度：每条线两头收尖、截面是帐篷形的利脊；线与线之间的甲面微微鼓起，像一块块贴合的甲片。"""
    from strands import lines
    H,W=m.shape; h=np.zeros((H,W),np.float32); edge=ndi.distance_transform_edt(m)/S; L=[]
    for n in parts:
        if n not in REG[view]: continue
        ps=[REG[view][n]]
        if view=='front': ps.append(mx(ps[0]))
        if view=='back' and n not in ('torso','hip','spine','neck','crown'): ps.append(mx(ps[0],2*CXB))
        for p in ps:
            bb=(int(min(q[0] for q in p)-2),int(min(q[1] for q in p)-2),int(max(q[0] for q in p)+3),int(max(q[1] for q in p)+3)); L+=lines(view,bb,poly=[[list(q) for q in p]])
    for t in L:
        if t['len']<9 or (t['len']<15 and np.mean(t['r'])<.9): continue
        P=t['p']*S-np.array(org); iy=np.clip(P[:,1].astype(int),0,H-1); ix=np.clip(P[:,0].astype(int),0,W-1)
        if np.median(edge[iy,ix])<2.6: continue                     # 贴着轮廓走的是剪影边，不是骨筋
        s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; n=max(4,int(s[-1])+1); u=np.linspace(0,s[-1],n); X=np.interp(u,s,P[:,0]); Y=np.interp(u,s,P[:,1]); X=ndi.gaussian_filter1d(X,2.2*S,mode='nearest'); Y=ndi.gaussian_filter1d(Y,2.2*S,mode='nearest'); v=u/s[-1]; tp=np.minimum(1,np.minimum(v/.22,(1-v)/.38))**.75; w=np.interp(u,s,t['w']); st=np.clip(np.interp(u,s,t['r']),.5,2.0); rr=np.clip(.62+.62*w,.8,2.6)*tp*S; hh=np.clip(.42+.55*rr/S,0,1.7)*np.clip(.7+.25*st,.7,1.15)
        for k in range(0,n):
            if rr[k]<.8: continue
            R=int(rr[k]+1.5); cx,cy=int(X[k]),int(Y[k]); y0,y1,x0,x1=max(cy-R,0),min(cy+R+1,H),max(cx-R,0),min(cx+R+1,W)
            if y0>=y1 or x0>=x1: continue
            yy,xx=np.ogrid[y0:y1,x0:x1]; d=np.sqrt((yy-Y[k])**2+(xx-X[k])**2)/rr[k]; np.maximum(h[y0:y1,x0:x1],hh[k]*np.clip(1-d,0,1)**1.15,out=h[y0:y1,x0:x1])
    M=h>.12; d=ndi.distance_transform_edt(~M)/S; return h+.55*(1-np.exp(-d/3.2))-.30, np.clip(h/.55,0,1)
def sample(M,box,px,py):
    return ndi.map_coordinates(M,[np.clip(py*S-box[1],0,M.shape[0]-1),np.clip(px*S-box[0],0,M.shape[1]-1)],order=1)
_HB=np.array([(171,495,361,503),(193,527,338,538),(166,552,368,562),(175.5,576,358,586),(188,583,348,591),(201,578,330,584),(166,520,367,530),(182,530,352,541)],float)      # 手：正视图坐标 → 后视图坐标（两张图里胳膊张开的角度不一样）
_fh=RBFInterpolator(np.vstack([_HB[:,:2],_HB[:,:2]*[-1,1]]),np.vstack([_HB[:,2:],np.c_[2*CXB-_HB[:,2],_HB[:,3]]]),smoothing=1.0,kernel='thin_plate_spline')
def vproj(view,V,tag=''):
    """世界坐标 → 该视图的参考图像素。"""
    if tag=='hand':      # 建模时取了中，这里挪回各张图自己的位置
        from hands import DX,DP
        x,p=V[:,0]-DX*np.sign(V[:,0]),GZ-V[:,2]-DP
        if view=='back': q=_fh(np.stack([x,p],1).astype(float)); return q[:,0],q[:,1]
        return (x+CXF if view=='front' else V[:,1]+CYS),p
    if view=='front': return V[:,0]+CXF, GZ-V[:,2]
    if view=='side': return V[:,1]+CYS, GZ-V[:,2]
    q=_fw(np.stack([V[:,0],GZ-V[:,2]],1).astype(float)); return q[:,0],q[:,1]
def weights(N,p=(.42,.66)):
    """正、侧、后三个视图的混合权（侧视两边都用）。交界窄一点，免得两张图的线叠在一起。"""
    f=np.clip(-N[:,1],0,1); b=np.clip(N[:,1],0,1); s=np.abs(N[:,0]); st=lambda x: np.clip((x-p[0])/(p[1]-p[0]),0,1)**2*(3-2*np.clip((x-p[0])/(p[1]-p[0]),0,1)); w=np.stack([st(f),st(s)*.9,st(b)],1); return w/np.maximum(w.sum(1,keepdims=True),1.0)
ramp_=lambda x,a,b: np.clip((x-a)/(b-a),0,1)
def relief(V,parts,tag,mode='line',amp=1.0,wn=None,views=('front','side','back')):
    """返回每个顶点沿法线的推量和“这里是骨筋”的权。"""
    w=weights(wn); h=np.zeros(len(V),np.float32); m=np.zeros(len(V),np.float32)
    for i,v in enumerate(('front','side','back')):
        if v not in views or not any(q in REG[v] for q in parts): continue
        k=w[:,i]>.01
        if not k.any(): continue
        H,M,box=detail(v,parts,tag,mode); px,py=vproj(v,V[k],tag); w[k,i]*=ramp_(py,352,376) if (tag,v)==('arm','back') else 1      # 上臂背后被骨翼挡着，图上取到的是骨翼的亮
        h[k]+=w[k,i]*amp*sample(H,box,px,py); m[k]+=w[k,i]*sample(M,box,px,py)
    return h,m
