"""把一个人的几圈（左右镜像也算）叠成一圈，用谐波拟合。
  chans(T) → 每格一行的量；fold(takes, K) → 每样量的谐波系数 + 落脚、抬脚在一圈的几分之几"""
from hg import *
from scipy.optimize import minimize
NAMES=["px","py","pz","yaw","lean","list","twist","bend","side","hyaw","hpitch","hroll"]+[a+s for s in "RL" for a in ("bx","by","bz","ax","ay","az","fp","fy","ux","uy","uz","vx","vy","vz","kx","ky","kz")]
NEG={"py","yaw","list","twist","side","hyaw","hroll"}|{a+s for s in "RL" for a in ("by","ay","fy","uy","vy","ky")}
IX={n:i for i,n in enumerate(NAMES)}
def swap(n): return n[:-1]+("L" if n[-1]=="R" else "R") if n[-1] in "RL" and n not in NAMES[:12] else n
MI=np.array([IX[swap(n)] for n in NAMES]); MS=np.array([-1.0 if n in NEG else 1.0 for n in NAMES])
def chans(T):
    """px…：胯中点（两个大腿根的中间）在哪；b 脚掌根、a 脚踝相对自己那边大腿根；fp 脚底斜度；u v 上臂小臂指哪（相对胸口）；k 膝盖相对大腿根"""
    n=T.n; Y=np.zeros((n,len(NAMES))); mid=(T.p("LeftUpLeg")+T.p("RightUpLeg"))/2; Y[:,:3]=mid
    e=np.degrees(np.unwrap(np.radians(euz(T.o("Hips"))),axis=0)); Y[:,3:6]=e
    Rc=T.o("Spine1"); Y[:,6:9]=euz(np.einsum("fji,fjk->fik",T.o("Hips"),Rc)); Y[:,9:12]=np.degrees(np.unwrap(np.radians(euz(T.o("Head"))),axis=0))
    for s in "RL":
        S=SD[s]; o=IX["bx"+s]; H=T.p(S+"UpLeg"); Y[:,o:o+3]=T.p(S+"ToeBase")-H; Y[:,o+3:o+6]=T.p(S+"Foot")-H; d=T.p(S+"ToeBase")-T.p(S+"Foot"); Y[:,o+6]=np.degrees(np.unwrap(np.arctan2(d[:,2],d[:,0]*np.sign(1)))); Y[:,o+7]=0
        fx=T.o(S+"Foot")@(T.S[S+"ToeBase"]-T.S[S+"Foot"]); Y[:,o+7]=0
        for q,(a,b) in enumerate((("Arm","ForeArm"),("ForeArm","Hand"))): v=T.p(S+b)-T.p(S+a); v/=np.linalg.norm(v,axis=1)[:,None]; Y[:,o+8+3*q:o+11+3*q]=np.einsum("fji,fj->fi",Rc,v)
        Y[:,o+14:o+17]=T.p(S+"Leg")-H
    return Y
