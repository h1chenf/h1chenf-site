"""云的颜色照 sky.py 新的数改（反差收到 .65，两边高处沉一点），不用重跑前头几步：light() 里明度 = 底子 + 起伏，起伏整个乘 .65 就是新的。
cloud4.py 原来的条色.pkl 新的条色.pkl"""
import pickle, sys, numpy as np
sys.path[:0] = ['/home/user/h1chenf-site/tools/art/blender/twin_hall', '/home/user/h1chenf-site/tools/art/blender/arena_lite']
import sky
from kit import ss
ROOM=1.35; K=.65
def lin(s): s=np.clip(s,0,None); return np.where(s>.04045,((s+.055)/1.055)**2.4,s/12.92)
def srgb(x): x=np.clip(x,0,None); return np.where(x>.0031308,1.055*x**(1/2.4)-.055,12.92*x)
def old(V): a,z=sky._around(V),V[:,2]; return 10.4-1.0*ss(46,27,z)-1.35*ss(26,74,a)*ss(50,34,z)-1.9*ss(33,24,z)-2.3*ss(60,80,a)*ss(28,36,z)
def bank(V): return 3.7+1.9*ss(44,34,V[:,0])*ss(24,52,V[:,2])-.7*ss(12,-6,V[:,1])
B=pickle.load(open(sys.argv[1],'rb'))
for n,(V,T,C) in B.items():
    if not n.startswith(('云碗','门后的云')): continue
    c=lin(C*ROOM); g=c@[.2126,.7152,.0722]; bowl=n.startswith('云碗'); f=1.077 if bowl else .945; U=V*[1 if bowl or V[:,0].mean()>0 else -1,1,1]; L=srgb(g/f)*10
    M=np.clip((sky._bright(V) if bowl else bank(U))+K*(L-(old(V) if bowl else bank(U))),.5,10.6); print(n,len(V),'原来',np.percentile(L,[5,25,50,75,95]).round(2),'现在',np.percentile(M,[5,25,50,75,95]).round(2)); B[n]=(V,T,(srgb(c*(lin(M/10)*f/np.maximum(g,1e-6))[:,None])/ROOM).clip(0,1).astype(np.float32))
pickle.dump(B,open(sys.argv[2],'wb'))
