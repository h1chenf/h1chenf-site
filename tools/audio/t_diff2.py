"""几种之间分不分得开（按人耳听到的响度分布比，不按频谱比）：1 = 完全两样，0 = 一模一样。"""
import sys; sys.path.insert(0,'/tmp/sfx/src')
from zc.cuts import *; from crisp import crisp,row; from hear import say; from mosqito.sq_metrics import loudness_zwtv
from concurrent.futures import ProcessPoolExecutor
def job(a):
    t,k,s=a; y=(clangs if t=='p' else cut)(np.random.default_rng(s),k); x=y.mean(1)[:smp(.4)]; x=np.pad(x,(0,smp(.4)-len(x))); r=np.sqrt(np.convolve(x*x,np.ones(2400)/2400,'same').max()); N,S,_,_=loudness_zwtv(np.r_[np.zeros(960),x/r]*2e-5*10**4,FS,'free'); return a,S[:,:190],crisp(y),y
if __name__=='__main__':
    ringing_steel(np.random.default_rng(1),{},{},dur=.02); [cut(np.random.default_rng(1),k) for k in CUTS]; clangs(np.random.default_rng(1),'ding'); K=[('p',k) for k in CLANG]+[('c',k) for k in CUTS if k!='ren']
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(job,[(*k,s) for k in K for s in (1,2,3)]))
    for a,_,c,y in R:
        if a[2]<3: print(row(' '.join(map(str,a)),c))
        if a[2]==1: say('    ',np.pad(y.mean(1),(2400,48000))[:48000],6)
    d=lambda a,b:np.abs(a-b).sum()/(a.sum()+b.sum())
    for t in 'pc':
        k=[x[1] for x in K if x[0]==t]; X={q:[r[1] for r in R if r[0][:2]==(t,q)] for q in k}; print('自己跟自己',' '.join(f'{q}{np.mean([d(X[q][i],X[q][j]) for i in range(3) for j in range(i)]):.2f}' for q in k))
        for q in k: print('  ',q.ljust(5),' '.join(f'{np.mean([d(a,b) for a in X[q] for b in X[z]]):.2f}' if z!=q else '  . ' for z in k))
