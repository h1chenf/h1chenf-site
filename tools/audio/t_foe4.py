"""哪一层像猪叫、像放屁：一层一层拿掉，单放听一回，垫着雨再听一回（各挪四个起头，取平均里最大的）。t_foe4.py [-n 几遍] 名字..."""
import sys,json,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
import numpy as np
import zc.foes as Z, zc.tailor; from zc.steps import wetbank; from zc.base import *; from hear import score,names
from concurrent.futures import ProcessPoolExecutor
BAD=['Fart','Pig','Oink','Animal','Fireworks','Explosion','Gunshot, gunfire','Pigeon, dove','Fire']; IB=[names.index(x) for x in BAD]
L=json.load(open('/tmp/sfx/final/levels.json')); R=np.load('/tmp/sfx/out/rain48/甲.npy',mmap_mode='r'); H=np.load('/tmp/sfx/out/beds/hall.npy',mmap_mode='r')          # 裁缝在屋里，垫的是她那间大殿的底，不是大雨
def lev(k): return L.get(Z.FOES[k][1].split('_',1)[1],-13.)          # 头一回做、还没定过多大的，先当 -13
def ask(k,y,s):
    """y 按成品的高低（最高 -1.5）来；返回 (单放, 垫雨) 两行"""
    y=hp(y,24,2); y=y*10**(-1.5/20)/np.abs(y).max()*db(lev(k)); n=smp(.975); o=[]
    for bed in (0,1):
        q=[]
        for off in (.05,.25,.45):
            N=max(n,smp(off)+len(y)+smp(.1)); z=np.zeros((N,2)); i=smp(off); z[i:i+len(y)]+=y
            if bed: B=H if Z.FOES[k][1].startswith(('24_','11_怪的记号/架不住_绸')) else R; a=(s*7919+int(off*1e5))%(len(B)-N-1); z+=np.asarray(B[a:a+N],float)*db(-7)
            m=z.mean(1); q.append(score(m if bed else m/np.abs(m).max()).max(0))
        o.append(np.mean(q,0))
    return o
def one(a):
    k,sk,s=a; Z.SKIP=set([sk]) if sk else set(); y=Z.FOES[k][0](np.random.default_rng(100+s)); return k,sk,ask(k,y,s)
if __name__=='__main__':
    A=sys.argv[1:]; N=6
    if A[0]=='-n': N=int(A[1]); A=A[2:]
    wetbank(); J=[]
    for k in A:
        P={}; Z.SKIP=set(); Z.FOES[k][0](np.random.default_rng(100),parts=P) if k!='red2' else None; G=[]
        for q in P: r=q.rsplit('_',1)[0] if q.endswith(('_l','_r','_m')) else q; G+=[r] if r not in G else []
        J+=[(k,q,s) for q in ['']+(G if len(G)>1 else []) for s in range(N)]
    with ProcessPoolExecutor(4) as ex: O=list(ex.map(one,J,chunksize=2))
    for k in A:
        print(f"{k:9s} 单放：{' '.join(b[:6] for b in BAD)}   ｜ 垫雨同")
        for q in dict.fromkeys(r[1] for r in O if r[0]==k):
            a,b=(np.mean([r[2][i] for r in O if r[0]==k and r[1]==q],0) for i in (0,1)); o=np.argsort(-a)[:3]; w=np.argsort(-b)[:4]; print(f"  {'全' if not q else '去'+q:9s}",' '.join(f'{a[i]*100:4.0f}' for i in IB),'｜',' '.join(f'{b[i]*100:4.0f}' for i in IB),'｜',' '.join(f'{names[i][:10]}{a[i]*100:.0f}' for i in o),'｜',' '.join(f'{names[i][:10]}{b[i]*100:.0f}' for i in w),flush=True)