LIN={"px":1,"py":1,"pz":1,"yaw":1}                               # 每条片子各自的慢漂（一次），不算进圈里
def basis(ph,K): return np.stack([np.ones_like(ph)]+[f(2*np.pi*k*ph) for k in range(1,K+1) for f in (np.cos,np.sin)],1)
class Fold:
    def __init__(s,takes,K,ph0,sym=True,edge=0.06):
        s.K,s.takes,s.sym=K,takes,sym; s.Y=[chans(T) for T in takes]; s.P=[list(p) for p in ph0]                # 每条：右脚落地在第几秒、一圈几秒
        s.w=[np.clip(np.minimum(T.t-T.t[0],T.t[-1]-T.t)/edge,0.05,1) for T in takes]; s.scale=None
        for _ in range(6): s.fit(); s.move()
        s.fit()
    def rows(s,i,P=None):
        T,Y=s.takes[i],s.Y[i]; t0,Tc=s.P[i] if P is None else P; ph=(T.t-t0)/Tc; out=[(ph,Y,s.w[i],i,1)]
        if s.sym: out.append((ph+0.5,Y[:,MI]*MS,s.w[i],i,-1))
        return out
    def fit(s):
        R=[r for i in range(len(s.takes)) for r in s.rows(i)]; nt=len(s.takes); A=np.concatenate([basis(r[0],s.K) for r in R]); W=np.concatenate([r[2] for r in R])[:,None]; Yy=np.concatenate([r[1] for r in R]); D=len(NAMES); s.C=np.zeros((A.shape[1],D)); s.lin=np.zeros((nt,2,D)); s.res=np.zeros(D)
        for j,nm in enumerate(NAMES):
            if nm in LIN:                                        # 每条、每个镜像各配一条直线
                E=np.zeros((len(A),2*len(R))); o=0
                for q,r in enumerate(R): m=len(r[0]); E[o:o+m,2*q]=1; E[o:o+m,2*q+1]=s.takes[r[3]].t; o+=m
                B=np.concatenate([A[:,1:],E],1); c=np.linalg.lstsq(B*W,Yy[:,j:j+1]*W,rcond=None)[0][:,0]; s.C[1:,j]=c[:A.shape[1]-1]; e=c[A.shape[1]-1:]; s.res[j]=np.sqrt((((Yy[:,j]-B@c)*W[:,0])**2).sum()/(W**2).sum())
                for q,r in enumerate(R):
                    if r[4]==1: s.lin[r[3],:,j]=e[2*q:2*q+2]
            else: c=np.linalg.lstsq(A*W,Yy[:,j:j+1]*W,rcond=None)[0][:,0]; s.C[:,j]=c; s.res[j]=np.sqrt((((Yy[:,j]-A@c)*W[:,0])**2).sum()/(W**2).sum())
        s.sd=np.maximum(np.sqrt((s.C[1:]**2).sum(0)/2),1e-3)
    KEY=[IX[n] for n in ("bxR","bxL","bzR","bzL","axR","axL","azR","azL","kxR","kxL")]
    def move(s):
        for i in range(len(s.takes)):
            def f(p):
                e=0.0
                for r in s.rows(i,p): e+=((((basis(r[0],s.K)@s.C)[:,s.KEY]-r[1][:,s.KEY])/s.sd[s.KEY]*r[2][:,None])**2).mean()
                return e
            q=minimize(f,s.P[i],method="Nelder-Mead",options=dict(xatol=1e-5,fatol=1e-9,initial_simplex=[s.P[i],[s.P[i][0]+.01,s.P[i][1]],[s.P[i][0],s.P[i][1]*1.01]])); s.P[i]=list(q.x)
    def at(s,ph): return basis(np.atleast_1d(np.asarray(ph,float)),s.K)@s.C
def strikes(T,sd="R"):
    x=T.p(SD[sd]+"Foot")[:,0]-T.p("Hips")[:,0]; pk,_=find_peaks(x,distance=int(T.fps*.35),prominence=.12); return T.t[pk]
if __name__=="__main__":
    K=int(sys.argv[1]); T=[Take(n) for n in sys.argv[2:]]; P0=[]
    for t in T:
        a,b=strikes(t,"R"),strikes(t,"L"); d=np.concatenate([np.diff(a),np.diff(b)]); Tc=float(np.median(d)) if len(d) else 2*abs(a[0]-b[0]); P0.append([a[0] if len(a) else b[0]-Tc/2,Tc])
    F=Fold(T,K,P0); print("每条：右脚最前在第几秒、一圈几秒",[[round(q,3) for q in p] for p in F.P]); print("速",[round(float(F.lin[i,1,0]),3) for i in range(len(T))],"地斜",[round(float(F.lin[i,1,2]),4) for i in range(len(T))])
    for n in NAMES: print("%-6s 平均 %8.3f 幅 %7.3f 剩 %6.3f"%(n,F.C[0,IX[n]],np.ptp(F.at(np.linspace(0,1,200))[:,IX[n]]),F.res[IX[n]]),end="\n" if NAMES.index(n)%3==2 else " | ")
