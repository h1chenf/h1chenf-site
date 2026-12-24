"""拼整只：各部件分别出网格（可单独重做），存成 npz；parts.json 记材质通道。 用法：build.py 体素大小 [部件...]"""
import sys, os, time, json, numpy as np
from sdfkit import *
from body import *
OUT='/home/user/work/b2/parts/'; os.makedirs(OUT,exist_ok=True)
MAT={0:'dark',1:'steel',2:'bone',3:'dark2',4:'hole',5:'wax',6:'cloth'}
def save(n,V,Q,M,extra=None):
    N=normals(V,Q); np.savez(OUT+n+'.npz',V=V.astype(np.float32),Q=Q.astype(np.int32),N=N,M=M.astype(np.float16),**(extra or {})); print(f'{n}: {len(V)} 顶点',flush=True)
def tone(v,q,rel):
    """硬片不压浮雕，只取图上那一处的明暗给上色用；-1 = 没有。"""
    from relief import relief
    L=np.full(len(v),-1,np.float32); N=normals(v,q) if rel else None
    for parts,tag,mode,amp,msk in rel or ():
        m=relief(v,parts,tag,mode,0,N)[1]; k=1.0 if msk is None else msk(v,None); L=np.where((np.asarray(k)>.5)&(m>0),m,L)
    return L.astype(np.float32)
def finish(n,f,h,rel=None,lo=None,hi=None,sm=1,ns=10,bag=None,bagmat=None,calm=None):
    """出网格 → 抹掉体素台阶 → 按图压浮雕（rel=[(区域,名字,模式,强度,遮罩函数)]）→ 并上参数网格 bag。"""
    from relief import relief
    V,Q=f.mesh(h,lo=lo,hi=hi); M,cid,T,PH,R=f.attr(V,7)
    if sm: V=smooth(V,Q,sm,.4)
    if rel:
        Ns=normals(smoothc(V,Q,int(ns*(.6/h)**2)),Q); d=np.zeros(len(V),np.float32); lm=np.full(len(V),-1,np.float32)
        for parts,tag,mode,amp,msk in rel:
            a,m=relief(V,parts,tag,mode,1.0,Ns); a0=a; a=a*(amp(V) if callable(amp) else amp); k=1.0 if msk is None else msk(V,M); d+=a*k; m=m if calm is None else calm(V,m,a0*.4); lm=np.where(k>.5,m,lm)
            if mode=='comb':      # 图上亮的地方是骨，中等的是磨亮的铁，暗的是黑甲
                st=lambda a,b: (lambda t: t*t*(3-2*t))(np.clip((m-a)/(b-a),0,1)); bo=st(.44,.64)*k; ir=st(.17,.36)*k*(1-bo); q=M[:,0].copy(); M[:,2]+=q*bo; M[:,1]+=q*ir; M[:,0]=q*(1-bo-ir)
        V=V+Ns*d[:,None]; L=np.clip(lm,-1,1)
    else: L=np.full(len(V),-1,np.float32)
    if bag is not None:
        v,q,u=bag.get(); m=np.zeros((len(v),7),np.float32); m[np.arange(len(v)),2 if bagmat is None else bagmat]=1; t=tone(v,q,rel); t=np.where((m[:,2]>.5)&(t>0),np.clip(t,.50,1),t); Q=np.vstack([Q,q+len(V)]); V=np.vstack([V,v]); M=np.vstack([M,m]); L=np.r_[L,t]      # 立起来的骨筋自己就是亮的，不跟着底下的暗处走
    save(n,V,Q,M,dict(L=L)); return V,Q
def ramp(x,a,b): return np.clip((x-a)/(b-a),0,1)
SKIN=['torso','neck','hip','thigh','shin','boot','web','spine']      # 身上从图里取筋纹的区域
def calm_(V,m,a):
    """胸、背、胯：骨色只留给立起来的骨筋和起了棱的地方，中间的甲面压回暗灰，不把图上的明暗原样印上去。"""
    py=GZ-V[:,2]; z=ramp(py,222,236)*(1-ramp(py,356,384))+.62*ramp(py,356,384)*(1-ramp(py,440,474)); r=np.clip((a-.30)/.3,0,1); mid=.25+.13*r; return np.where(m>0,m+(mid-m)*z*(.86-.30*r),m)
def body(h):
    from armor import armor; from legs import legs; from hips import hips; from back import back; from shards import Bag
    f=base(arms=False); st,bo=armor(f.copy(),np.random.default_rng(3)); s2,b2=legs(f.copy(),np.random.default_rng(8)); s3,b3=hips(f.copy(),np.random.default_rng(9)); s5,b5=back(f.copy(),np.random.default_rng(11))
    for x,y in ((st,s2),(bo,b2),(st,s3),(bo,b3),(st,s5),(bo,b5)): x.add(*y.get())
    py=lambda V: GZ-V[:,2]; C=Bag(); v,q,u=st.get(); C.add(v,q,u); n1=len(v); v,q,u=bo.get(); C.add(v,q,u); bm=np.r_[np.full(n1,1),np.full(len(v),2)]
    finish('body',f,h,[(SKIN,'bd','comb',lambda V: .16+.50*ramp(py(V),362,398)+.40*ramp(py(V),232,215),None)],lo=(-125,-90,0.02),hi=(125,70,fz(150)),sm=0,ns=8,bag=C,bagmat=bm,calm=calm_)
