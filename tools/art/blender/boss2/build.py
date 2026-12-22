"""拼整只：各部件分别出网格（可单独重做），存成 npz；parts.json 记材质通道。 用法：build.py 体素大小 [部件...]"""
import sys, os, time, json, numpy as np
from sdfkit import *
from body import *
OUT='/home/user/work/b2/parts/'; os.makedirs(OUT,exist_ok=True)
MAT={0:'dark',1:'steel',2:'bone',3:'dark2',4:'hole',5:'wax',6:'cloth'}
def save(n,V,Q,M,extra=None):
    N=normals(V,Q); np.savez(OUT+n+'.npz',V=V.astype(np.float32),Q=Q.astype(np.int32),N=N,M=M.astype(np.float16),**(extra or {})); print(f'{n}: {len(V)} 顶点',flush=True)
def finish(n,f,h,rel=None,lo=None,hi=None,sm=1,ns=10,bag=None):
    """出网格 → 抹掉体素台阶 → 按图压浮雕（rel=[(区域,名字,模式,强度,遮罩函数)]）→ 并上参数网格 bag。"""
    from relief import relief
    V,Q=f.mesh(h,lo=lo,hi=hi); M,cid,T,PH,R=f.attr(V,7)
    if sm: V=smooth(V,Q,sm,.4)
    if rel:
        Ns=normals(smooth(V,Q,int(ns*(.6/h)**2)),Q); d=np.zeros(len(V),np.float32); lm=np.zeros(len(V),np.float32)
        for parts,tag,mode,amp,msk in rel:
            a,m=relief(V,parts,tag,mode,amp,Ns); k=1.0 if msk is None else msk(V,M); d+=a*k; lm=np.maximum(lm,m*k)
        V=V+Ns*d[:,None]; L=np.clip(lm,0,1)
    else: L=np.zeros(len(V),np.float32)
    if bag is not None:
        v,q,u=bag.get(); m=np.zeros((len(v),7),np.float32); m[:,2]=1; Q=np.vstack([Q,q+len(V)]); V=np.vstack([V,v]); M=np.vstack([M,m]); L=np.r_[L,np.zeros(len(v),np.float32)]
    save(n,V,Q,M,dict(L=L)); return V,Q
def ramp(x,a,b): return np.clip((x-a)/(b-a),0,1)
def body(h):
    from armor import armor,strands_body
    f=base(arms=False); b=f.copy(); f.mark(); rng=np.random.default_rng(3); armor(f,b,rng); py=lambda V: GZ-V[:,2]
    hip=lambda V: ramp(py(V),384,394)*ramp(py(V),470,458)
    spn=lambda V: ramp(py(V),232,240)*ramp(py(V),380,350)*ramp(V[:,1],10,18)*ramp(np.abs(V[:,0]),46-.18*(py(V)-240),36-.18*(py(V)-240))
    finish('body',f,h,[(['torso','thigh','shin','boot'],'body','line',1.0,lambda V,M:ramp(py(V),296,306)*(1-hip(V))*(1-spn(V))),(['hip'],'hip','lat',1.0,lambda V,M:hip(V)),(['web'],'web','web',1.0,lambda V,M:ramp(py(V),214,222)*ramp(py(V),306,292)*(V[:,1]<14)),(['spine'],'spine','web',.8,lambda V,M:spn(V)),(['neck'],'neck','web',.9,lambda V,M:ramp(py(V),166,172)*ramp(py(V),244,234))],lo=(-125,-70,0.02),hi=(125,70,fz(150)))
def arms(h):
    from armor import band; from strands import lay,lines,REG,mx,bone_or_steel; from hands import hand
    from concurrent.futures import ThreadPoolExecutor
    for s,n in ((1,'arm_L'),(-1,'arm_R')):
        f=Field(); arm_base(f,s<0,0); b=f.copy(); f.mark(); rng=np.random.default_rng(21+s)
        bb=lambda p:(int(min(q[0] for q in p)-2),int(min(q[1] for q in p)-2),int(max(q[0] for q in p)+3),int(max(q[1] for q in p)+3))
        fp=REG['front']['arm'] if s<0 else mx(REG['front']['arm']); bp=REG['back']['arm'] if s>0 else mx(REG['back']['arm'],2*CXB); jobs=[('front',fp),('side',REG['side']['arm']),('back',bp)]
        for v,p in jobs:
            L=[t for t in lines(v,bb(p),poly=[[list(q) for q in p]]) if t['len']>13 and np.mean(t['r'])>.8]; lay(f,b,L,v,rng,flip=(v=='side' and s<0),matf=bone_or_steel,k=.8,rk=.42,r0=.3,emb=.3,minl=9)
        hand(f,s,rng); lo,hi=f.bounds(); finish(n,f,h,[(['arm'],'arm',(.5,.42),lambda V,M:np.clip((V[:,2]-fz(490))/10,0,1))])
