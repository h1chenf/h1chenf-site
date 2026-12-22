"""绑骨：把 pack.py 烘好的三组网格（身体、骨、蜡布）拼成一具能动的身子，存 rig.npz。
用法：rig.py [输出.npz]          （约 20 秒；先跑过 pack.py 烘 身体/骨/蜡布）

坐标换成动作用的：x 朝前、y 朝左、z 朝上，单位米，脚踩 z=0。骨头朝向一律记“相对静止姿势转了多少”，静止时都是单位阵，只存头和尾的位置。
身子 20 根 + 手指 30 根 + 肩甲 2 根 + 骨刃 8 根（每侧四片大骨刃各一根，能张开、能单独缩没）+ 布骨（面纱 9×5、披风每片 9×4、腿间布尾 6×2）。
布骨的静止位置就是布点，动起来由 cloth.py 算。"""
import sys, time, numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from sdfkit import curve, unit
from body import GZ, foot
import hands, cape
SC=3.5/(GZ-66.0); PK='/home/user/work/b2/pack/'; OUT='/home/user/work/b2/rig/rig.npz'
def E(P):
    """参考图坐标（X 左、Y 后、py 往下）→ 动作坐标（米）。"""
    P=np.asarray(P,float); return np.stack([-P[...,1],P[...,0],GZ-P[...,2]],-1)*SC
def W2E(V): V=np.asarray(V,float); return np.stack([-V[...,1],V[...,0],V[...,2]],-1)*SC      # 模型坐标 → 动作坐标
def sm(u): u=np.clip(u,0,1); return u*u*(3-2*u)
def flip(p,s): p=np.array(p,float); p[...,1]*=s; return p
# ---------------------------------------------------------------- 骨架
B=[]
def bone(n,p,h,t): B.append((n,p,np.array(h,float),np.array(t,float)))
HIP,SPI,CHE,NEC,HEA,TOP=[E(p) for p in ((0,-4,456),(0,-9,404),(0,-10,334),(0,0,232),(0,-2,197),(0,-10,66))]
SHO,UAR,ELB,WRI=[E(p) for p in ((14,12,250),(72,32,270),(113.5,40,387),(166,15.5,502))]
THI,KNE,ANK=[E(p) for p in ((38,-4,452),(58.5,-3,652),(74.6,10,862))]; BAL,TIP,HEE=[W2E(foot([q]))[0] for q in ((60,0,6),(101,0,1),(-18,2,0))]
FING={n:W2E(np.array(hands.bones(n)[0])) for n in 'imrpt'}; FN=dict(i='idx',m='mid',r='rng',p='pky',t='thb')
bone('root','',(HIP[0],0,0),(HIP[0],0,.3)); bone('hips','root',HIP,SPI); bone('spine','hips',SPI,CHE); bone('chest','spine',CHE,NEC); bone('neck','chest',NEC,HEA); bone('head','neck',HEA,TOP)
HF={}
for s,g in (('L',1.),('R',-1.)):
    f=lambda p: flip(p,g)
    bone('shoulder_'+s,'chest',f(SHO),f(UAR)); bone('uarm_'+s,'shoulder_'+s,f(UAR),f(ELB)); bone('farm_'+s,'uarm_'+s,f(ELB),f(WRI)); bone('hand_'+s,'farm_'+s,f(WRI),f(FING['m'][1]))
    bone('thigh_'+s,'hips',f(THI),f(KNE)); bone('shin_'+s,'thigh_'+s,f(KNE),f(ANK)); bone('foot_'+s,'shin_'+s,f(ANK),f(BAL)); bone('toe_'+s,'foot_'+s,f(BAL),f(TIP))
    Y=unit(f(FING['m'][1])-f(WRI)); Z=unit(f(FING['i'][1])-f(FING['p'][1])); Z=unit(Z-Y*(Z@Y)); HF[s]=np.stack([np.cross(Y,Z),Y,Z],1)      # 手的坐标系：Y 指尖、Z 食指那边、X = Y×Z（左手是掌心，右手是手背）
    for n,J in FING.items():
        q=[f(p) for p in (J[1:] if n!='t' else J)]
        for k in range(3): bone(f'{FN[n]}{k+1}_{s}',('hand_'+s) if k==0 else f'{FN[n]}{k}_{s}',q[k],q[k+1])
WING=dict(G1=((92,46,232),(167.5,97,248)),G3=((92,58,254),(159.5,108,271)),G4=((86,34,258),(205.6,122,377)),G5=((78,28,272),(231.5,94.5,479)))
for s,g in (('L',1.),('R',-1.)):
    bone('pauld_'+s,'shoulder_'+s,flip(E((62,26,250)),g),flip(E((100,46,240)),g))
    for n,(a,b) in WING.items(): bone(f'{n}_{s}','pauld_'+s,flip(E(a),g),flip(E(b),g))
