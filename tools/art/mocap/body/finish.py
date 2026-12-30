"""给四段动作的 json 补齐：骨头名单、刀收着时跟着 chest 的位置和朝向、每秒几格、出处。"""
import json, sys, os, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); HM=os.path.join(HERE,"..","reskin"); sys.path.insert(0,HM); import importlib; T=importlib.import_module("换模型")
O=os.environ.get("OUT","/tmp/mocap/out")+"/"; src=T.Skel.load(HM+"/骨架_母本.json"); ns=len(src.names); ch,sw=src.names.index("chest"),src.names.index("sword")
def world(D):
    n=len(D); L=D[:,:ns*7].reshape(n,ns,7).astype(float); W=np.zeros((n,ns,3)); G=np.zeros((n,ns,3,3)); b0=T.unit(src.base[:3,:3].T).T
    for j in src.order:
        m=src.par[j]; R=T.mat(L[:,j,3:]) if hasattr(T,"mat") else None
        if m<0: W[:,j]=(src.base[:3,:3]@L[:,j,:3,None])[...,0]+src.base[:3,3]; G[:,j]=b0@R
        else: W[:,j]=W[:,m]+(G[:,m]@L[:,j,:3,None])[...,0]*src.scale; G[:,j]=G[:,m]@R
    return W,G
def quat1(R): return [round(float(v),6) for v in T.quat(R[None])[0]]
D=np.fromfile(O+"m4.bin",np.float32).reshape(-1,ns*7+2); W,G=world(D[:3]); at=G[0,ch].T@(W[0,sw]-W[0,ch]); Rl=G[0,ch].T@G[0,sw]; stow=dict(bone="chest",at=[round(float(v),5) for v in at],quat=quat1(Rl)); print(stow)
for q in ("m4","loop_walk","loop_stand","loop_hold"):
    J=json.load(open(O+q+".json")); J.update(fps=60,bones=list(src.names),stow=stow,source="CMU mocap 104_35 113_21 81_01 81_18 (mocap.cs.cmu.edu)"); json.dump(J,open(O+q+".json","w",encoding="utf-8"),ensure_ascii=False); print(q,sorted(J))
