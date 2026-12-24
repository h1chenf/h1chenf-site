"""看整只：look.py 输出名 [视角,中心x,中心py,倍率,宽,高 ...]；AO 按整只算好缓存。--ref 出和参考图的并排。"""
import sys, time, numpy as np
from PIL import Image
from sdfkit import *
from body import fz, CXF, CYS, CXB, GZ
import build
W='/home/user/work/b2/'
def scene(res=2000,dirs=48,skip=()):
    V,Q,N,M,P=build.load(skip=skip); import os,hashlib; key=hashlib.md5((str([(p,a,b) for p,a,b in P])+str(V[::997].sum())+str(res)+str(dirs)).encode()).hexdigest()[:12]; fn=W+f'cache/ao_{key}.npy'
    if os.path.exists(fn): A=np.load(fn)
    else: A=ao(V,Q,N,dirs,res,bias=.6); np.save(fn,A)
    return V,Q,N,M,P,A
def shot(S,yaw,cx,py,k,w,h,ss=2,base=(196,192,186),key=(-.45,-.75,.6)):
    V,Q,N,M,P,A=S; s=Shot(V,Q,yaw=yaw,W=w,H=h,cx=cx,cz=fz(py),scale=k,ss=ss); return s.image(clay(s,N,A,base=base,key=key))
def refcrop(view,cx,py,k,w,h):
    im=Image.open(W+f'ref/ref/{view}.png' if False else W+f'ref/{view}.png').convert('RGB'); c={'front':CXF,'side':CYS,'back':CXB}[view]+cx; b=(c-w/2/k,py-h/2/k,c+w/2/k,py+h/2/k); return np.asarray(im.resize((w,h),Image.LANCZOS,box=(max(b[0],0),max(b[1],0),min(b[2],1024),min(b[3],1024))))
if __name__=='__main__':
    t=time.time(); a=[x for x in sys.argv[2:] if not x.startswith('--')]; S=scene(); ims=[]
    for q in a:
        q=[float(v) for v in q.split(',')]; y,cx,py,k,w,h=q; w,h=int(w),int(h); im=shot(S,y,cx,py,k,w,h)
        if '--ref' in sys.argv and y in (0,90,180): ims.append(refcrop({0:'front',90:'side',180:'back'}[int(y)],cx,py,k,w,h))
        ims.append(im)
    Image.fromarray(strip(ims)).save(W+sys.argv[1]+'.png'); print(round(time.time()-t,1),'s',len(S[0]))