NB=len(B)
# ---------------------------------------------------------------- 布点：行从上到下，列从一边到另一边
VR=[172,212,258,312,376,448,528,616,718]; VC=[-26,-13,-3.5,8,24]
def veilpt(X,py):
    from veil import yfront
    y=float(yfront(np.array([max(py,168)]))[0]); k=np.interp(py,[172,212,258,300],[1,1,.75,0]); return (X*(1-.0*k),y+k*(X/27.)**2*26+abs(X)*.02,py)
GRID={'veil':np.array([[E(veilpt(x,p)) for x in VC] for p in VR])}
CR=[0,.05,.13,.23,.34,.46,.60,.76,1.0]; CC=[0,.34,.67,1.0]
_a,_b=cape.surf(400); _t=np.linspace(0,1,400)
CAPE=np.array([[[np.interp(t,_t,(_a*(1-u)+_b*u)[:,k]) for k in range(3)] for u in CC] for t in CR])
for s,g in (('L',1.),('R',-1.)): GRID['cape_'+s]=flip(W2E(CAPE),g)
TR=[(462,0),(505,.13),(555,.28),(610,.45),(675,.66),(786,1.0)]
GRID['tail_a']=np.array([[E((-17.5-4*u,-26+6*u,p))] for p,u in TR]); GRID['tail_b']=np.array([[E((17.5+3*u,-26+5*u,462+240*u))] for _,u in TR])
PAR={'veil':'head','cape_L':'chest','cape_R':'chest','tail_a':'hips','tail_b':'hips'}; GI={}
for k,G in GRID.items():
    GI[k]=np.arange(G.shape[0]*G.shape[1]).reshape(G.shape[:2])+len(B)
    for r in range(G.shape[0]):
        for c in range(G.shape[1]): bone(f'{k}_{r}_{c}',PAR[k],G[r,c],G[min(r+1,G.shape[0]-1),c])
bn=[b[0] for b in B]; bi={n:k for k,n in enumerate(bn)}; H=np.array([b[2] for b in B]); TT=np.array([b[3] for b in B]); par=np.array([bi[b[1]] if b[1] else -1 for b in B])
# ---------------------------------------------------------------- 权重
def chain(p,pts,width,shift=None):
    """一串关节，中间每个关节按角平分面过渡，返回每一段的权重。"""
    pts=[np.asarray(q,float) for q in pts]; n=len(pts)-1; t=np.ones((len(p),n+1)); t[:,n]=0
    for k in range(1,n): nn=unit(unit(pts[k]-pts[k-1])+unit(pts[k+1]-pts[k])); t[:,k]=sm(((p-pts[k])@nn-(shift[k-1] if shift else 0)+width[k-1])/(2*width[k-1]))
    out=np.zeros((len(p),n)); acc=np.ones(len(p))
    for k in range(n): out[:,k]=acc*(1-t[:,k+1] if k<n-1 else 1); acc=acc*t[:,k+1]
    return out
def comps(F,n):
    e=np.vstack([F[:,:2],F[:,1:]]); k,l=connected_components(sparse.coo_matrix((np.ones(len(e),np.int8),(e[:,0],e[:,1])),shape=(n,n)),directed=False); return l
def smoothw(W,F,sel,it,lam=.6):
    """在同一块表面上把权重揉匀。"""
    n=len(W); f=F[sel[F].all(1)]; e=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); e=np.vstack([e,e[:,::-1]]); M=sparse.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)).tocsr(); M.data[:]=1; d=np.maximum(np.asarray(M.sum(1)).ravel(),1); M=sparse.diags(1/d)@M; keep=(np.asarray(M.sum(1)).ravel()>0)&sel
    for _ in range(it): w2=M@W; W[keep]=W[keep]*(1-lam)+w2[keep]*lam
    return W
