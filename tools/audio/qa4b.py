"""留下的那些，单放、垫着雨各听一回（挪四个起头），把像猪叫、像放屁、像鸟叫的挑出来"""
import sys,glob,os,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
from t_foe4 import *
from zc.tailor import FOES
W=['Fart','Pig','Oink','Animal','Bird','Pigeon, dove','Frog','Duck','Dog','Fireworks','Explosion','Gunshot, gunfire','Speech','Music','Burping, eructation','Insect']; IW=[names.index(x) for x in W]
def one(a): k,p,s=a; y=sf.read(p)[0]; r=[ask(k,y,s+j*17) for j in range(2)]; return k,os.path.basename(p)[:-4],np.max([q[0] for q in r],0),np.max([q[1] for q in r],0)
if __name__=='__main__':
    K=sys.argv[1:] or list(FOES); J=[(k,p,i) for k in K for i,p in enumerate(sorted(glob.glob(f'/tmp/sfx/final/{FOES[k][1]}/{k}_*.wav')))]
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(one,J,chunksize=2))
    n=0
    for k,p,a,b in R:
        A={W[i]:round(float(a[j]),2) for i,j in enumerate(IW) if a[j]>.22}; B={W[i]:round(float(b[j]),2) for i,j in enumerate(IW) if b[j]>(.3 if W[i] in('Animal','Insect') else .14)}
        if A or B: n+=1; print(f'{p:11s} 单放 {A}  垫雨 {B}')
    print(len(R),'个里头',n,'个有毛病')
