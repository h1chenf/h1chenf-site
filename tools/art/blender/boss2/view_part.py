"""只看某几个部件：view_part.py 输出名 部件,部件 视角,cx,py,倍率,宽,高 ..."""
import sys, numpy as np
from PIL import Image
from sdfkit import *
from body import fz
import build; from look import refcrop
W='/home/user/work/b2/'
if __name__=='__main__':
    V,Q,N,M,P=build.load(sys.argv[2].split(',')); A=ao(V,Q,N,40,1700,bias=.45); ims=[]
    for q in sys.argv[3:]:
        if q=='--ref': continue
        y,cx,py,k,w,h=[float(v) for v in q.split(',')]; w,h=int(w),int(h); s=Shot(V,Q,yaw=y,W=w,H=h,cx=cx,cz=fz(py),scale=k)
        if '--ref' in sys.argv and y in (0,90,180): ims.append(refcrop({0:'front',90:'side',180:'back'}[int(y)],cx,py,k,w,h))
        ims.append(s.image(clay(s,N,A)))
    Image.fromarray(strip(ims)).save(W+sys.argv[1]+'.png'); print(len(V))