def main(out):
    t0=time.time(); say=lambda *a: print(round(time.time()-t0,1),*a,flush=True)
    Vs,Fs,Us,Ns,Ps,Ms,o=[],[],[],[],[],[],0
    for m,g in enumerate(('身体','骨','蜡布')):
        z=np.load(PK+g+'.npz'); v,f=z['V'],z['F']; pv=np.empty(len(v),'U8'); pv[f.ravel()]=np.repeat(z['part'],3); Vs.append(v); Fs.append(f+o); Us.append(z['UV']); Ns.append(z['N']); Ps.append(pv); Ms.append(np.full(len(f),m,np.int8)); o+=len(v)
    Vp=np.vstack(Vs).astype(float); F=np.vstack(Fs); UV=np.vstack(Us); Nn=np.vstack(Ns); part=np.concatenate(Ps); mat=np.concatenate(Ms); P=W2E(Vp); N=len(P)
    # 展开贴图时接缝两边的点是分开的：权重在合并过的点上算
    key=np.c_[np.round(P*2e4).astype(np.int64),np.unique(part,return_inverse=True)[1]]; _,rep,wid=np.unique(key,axis=0,return_index=True,return_inverse=True); wid=wid.ravel(); p=P[rep]; f=wid[F]; pt=part[rep]; X,Y_,py=Vp[rep,0],Vp[rep,1],GZ-Vp[rep,2]; n=len(p); W=np.zeros((n,len(B)),np.float32); say('点',N,'合并后',n)
    I=lambda *k: [bi[q] for q in k]
    # 躯干：腰、胸、脖子一节节过渡；胯往下分给两条腿
    b=pt=='body'; q=p[b]; wt=chain(q,[HIP-[0,0,.2],SPI,CHE,NEC,HEA,TOP],[.095,.105,.05,.035])
    zq=GZ-py[b]; th=sm((GZ-424-zq)/82.); sl=np.where(zq<GZ-506,(X[b]>0)*1.,sm((X[b]+8)/16.)); wb=np.zeros((b.sum(),len(B)),np.float32); wb[:,I('hips','spine','chest','neck','head')]=wt*(1-th)[:,None]
    for s,g,w in (('L',1.,sl),('R',-1.,1-sl)):
        fl=lambda a: flip(a,g); K=[fl(a) for a in (THI+(THI-KNE)*.5,KNE,ANK,BAL,TIP)]; c=chain(q,K,[.085,.055,.03]); d=q[:,:2]-fl(ANK)[:2]; fw=fl(TIP)[:2]-fl(ANK)[:2]; fw/=np.linalg.norm(fw); toe=sm(((d@fw)/SC-54)/16.)*(q[:,2]<.12); ft=c[:,2]+c[:,3]      # 鞋跟不跟着脚尖折
        for nm,v in (('thigh_',c[:,0]),('shin_',c[:,1]),('foot_',ft*(1-toe)),('toe_',ft*toe)): wb[:,bi[nm+s]]+=th*w*v
    W[b]=wb; W=smoothw(W,f,b,16); say('身子')
    # 手臂：肩头埋在肩甲里；护腕整块跟小臂；手指各跟各的
    for s,g in (('L',1.),('R',-1.)):
        a=pt=='arm_'+s; q=flip(p[a],g); c=chain(q,[UAR-(ELB-UAR)*.5,ELB,WRI,FING['m'][1]],[.058,.030],[0,.030]); top=sm((UAR[2]+.03-q[:,2])/.13); wa=np.zeros((a.sum(),len(B)),np.float32); wa[:,bi['shoulder_'+s]]=1-top; wa[:,I('uarm_'+s,'farm_'+s,'hand_'+s)]=c*top[:,None]
        J={k:(v if k!='t' else np.vstack([v[0]-(v[1]-v[0])*.6,v])) for k,v in FING.items()}; D=[]; C=[]
        for k,j in J.items():
            best=np.full(len(q),9.)
            for u,v in zip(j[1:-1],j[2:]): e=v-u; tt=np.clip((q-u)@e/(e@e),0,1); best=np.minimum(best,np.linalg.norm(q-u-e*tt[:,None],axis=1))
            D.append(best); C.append(chain(q,[j[0],*j[1:]],[.020,.013,.011] if k!='t' else [.020,.013,.010]))
        D=np.stack(D,1); who=D.argmin(1); hw=wa[:,bi['hand_'+s]].copy(); wa[:,bi['hand_'+s]]=0
        for k,nm in enumerate(J):
            m=who==k; fade=sm((.045-D[:,k])/.02) if nm=='t' else np.ones(len(q)); fd=C[k]; wa[m,bi['hand_'+s]]+=hw[m]*(1-(1-fd[m,0])*fade[m])
            for j in range(3): wa[m,bi[f'{FN[nm]}{j+1}_{s}']]+=hw[m]*fd[m,j+1]*fade[m]
        W[a]=wa; hd=a&(np.where(True,flip(p,g)[:,2],0)<WRI[2]+.02); W=smoothw(W,f,a&~hd,10); W=smoothw(W,f,a,2)
    say('手臂')
    # 骨冠：整个跟头；鬓边披到肩甲上的骨丝，下半截跟胸口走
    c=pt=='crown'; k=sm((py[c]-206)/42.)*sm((np.abs(X[c])-26)/9.); W[c,bi['head']]=1-k*.85; W[c,bi['chest']]=k*.85
    # 肩甲和骨刃：按连成一块的壳分，挨着哪片大骨刃就跟哪片
    lb=comps(f,n)
    for s,g in (('L',1.),('R',-1.)):
        m=np.flatnonzero(pt=='wing_'+s); l=lb[m]; u,cnt=np.unique(l,return_counts=True); big=u[np.argsort(-cnt)]; big=[k for k in big if (l==k).sum()>300][:6]; tip={nm:flip(E(ab[1]),g) for nm,ab in WING.items()}; own={}; cap=big[0]
        for nm,tp in tip.items(): d=[np.linalg.norm(p[m[l==k]]-tp,axis=1).min() if k!=cap else 9 for k in big]; own[big[int(np.argmin(d))]]=nm
        assert len(own)==4,own
        T={k:cKDTree(p[m[l==k]]) for k in (cap,*own)}
        for k in u:
            v=m[l==k]
            if k in T: who=k
            else: d={j:np.sort(t.query(p[v])[0])[:max(3,len(v)//12)].mean()*(1.5 if j==cap else 1) for j,t in T.items()}; who=min(d,key=d.get)
            W[v,bi[(own[who] if who in own else 'pauld')+'_'+s]]=1
        print(s,{own.get(k,'肩甲'):int((l==k).sum()) for k in T},{n_:int((W[m][:,bi[n_+'_'+s]]>0).sum()) for n_ in ('pauld',*WING)})
    # 面纱：一缕一缕是分开的壳，同一缕只按平均的左右位置取列，免得被扯斜
    m=np.flatnonzero(pt=='veil'); l=lb[m]; xm=np.zeros(len(m))
    for k in np.unique(l): xm[l==k]=X[m[l==k]].mean()
    def lin(v,k): k=np.asarray(k,float); i=np.clip(np.searchsorted(k,v)-1,0,len(k)-2); t=np.clip((v-k[i])/(k[i+1]-k[i]),0,1); return i,t
    r,tr=lin(py[m],VR); c,tc=lin(xm,VC); G=GI['veil']
    for i,j,w in ((r,c,(1-tr)*(1-tc)),(r+1,c,tr*(1-tc)),(r,c+1,(1-tr)*tc),(r+1,c+1,tr*tc)): np.add.at(W,(m,G[i,j]),w)
    # 披风：反查在布面上的 (横, 竖)
    uu,tt=np.meshgrid(np.linspace(0,1,61),np.linspace(0,1,241)); S=np.stack([np.interp(tt,_t,_a[:,k])*(1-uu)+np.interp(tt,_t,_b[:,k])*uu for k in range(3)],-1).reshape(-1,3); tr_=cKDTree(W2E(S))
    for s,g in (('L',1.),('R',-1.)):
        m=np.flatnonzero(pt=='cape_'+s); _,i=tr_.query(flip(p[m],g)); u,t=uu.ravel()[i],tt.ravel()[i]; r,a=lin(t,CR); c,b_=lin(u,CC); G=GI['cape_'+s]
        for i,j,w in ((r,c,(1-a)*(1-b_)),(r+1,c,a*(1-b_)),(r,c+1,(1-a)*b_),(r+1,c+1,a*b_)): np.add.at(W,(m,G[i,j]),w)
    for s,tip in (('tail_a',786),('tail_b',702)):
        m=np.flatnonzero(pt==s); u=(py[m]-462)/(tip-462); r,a=lin(u,[q[1] for q in TR]); G=GI[s][:,0]; np.add.at(W,(m,G[r]),1-a); np.add.at(W,(m,G[r+1]),a)
    say('骨甲和布')
    sm_=W.sum(1); assert (sm_>.98).all(),(np.unique(pt[sm_<=.98]),sm_.min()); ix=np.argsort(-W,axis=1)[:,:4].astype(np.int16); ww=np.take_along_axis(W,ix.astype(int),1); ww/=ww.sum(1,keepdims=True)
    np.savez(out,P=P.astype(np.float32),F=F.astype(np.int32),UV=UV.astype(np.float32),N=np.stack([-Nn[:,1],Nn[:,0],Nn[:,2]],1).astype(np.float32),part=part,mat=mat,H=H,TT=TT,bn=np.array(bn),par=par,wi=ix[wid],ww=ww[wid].astype(np.float32),hfL=HF['L'],hfR=HF['R'],nbody=NB,ball=BAL,tip=TIP,heel=HEE,**{'grid_'+k:v for k,v in GI.items()})
    say('骨头',len(B),'身子',NB,'存好',out)
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else OUT)