def crown_(h):
    from crown import crown; from veil import temple
    f=Field(); rng=np.random.default_rng(11); crown(f,rng); temple(f,rng); finish('crown',f,h,[(['crown'],'crown',(.45,.55),lambda V,M:np.clip((fz(122)-V[:,2])/12,.25,1)*np.clip((V[:,2]-fz(186))/8,0,1))],hi=(80,60,fz(52)),lo=(-80,-70,fz(246)))
def veil_(h):
    from veil import veil
    f=Field(); veil(f,np.random.default_rng(7)); finish('veil',f,h,[(['veil'],'veil',(.38,.35),lambda V,M:np.clip((V[:,2]-fz(560))/60,0,1))],ns=6)
def wings(h):
    from wings import pauldron; from strands import lay,lines,REG,mx
    for s,n in ((1,'wing_L'),(-1,'wing_R')):
        f=Field(); rng=np.random.default_rng(5+(s<0)); pauldron(f,rng,(s,)); b=base(arms=True,boots=False)
        for o,q,i in zip(f.oi,f.of,f.info): pass
        g=f.copy(); full=base(arms=True,boots=False)
        p=REG['front']['web']; p=p if s<0 else mx(p); bb=lambda p:(int(min(q[0] for q in p)-2),int(min(q[1] for q in p)-2),int(max(q[0] for q in p)+3),int(max(q[1] for q in p)+3))
        from wings import web_surface; ws=web_surface(full,s)
        for v,pp in (('front',p),('side',REG['side']['web'])):
            L=[t for t in lines(v,bb(pp),poly=[[list(q) for q in pp]],lo=.3,hi=.8,minlen=7) if np.mean(t['l'])>105 and t['len']>8]; c=lay(f,ws,L,v,rng,flip=(v=='side' and s<0),matf=lambda l:2,k=1.1,rk=.55,r0=.4,rmax=2.2,emb=-.4,minl=7,cut=.45); print('web',v,c)
        finish(n,f,h,[(['paul'],'paul',(.5,.8),lambda V,M:np.clip(1.15-np.linalg.norm((V-np.array([s*72,28,fz(248)]))*[1,1,1.1],axis=1)/62,.12,1))],ns=10)
def cape_(h):
    from cape import panel,tails
    for (V,Q),n in zip([panel(1,seed=0.),panel(-1,seed=1.3)]+tails(),('cape_L','cape_R','tail_a','tail_b')): M=np.zeros((len(V),7)); M[:,6]=1; save(n,V,Q,M)
ALL=dict(body=body,arms=arms,crown=crown_,veil=veil_,wings=wings,cape=cape_)
def load(names=None,skip=()):
    Vs,Qs,Ns,Ms,P,o=[],[],[],[],[],0
    for fn in sorted(os.listdir(OUT)):
        n=fn[:-4]
        if (names and n not in names) or n in skip or not fn.endswith('.npz'): continue
        z=np.load(OUT+fn); Vs.append(z['V']); Qs.append(z['Q']+o); Ns.append(z['N']); Ms.append(z['M'].astype(np.float32)); P.append((n,o,o+len(z['V']))); o+=len(z['V'])
    return np.vstack(Vs),np.vstack(Qs),np.vstack(Ns),np.vstack(Ms),P
if __name__=='__main__':
    h=float(sys.argv[1]); w=sys.argv[2:] or list(ALL)
    for k in w: t=time.time(); ALL[k](h*(.75 if k in ('crown','veil','arms') else 1)); print(k,round(time.time()-t,1),'s',flush=True)
