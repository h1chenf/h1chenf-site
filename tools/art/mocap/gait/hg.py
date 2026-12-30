"""真人走 / 跑一圈一圈的 → 主角步态要的那几条曲线。
  读几条同一个人、同样快慢的片子，认出每只脚什么时候落地，把所有圈（左右镜像后也算）叠在一圈里，用几个谐波拟合。"""
import sys, os, json, math
sys.dont_write_bytecode=True
import numpy as np
from scipy.ndimage import gaussian_filter1d as gf
from scipy.signal import find_peaks
HERE=os.path.dirname(os.path.abspath(__file__)); REPO=os.environ.get("REPO",os.path.abspath(os.path.join(HERE,"..","..","..",".."))); ANIM=os.environ.get("ANIM",os.path.join(REPO,"tools/art/blender/anim")); OUT_=os.environ.setdefault("OUT","/tmp/mocap/out"); RAW=os.environ.get("RAW","/tmp/mocap/raw")
sys.path[:0]=[ANIM,os.path.join(HERE,"..","body")]
from fkv import load
from body3 import rx,ry,rz,unit
C=np.array([[0,0,1],[1,0,0],[0,1,0]],float); SD=dict(R="Right",L="Left"); SG=dict(R=-1,L=1)
M=np.diag([1.0,-1.0,1.0])
def euz(R):
    b=-np.arcsin(np.clip(R[...,2,0],-1,1)); return np.degrees(np.stack([np.arctan2(R[...,1,0],R[...,0,0]),b,np.arctan2(R[...,2,1],R[...,2,2])],-1))
class Take:
    """一条片子：换到 x 前、y 左、z 上，米，按腿长缩到主角那么大。时间也按腿长缩（腿短的人走同样的步子快一点）。"""
    def __init__(s,name,t0=None,t1=None,leg=0.7708,d=RAW+"/",cut=1.2):
        b,P,R=load(d+name+".bvh"); s.name=name; s.ix=ix=b.idx; s.fps=fps=1/b.dt; n=len(P); a=int((t0 or 2/fps)*fps); c=int(t1*fps) if t1 else n
        al=np.mean([np.linalg.norm(P[0,ix[q+"Leg"]]-P[0,ix[q+"UpLeg"]])+np.linalg.norm(P[0,ix[q+"Foot"]]-P[0,ix[q+"Leg"]]) for q in SD.values()]); s.al=al; s.k=leg/al
        P,R=P[a:c],R[a:c]; h=gf(P[:,ix["Hips"]],fps*.1,axis=0); d_=h[-1]-h[0]; T=rz(-math.degrees(math.atan2(d_[0],d_[2])))@C
        W=np.einsum("ij,ftj->fti",T,P); O=np.einsum("ij,ftjk,lk->ftil",T,R,C); s.n=len(W)     # O：相对“张开胳膊站着”转了多少
        s.W=gf(W,cut,axis=0,mode="nearest")*s.k; U=gf(O,cut,axis=0,mode="nearest"); u,_,vt=np.linalg.svd(U); s.O=u@vt; s.t=np.arange(s.n)/fps
        b0,P0,R0=b,None,None
        # 站着（零姿势）时各关节在哪
        s.S={}; off=b.offset
        def zero(j): return (zero(b.parent[j]) if b.parent[j]>=0 else np.zeros(3))+(off[j] if b.parent[j]>=0 else 0)
        U_=0.0254/0.45
        for q,j in ix.items(): s.S[q]=C@zero(j)*U_*s.k
        s.v=(s.W[-1,ix["Hips"],0]-s.W[0,ix["Hips"],0])/(s.t[-1]-s.t[0])
    def p(s,q): return s.W[:,s.ix[q]]
    def o(s,q): return s.O[:,s.ix[q]]
if __name__=="__main__":
    for nm in sys.argv[1:]:
        T=Take(nm); print(nm,"腿",round(T.al,3),"k",round(T.k,3),"速(缩后)",round(T.v,3)); 
        for q in ("Hips","LeftUpLeg","LeftLeg","LeftFoot","LeftToeBase","LeftToeBase_End","Spine","Spine1","Neck","Neck1","Head","LeftShoulder","LeftArm","LeftForeArm","LeftHand"): print("  ",q,(T.S[q]-T.S["Hips"]).round(3))
        e=euz(T.o("Hips")); print("  胯 转/倾/歪 平均",e.mean(0).round(1),"幅",np.ptp(e,axis=0).round(1)); e=euz(np.einsum("fji,fjk->fik",T.o("Hips"),T.o("Spine1"))); print("  躯干 拧/弯/侧",e.mean(0).round(1),np.ptp(e,axis=0).round(1)); e=euz(T.o("Head")); print("  头",e.mean(0).round(1),np.ptp(e,axis=0).round(1)); e=euz(T.o("LeftFoot")); print("  左脚",e.mean(0).round(1),np.ptp(e,axis=0).round(1))
