"""把 1024 的造型图梳成清楚的线：放大后顺着局部走向抹平、横着走向磨锐，得到能当雕刻底稿的高分辨率明暗。
骨刃、骨网、肩甲的起伏都从这里取，所以沟脊和图上一致，又没有放大的糊和锯齿。"""
import numpy as np, os, hashlib
from PIL import Image
from scipy import ndimage as ndi
from concurrent.futures import ThreadPoolExecutor
REF='/home/user/work/b2/ref/'; CACHE='/home/user/work/b2/cache/'
def comb(view,box,S=6,it=3,run=2.6,sig=.55,rho=1.3,sharp=1.1):
    """box=(x0,y0,x1,y1) 参考图像素；返回 (L 0..1 线性放大 S 倍, 走向角)。"""
    key=hashlib.md5(repr((view,box,S,it,run,sig,rho,sharp,'c2')).encode()).hexdigest()[:12]; fn=CACHE+f'comb_{key}.npz'
    if os.path.exists(fn): z=np.load(fn); return z['L'].astype(np.float32),z['a'].astype(np.float32)
    im=Image.open(REF+view+'.png').convert('L'); x0,y0,x1,y1=box; pad=8; b=(x0-pad,y0-pad,x1+pad,y1+pad); a=np.asarray(im.crop(b),np.float32)/255; L=ndi.zoom(a,S,order=3,mode='nearest',grid_mode=True).astype(np.float32); H,W=L.shape; yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    ex=ThreadPoolExecutor(4)
    def orient(L):
        g=ndi.gaussian_filter(L,sig*S); gx=ndi.sobel(g,1); gy=ndi.sobel(g,0); n=np.sqrt(gx*gx+gy*gy)+1e-4; gx,gy=gx/n**.5,gy/n**.5; J=list(ex.map(lambda q: ndi.gaussian_filter(q,rho*S),(gx*gx,gy*gy,gx*gy))); return .5*np.arctan2(2*J[2],J[0]-J[1])+np.pi/2
    for k in range(it):
        an=orient(L); dx,dy=np.cos(an),np.sin(an); n=7; st=run*S/n*2.0; w=[1.0]; acc=L.copy()
        def go(sg):      # 顺走向一步步走，累加
            X,Y=xx.copy(),yy.copy(); px,py=dx*sg,dy*sg; o=np.zeros_like(L); tw=0
            for i in range(1,n+1):
                X+=px*st/2; Y+=py*st/2; ix=np.clip(X,0,W-1).astype(np.int32); iy=np.clip(Y,0,H-1).astype(np.int32); qx,qy=dx[iy,ix],dy[iy,ix]; f=np.where(qx*px+qy*py<0,-1,1); px,py=qx*f,qy*f; g=np.exp(-.5*(i/n*2)**2); o+=g*ndi.map_coordinates(L,[Y,X],order=1,mode='nearest'); tw+=g
            return o,tw
        (o1,t1),(o2,t2)=ex.map(go,(1,-1)); L=(L+o1+o2)/(1+t1+t2)
        if k<it-1 or it==1: L=np.clip(L+sharp*(L-ndi.gaussian_filter(L,.75*S)),0,1.05)
    p=pad*S; L,an=L[p:H-p,p:W-p],an[p:H-p,p:W-p]; np.savez(fn,L=L.astype(np.float16),a=an.astype(np.float16)); return L,an
def strand(view,box,S=6,run=5.0,seed=3):
    """顺着图上走向拉出来的细纤维（噪声沿走向抹开），-1..1。骨面近看要有的丝。"""
    key=hashlib.md5(repr((view,box,S,run,seed,'s1')).encode()).hexdigest()[:12]; fn=CACHE+f'strand_{key}.npy'
    if os.path.exists(fn): return np.load(fn).astype(np.float32)
    an=comb(view,box,S,it=2,run=1.8,sharp=.55)[1]; c,s_=ndi.gaussian_filter(np.cos(2*an),.8*S),ndi.gaussian_filter(np.sin(2*an),.8*S); an=.5*np.arctan2(s_,c); dx,dy=np.cos(an).astype(np.float32),np.sin(an).astype(np.float32); H,W=an.shape; rng=np.random.default_rng(seed); N=ndi.gaussian_filter(rng.standard_normal((H,W)).astype(np.float32),.16*S); yy,xx=np.mgrid[0:H,0:W].astype(np.float32); acc=N.copy(); n=9; st=run*S/n
    for sg in (1,-1):
        X,Y=xx.copy(),yy.copy(); px,py=dx*sg,dy*sg
        for i in range(n):
            X+=px*st; Y+=py*st; ix=np.clip(X,0,W-1).astype(np.int32); iy=np.clip(Y,0,H-1).astype(np.int32); qx,qy=dx[iy,ix],dy[iy,ix]; f=np.where(qx*px+qy*py<0,-1,1); px,py=qx*f,qy*f; acc+=N[iy,ix]*(1-i/n)
    acc-=ndi.gaussian_filter(acc,1.2*S); acc=np.tanh(acc/acc.std()*.8); np.save(fn,acc.astype(np.float16)); return acc
if __name__=='__main__':
    import time; t=time.time(); im=[]
    for v,b in (('front',(530,170,700,330)),('side',(440,170,580,330))):
        L,a=comb(v,b); o=np.asarray(Image.open(REF+v+'.png').convert('L').crop(b).resize((L.shape[1],L.shape[0]),Image.LANCZOS)); im+=[o,np.clip(L*255,0,255).astype(np.uint8)]
    h=max(i.shape[0] for i in im); Image.fromarray(np.hstack([np.pad(i,((0,h-i.shape[0]),(0,8)),constant_values=255) for i in im])).save('/home/user/work/b2/comb.png'); print(round(time.time()-t,1))
