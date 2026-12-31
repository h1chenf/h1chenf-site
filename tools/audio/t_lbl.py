"""第六包：一层一层拿掉再听，哪一层不对劲。t_lbl.py 名字..."""
import sys; sys.path.insert(0,'/tmp/sfx/src')
import t_ar; from t_ar import *; from zc.limbs import *; import zc.foes as Z
t_ar.ALL=LIMBS
def go(a):
    k,sk,N=a; Z.SKIP={sk} if sk else set(); f,w=LIMBS[k][0],LIMBS[k][3]; S=[norm(f(np.random.default_rng(100+s))) for s in range(N)]; g=gain(S,w); T=[tell(y,g,s) for s,y in enumerate(S)]; return k,sk,g,np.mean([t[0] for t in T],0),np.mean([t[1] for t in T],0)
if __name__=='__main__':
    J=[]
    for k in sys.argv[1:]:
        G=[]
        for s in range(4):
            P={}; Z.SKIP=set(); LIMBS[k][0](np.random.default_rng(100+s),parts=P); G+=[q for q in P if q not in G]
        J+=[(k,q,6) for q in ['']+G]
    with ProcessPoolExecutor(4) as ex:
        for k,q,g,a,b in ex.map(go,J): o=np.argsort(-a)[:4]; w=np.argsort(-b)[:3]; print(f"{k:10s}{'全' if not q else '去'+q:9s}{g:6.1f} ",' '.join(f'{a[i]*100:3.0f}/{b[i]*100:<3.0f}' for i in IB),'｜',' '.join(f'{names[i][:14]}{a[i]*100:.0f}' for i in o),'｜',' '.join(f'{names[i][:12]}{b[i]*100:.0f}' for i in w),flush=True)