def half(bag,s):
    """左右都在一个 Bag 里时取一侧。"""
    v,q,u=bag.get(); q=q[(v[q[:,0],0]>0)==(s>0)]; k,r=np.unique(q,return_inverse=True); return v[k],r.reshape(-1,4).astype(np.int32),u[k]
def arms(h):
    from hands import hand; from gaunt import gauntlet; from shards import Bag
    ST,BO=gauntlet(np.random.default_rng(31)); py=lambda V: GZ-V[:,2]
    for s,n in ((1,'arm_L'),(-1,'arm_R')):
        f=Field(); arm_base(f,s<0,0); f.mark(); hand(f,s); C=Bag(); a=half(ST,s); C.add(*a); C.add(*half(BO,s)); v=C.n
        finish(n,f,h,[(['arm'],'arm','comb',.75,lambda V,M: ramp(py(V),488,480)),(['hand'],'hand','comb',.30,lambda V,M: ramp(py(V),484,492))],ns=5,bag=C,bagmat=np.r_[np.full(len(a[0]),1),np.full(v-len(a[0]),2)])
def param(n,bag,mat,extra=(),L=None):
    """纯参数网格的部件；extra=[(V,Q,材质号),...]。"""
    v,q,u=bag.get(); Vs,Qs,Ms,o=[v],[q],[np.full(len(v),mat)],len(v)
    for a,b,m in extra: Vs.append(np.asarray(a,np.float32)); Qs.append(b+o); Ms.append(np.full(len(a),m)); o+=len(a)
    V,Q,m=np.vstack(Vs),np.vstack(Qs).astype(np.int32),np.concatenate(Ms); M=np.zeros((len(V),7),np.float32); M[np.arange(len(V)),m]=1; save(n,V,Q,M,dict(L=np.full(len(V),-1,np.float32) if L is None else np.r_[L,np.full(len(V)-len(L),-1)].astype(np.float32)))
def crown_(h):
    from crown import crown,skull,tone as ct; from veil import temple
    (V,Q,g),B=crown(np.random.default_rng(11),min(h,.45)); B.add(*temple(np.random.default_rng(9)).get()); v,q,_=B.get(); a,b=skull().mesh(.9); n=len(V); W=np.vstack([V,v]); R=np.vstack([Q,q+n]).astype(np.int32); L=np.r_[ct(W,normals(W,R)),np.full(len(a),-1)]
    M=np.zeros((len(L),7),np.float32); M[:n,2]=1-g; M[:n,4]=g; M[n:len(W),2]=1; M[len(W):,4]=1; save('crown',np.vstack([W,a]),np.vstack([R,b+len(W)]),M,dict(L=L.astype(np.float32)))
def veil_(h):
    from veil import veil
    from comb import comb; from relief import S,sample
    b=veil(np.random.default_rng(7)); V=b.get()[0]; M=comb('front',(0,0,1024,1024),S,it=2,run=1.8,sharp=.55)[0]; param('veil',b,5,L=sample(M,(0,0,1024*S,1024*S),V[:,0]+CXF,GZ-V[:,2]).astype(np.float32))
def wings(h):
    from wings import core,wing; from shards import Bag
    for s,n in ((1,'wing_L'),(-1,'wing_R')):
        f=Field(); core(f,s,None); V,Q,g,L=wing(s,np.random.default_rng(5+(s<0)),min(h,.5)); a,b=f.mesh(.9); M=np.zeros((len(V)+len(a),7),np.float32); M[:len(V),2]=1-g; M[:len(V),4]=g; M[len(V):,4]=1; save(n,np.vstack([V,a]),np.vstack([Q,b+len(V)]),M,dict(L=np.r_[L,np.full(len(a),-1)].astype(np.float32)))
def cape_(h):
    from cape import panel,tails
    for (V,Q),n in zip([panel(1,seed=0.),panel(-1,seed=1.3)]+tails(),('cape_L','cape_R','tail_a','tail_b')): M=np.zeros((len(V),7)); M[:,6]=1; save(n,V,Q,M,dict(L=np.full(len(V),-1.)))
ALL=dict(body=body,arms=arms,crown=crown_,veil=veil_,wings=wings,cape=cape_)
def load(names=None,skip=()):
    """M 的前 7 列是材质权，第 8 列是图上那一处的明暗（-1 = 没有）。"""
    Vs,Qs,Ns,Ms,P,o=[],[],[],[],[],0
    for fn in sorted(os.listdir(OUT)):
        n=fn[:-4]
        if (names and n not in names) or n in skip or not fn.endswith('.npz'): continue
        z=np.load(OUT+fn); Vs.append(z['V']); Qs.append(z['Q']+o); Ns.append(z['N']); Ms.append(np.c_[z['M'].astype(np.float32),z['L'].astype(np.float32)]); P.append((n,o,o+len(z['V']))); o+=len(z['V'])
    return np.vstack(Vs),np.vstack(Qs),np.vstack(Ns),np.vstack(Ms),P
if __name__=='__main__':
    h=float(sys.argv[1]); w=sys.argv[2:] or list(ALL)
    for k in w: t=time.time(); ALL[k](h*(.75 if k in ('crown','veil','arms') else 1)); print(k,round(time.time()-t,1),'s',flush=True)
