"""一格一格量循环：膝、大腿、脚掌/脚尖/脚跟离地、滑动、加速度。 tick.py 名字 一圈几格"""
import os
HERE=os.path.dirname(os.path.abspath(__file__)); REPO=os.environ.get("REPO",os.path.abspath(os.path.join(HERE,"..","..","..",".."))); ANIM=os.environ.get("ANIM",os.path.join(REPO,"tools/art/blender/anim")); OUT_=os.environ.setdefault("OUT","/tmp/mocap/out"); RAW=os.environ.get("RAW","/tmp/mocap/raw")
import sys,numpy as np,math
sys.path.insert(0,ANIM); sys.dont_write_bytecode=True
import loco as LO
nm,n=sys.argv[1],int(sys.argv[2]); z=np.load(OUT_+"/%s.npz"%nm); N=[str(q) for q in z["names"]]; H,R=z["head"],z["Rw"]; i=N.index; m=LO.Man(); ge=m.k.geom["R"]
u=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True)
th,sh,ft=H[:,i("thigh_R")],H[:,i("shin_R")],H[:,i("foot_R")]; Rf=R[:,i("foot_R")]; Rt=R[:,i("toe_R")]; toe=H[:,i("toe_R")]
kn=np.degrees(np.arccos(np.clip((u(sh-th)*u(ft-sh)).sum(1),-1,1))); fl=np.degrees(np.arctan2((sh-th)[:,0],-(sh-th)[:,2])); ball=toe-np.einsum("fij,j->fi",Rt,[0,0,LO.TOE_Z]); tip=ball+np.einsum("fij,j->fi",Rt,[.0798,0,0]); heel=ft+np.einsum("fij,j->fi",Rf,ge["heel"]-ge["ank"]); hall=ft+np.einsum("fij,j->fi",Rf,-ge["ank"]); fp=np.degrees(np.arcsin(Rf[:,2,0])); tp=np.degrees(np.arcsin(np.clip(Rt[:,2,0],-1,1)))
print("格 相位 | 膝 Δ ΔΔ | 大腿 ΔΔ | 脚斜 趾斜 | 脚跟 脚掌 脚尖 离地cm | 脚尖x滑cm")
k2=np.gradient(np.gradient(kn)); f2=np.gradient(np.gradient(fl))
for t in range(0,n+1): print("%2d %.2f | %5.1f %5.1f %5.1f | %5.1f %5.1f | %5.0f %5.0f | %5.1f %5.1f %5.1f | %5.1f"%(t,t/n,kn[t],kn[min(t+1,len(kn)-1)]-kn[t],k2[t],fl[t],f2[t],fp[t],tp[t],heel[t,2]*100,ball[t,2]*100,tip[t,2]*100,(tip[min(t+1,len(tip)-1),0]-tip[t,0])*100))
