"""胯的高低、脚落多远：让踩着那条腿的膝盖一格一格跟真人一样弯。残差用膝盖度数，连离地后、落地前接得顺不顺也算进去。"""
import os
HERE=os.path.dirname(os.path.abspath(__file__)); REPO=os.environ.get("REPO",os.path.abspath(os.path.join(HERE,"..","..","..",".."))); ANIM=os.environ.get("ANIM",os.path.join(REPO,"tools/art/blender/anim")); OUT_=os.environ.setdefault("OUT","/tmp/mocap/out"); RAW=os.environ.get("RAW","/tmp/mocap/raw")
import sys; sys.dont_write_bytecode=True; sys.path[:0]=[ANIM,HERE]
import numpy as np, math, json, loco as LO
from scipy.optimize import least_squares
from human_gait import *
def human(o,n=40):
    T=[Take(q) for q in o["takes"]]; P0=[]
    for t in T: a,b=strikes(t,"R"),strikes(t,"L"); d=np.concatenate([np.diff(a),np.diff(b)]); Tc=float(np.median(d)); P0.append([a[0] if len(a) else b[0]-Tc/2,Tc])
    F=Fold(T,o["K"],P0); u=np.linspace(0,1,n); y=F.at(o["on"]+u*(o["off"]-o["on"])); k=np.stack([y[:,IX["k"+q+"R"]] for q in "xyz"],1); an=np.stack([y[:,IX["a"+q+"R"]] for q in "xyz"],1); sh=an-k; f=lambda v:np.degrees(np.arctan2(v[:,0],-v[:,2])); return u,f(k)-f(sh),f(k)
def fit(name,kt,duty,land0,w=None,cap=.9982,wz=1.0,wland=20.,z4=True,xs=False,quiet=False,o=None,hx=0.0):
    o=o or CFG[name]; u,K_,TH=human(o); tgt=kt(u,K_); m=LO.Man(); G=dict(getattr(LO,name.upper())); D=LO.HUMAN[name]; f=LO.spline([q[0] for q in G["heel"]],[q[1] for q in G["heel"]],*G["heel_v"]); C=G["cycle"]; KK=D["K"]; L1,L2=float(m.r.L["tR"]),float(m.r.L["sR"]); L=L1+L2; hz=np.array(D["pose"]["pel"][2]); hx_=np.array(D["pose"]["pel"][0]); ph=u*duty; bas=lambda q:np.array([[1.0]+[g(2*math.pi*x*k) for k in range(1,KK+1) for g in (math.cos,math.sin)] for x in q]); B_=bas(ph); P={k:np.array(v)@B_.T for k,v in D["pose"].items()}
    hp=np.array([LO.rz(P["rot"][0,j])@LO.ry(P["rot"][1,j])@LO.rx(P["rot"][2,j])@m.k.hipoff["R"] for j in range(len(u))]); pit=np.array([float(f(q)[0]) for q in u]); an=np.array([m.k.ankle_on("R",np.array([0.0,G["foot_y"]*LO.SIDE["R"]]),np.eye(3),G["toe_out"]*LO.SIDE["R"],p) for p in pit]); ix=[0,3,4]+([7,8] if z4 else []); jx=[3,4] if xs else []
    def go(v):
        zc=hz.copy(); zc[ix]=v[:len(ix)]; xc=hx_.copy(); xc[jx]=v[len(ix):len(ix)+len(jx)]; pel=np.stack([B_@xc+hx,P["pel"][1],B_@zc],1); H=pel+hp; A=an+np.stack([v[-1]-C*ph,0*ph,0*ph],1); D_=np.linalg.norm(A-H,axis=1); kn=180-np.degrees(np.arccos(np.clip((L1*L1+L2*L2-np.minimum(D_,cap*L)**2)/(2*L1*L2),-1,1))); return D_,kn,zc,xc
    def res(v): D_,kn,zc,xc=go(v); return np.concatenate([(kn-tgt)/6*(1 if w is None else w(u)),np.maximum(0,D_-cap*L)*300,(v[1:len(ix)]-hz[ix[1:]])*60*wz,(xc-hx_)[jx]*120 if jx else [],[(v[-1]-land0)*wland]])
    q=least_squares(res,np.concatenate([hz[ix],hx_[jx],[land0]]),diff_step=1e-4); D_,kn,zc,xc=go(q.x); t=np.arange(200)/200; zz=bas(t)@zc; acc=np.gradient(np.gradient(zz,1/200),1/200)/(G["ticks"]/60)**2/9.81
    if not quiet: print(name,"占地",duty,"落 %.3f"%q.x[-1],"z=%.4f,pz=(%.4f,%.4f,%.4f,%.4f)"%(zc[0],zc[3],zc[4],zc[7],zc[8]),"px2=(%.4f,%.4f)"%(xc[3],xc[4]),"起伏 %.1f cm 加速 %.2f…%.2f g 够不着 %.1f cm"%(np.ptp(zz)*100,acc.min(),acc.max(),max(0,(D_-cap*L).max())*100)); print("  真人膝"," ".join("%3.0f"%x for x in K_[::3])); print("  要的  "," ".join("%3.0f"%x for x in tgt[::3])); print("  现在  "," ".join("%3.0f"%x for x in kn[::3]))
    return q.x,zc,xc
if __name__=="__main__":
    LO.ROLL=float(sys.argv[1]) if len(sys.argv)>1 else 46.0; print("ROLL",LO.ROLL)
    kw=lambda u,k:np.clip(k*.80,4,None)
    for du in (.55,.535,.52): fit("walk",kw,du,.52)
    kr=lambda u,k:np.clip(k*.98,6,None)
    for du in (.31,.295,.28): fit("run",kr,du,.33,wland=6.)
