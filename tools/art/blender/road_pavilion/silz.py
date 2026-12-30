# silz.py 出图 名=a.glb …：同 sil.py，放大一倍只裁亭子
import sys, sil
from PIL import Image
import math
sil.W,sil.H=2400,1350; sil.f=(sil.H/2)/math.tan(math.radians(10))
its=[a.split('=',1) for a in sys.argv[2:]]; ims=[]
for l,p in its: ims.append(sil.draw(p,l).crop((640,60,1840,1000)))
w=sum(i.width+8 for i in ims); o=Image.new('L',(w,ims[0].height),255); x=0
for i in ims: o.paste(i,(x,0)); x+=i.width+8
o.save(sys.argv[1],quality=90)
