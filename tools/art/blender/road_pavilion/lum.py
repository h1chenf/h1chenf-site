# 量明暗：人身后（脚上 0 到 2.2 米、左右各 0.35 到 1.1 米）多亮，整张最亮的地方是不是只有灯，黑占多少
import sys, numpy as np
from PIL import Image
for a in sys.argv[1:]:
    p,view,hx,fy=a.split(':'); im=np.asarray(Image.open(p).convert('RGB')).astype(float)/255; H,W=im.shape[:2]
    L=(im@np.array([.2126,.7152,.0722]))*10; m=H/float(view); x=float(hx)*W; y=float(fy)*H
    b=lambda x0,x1:L[int(y-2.2*m):int(y-0.15*m),int(x+x0*m):int(x+x1*m)]
    s=lambda q:np.percentile(q,[10,50,90]).round(1)
    sat=im.max(2)-im.min(2); hot=L>8.8
    print(p.split('/')[-1],'左',s(b(-1.1,-.35)),'右',s(b(.35,1.1)),'天',np.median(L[:int(.05*H)]).round(1),'黑(<1)%.0f%%'%((L<1).mean()*100),'过8.8 %.2f%%'%(hot.mean()*100),'其中不带暖色 %.3f%%'%((hot&(sat<.06)).mean()*100))
