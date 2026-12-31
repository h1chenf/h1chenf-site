"""路和桥里高低不平的件，配成房间 ground() 接得住的线。规矩照技术美术的 walks.py：一截至少一米，坡要么平要么至少百分之二，相邻两截差开"""
import json,sys,os
sys.path[:0]=['/tmp/walks_ta','/tmp/stub']
import numpy as np, walks as W
from scipy.optimize import differential_evolution
from multiprocessing import Pool
def one(job):
    name,pts=job; p=np.array(pts,float); lo,hi=round(p[0,0]),round(p[-1,0]); r=p[-1,1]-p[0,1]; rise=float(round(r)) if abs(r)>0.45 else 0.0
    p=p[(p[:,0]>=lo+0.03)&(p[:,0]<=hi-0.03)]
    out=np.array([3.0,2.0,1.0,0.6,0.3,0.15]); p=np.concatenate([np.column_stack([lo-out,0*out]),p,np.column_stack([hi+out[::-1],0*out+rise])])
    # 台阶一级一级的：照每一级的当中配，不照棱
    if not rise and np.abs(p[:,1]).max()<=W.FLAT: return name,float(np.abs(p[:,1]).max()),[],rise
    xs=np.arange(lo-0.6,hi+0.61,0.04); ys=np.interp(xs,p[:,0],p[:,1]); q=np.column_stack([xs,ys]); best=None
    for shape in (('0/0','0/0/0','0//0') if rise else ('0//0','0/0//0','0//0/0','0/0/0')):
        def cost(x):
            v=W.bend(shape,x,p,rise); return np.sqrt(np.mean((W.body(v,q[:,0])-q[:,1])**2))*1.5+np.max(np.abs(W.body(v,q[:,0])-q[:,1]))*0.5+W.wrong(v)
        box=[(lo-0.35,hi+0.35)]*(len(shape)-1)+[(p[:,1].min()-0.05,p[:,1].max()+0.05)]*(shape.count('/')-1)
        x=np.round(differential_evolution(cost,box,seed=3,tol=1e-6,maxiter=260,popsize=14,polish=False).x,2); c=cost(x)
        if best is None or c<best[0]-0.02: best=(c,W.bend(shape,x,p,rise)[1:-1],shape)
    v=np.vstack([[p[0,0],0],best[1],[p[-1,0],rise]]); off=float(np.max(np.abs(W.body(v,q[:,0])-q[:,1])))
    return name,off,[[round(float(a),2),round(float(b),2)] for a,b in best[1]],rise
if __name__=='__main__':
    D={}
    for f in ['/mnt/project-files/art-tools/烛城资产库_12-30/清单/路和桥_走的线.json','/tmp/walk_new.json','/tmp/walk_b12.json']+sys.argv[1:]:
        for k,v in json.load(open(f)).items():
            if v: D[k]=v
    jobs=[]
    for k,v in D.items():
        seg=v if isinstance(v[0][0],list) else [v]
        pts=[q for s in seg for q in s]
        if k.startswith(('zc_step_','zc_dirt_','zc_slab_heave','zc_pave_','zc_slab_twin','zc_slab_one','zc_slab_vee','zc_log_jam','zc_beam_bare')) and '_low' not in k and '_up' not in k.replace('upright','') : jobs.append((k,pts))
    with Pool(2) as pool: R=list(pool.imap(one,jobs))
    json.dump({n:{'line':l,'rise':r,'off':round(o,3)} for n,o,l,r in R},open('/tmp/fit_ways.json','w'),ensure_ascii=False,indent=0)
    for n,o,l,r in R: print(n,'升%.0f'%r if r else '平','差 %.0f 厘米'%(o*100),l)
