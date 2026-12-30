"""查一整条：脚滑、穿地、关节跳、刀和手 / 刀和背对得上没有。chk4.py 名字"""
import sys
from mc4 import *; import pickle
nm=sys.argv[1] if len(sys.argv)>1 else "m4"
H=Hero(); r=H.r; i=r.i; Z_=np.load(OUT+"/%s.npz"%nm); h,R=Z_["head"],Z_["Rw"]; J=json.load(open(OUT+"/%s.json"%nm)); N=len(h); names=r.names
bad=[]; K=pickle.load(open(OUT+'/%s.pkl'%nm,'rb'))
def say(ok,t): print("过 " if ok else "不过",t); (None if ok else bad.append(t))
# 脚
low=[]; 
for sd in "RL":
    g=H.geom[sd]; f=i["foot_"+sd]; ank=h[:,f]; Rf=R[:,f]; toe=h[:,i["toe_"+sd]]; ball=ank+np.einsum("fij,j->fi",Rf,-g["ank"]); heel=ball+np.einsum("fij,j->fi",Rf,g["heel"]); tip=toe+np.einsum("fij,j->fi",R[:,i["toe_"+sd]],g["toe"]-Z*TO.TOE_Z); low.append(np.minimum(np.minimum(heel[:,2],ball[:,2]),tip[:,2])); w=0
    PP=K["P"][sd]
    for a,b in J["contact"][sd]:
        f_=np.arange(a,b+1); 
        for m,q in ((PP[f_]>0.3,heel),(PP[f_]<=0.3,ball if False else toe)):
            L=f_[m]
            if len(L)>2: w=max(w,np.linalg.norm(q[L,:2]-q[L,:2].mean(0),axis=1).max())
    say(w<0.006,"%s 踩住的脚最多滑 %.2f 厘米"%(sd,w*100))
low=np.min(low,0); say(low.min()>-0.004,"脚最低 %.2f 厘米（第 %d 格）"%(low.min()*100,low.argmin()))
# 膝、肘
def ang(a,b,c): u,v=b-a,c-b; return np.degrees(np.arccos(np.clip((u*v).sum(1)/np.linalg.norm(u,axis=1)/np.linalg.norm(v,axis=1),-1,1)))
for nm_,(a,b,c),lim in (("膝",("thigh_","shin_","foot_"),3.0),("肘",("uarm_","farm_","hand_"),3.0)):
    for sd in "RL": k=ang(h[:,i[a+sd]],h[:,i[b+sd]],h[:,i[c+sd]]); d2=np.abs(np.diff(k,2)); q=np.argsort(-d2)[:3]; say(d2.max()<lim,"%s%s 变化最急 %.1f 度/格²（第 %s 格）最弯 %.0f"%(nm_,sd,d2.max(),q+1,k.max()))
# 关节位置的加速度（减掉脚下那点颠）
A=np.linalg.norm(np.diff(h,2,axis=0),axis=2)*100; 
for n in ("hips","chest","head","shoulder_R","uarm_R","farm_R","hand_R","farm_L","hand_L","foot_R","foot_L","sword"): q=A[:,i[n]]; print("   %s 最急 %.2f 厘米/格²（第 %d 格）"%(n,q.max(),q.argmax()+1))
# 骨头一格转多少、转得急不急
P=np.array(r.par); 
for n in range(len(names)):
    if names[n] in ("root",) or P[n]<0: continue
    L=np.einsum("fji,fjk->fik",R[:,P[n]],R[:,n]) if names[n]!="sword" else R[:,n]; D=np.einsum("fji,fjk->fik",L[:-1],L[1:]); a=np.degrees(np.arccos(np.clip((np.trace(D,axis1=1,axis2=2)-1)/2,-1,1))); d=np.abs(np.diff(a)); lim=9 if not names[n].startswith(("skirt","sword")) else 20
    if a.max()>lim or d.max()>2.6: say(a.max()<=lim and d.max()<=4.0,"%s 一格转 %.1f 度（第 %d 格），转速变化 %.1f（第 %d 格）"%(names[n],a.max(),a.argmax(),d.max(),d.argmax()+1))
# 刀
held=J["held"]; G,d,sR=Z_["G"],Z_["d"],Z_["sword_R"]; hf=np.zeros(N,int)
for a,k in held: hf[a:]=k
Rc,hc=R[:,i["chest"]],h[:,i["chest"]]; gl=np.einsum("fji,fj->fi",Rc,G+d*r.blade_from-hc); q=np.where(hf==0)[0]; _,M_,d_,e_=SHEATH["back"]; w_=M_-r.rh[i["chest"]]-gl[q]; al=w_@unit(d_)      # 护手底下那一点该在哪：位置照胸口，要拔的时候顺着刀往柄那头蹿
say(np.linalg.norm(w_-al[:,None]*unit(d_),axis=1).max()<1e-3 and al.min()>-1e-3 and al.max()<SLIDE+1e-3,"背着时刀离它那条线 %.2f 厘米，蹿了 %.1f 到 %.1f 厘米"%(np.linalg.norm(w_-al[:,None]*unit(d_),axis=1).max()*100,al.min()*100,al.max()*100))
Rh=np.array([R[f,i["hand_R"]]@r.rr[i["hand_R"]] for f in range(N)]); pc=h[:,i["hand_R"]]+np.einsum("fij,j->fi",Rh,np.array([-0.020,B.PALM,0])); er=np.linalg.norm(pc-G,axis=1)*100; q=np.where(hf==1)[0]
say(er[q].max()<0.5,"拿着时拳心离刀柄 %.2f 厘米（第 %d 格）"%(er[q].max(),q[er[q].argmax()]))
for a,k in held[1:]: say(max(er[a-1],er[a])<1.0,"换手第 %d 格：手差 %.2f、%.2f 厘米；刀一格挪 %.2f 厘米、转 %.2f 度"%(a,er[a-1],er[a],np.linalg.norm(G[a]-G[a-1])*100,math.degrees(math.acos(min(1,d[a]@d[a-1])))))
tip=G+d*r.blade_tip; say(tip[:,2].min()>0.03,"刀尖最低 %.1f 厘米（第 %d 格）"%(tip[:,2].min()*100,tip[:,2].argmin())); v=np.linalg.norm(np.diff(tip,axis=0),axis=1)*60; print("   刀尖最快 %.1f 米/秒（第 %d 格）"%(v.max(),v.argmax()))
# 手腕弯多少
fo=h[:,i["hand_R"]]-h[:,i["farm_R"]]; fo/=np.linalg.norm(fo,axis=1)[:,None]; wr=np.degrees(np.arccos(np.clip((fo*Rh[:,:,1]).sum(1),-1,1))); q=np.where(hf==1)[0]; say(wr.max()<75,"右手腕最弯 %.0f 度（第 %d 格）"%(wr.max(),wr.argmax()))
el=ang(h[:,i["uarm_R"]],h[:,i["farm_R"]],h[:,i["hand_R"]]); say(el.max()<158,"右肘最弯 %.0f 度（第 %d 格）；刚握住 %.0f，提起来 %.0f"%(el.max(),el.argmax(),el[held[1][0]],el[held[1][0]+16]))
# 刀穿不穿身子：刀身上取点，离头、脖子、躯干、左胳膊、腿多远
def seg(p,a,b): ab=b-a; t=np.clip(((p-a)*ab).sum(-1)/(ab*ab).sum(-1),0,1); return np.linalg.norm(p-(a+ab*t[...,None]),axis=-1)
u=np.linspace(-0.2,r.blade_tip,28); pt=G[:,None]+d[:,None]*u[None,:,None]; hd=h[:,i["head"]]+R[:,i["head"]]@np.array([0.01,0,0.09])
for n,a,b,rad in (("头",hd,hd+1e-3,0.105),("脖子",h[:,i["neck"]],h[:,i["head"]],0.055),("躯干",h[:,i["hips"]],h[:,i["neck"]],0.10),("左上臂",h[:,i["uarm_L"]],h[:,i["farm_L"]],0.05),("左小臂",h[:,i["farm_L"]],h[:,i["hand_L"]],0.04),("右大腿",h[:,i["thigh_R"]],h[:,i["shin_R"]],0.08),("右小腿",h[:,i["shin_R"]],h[:,i["foot_R"]],0.055),("左大腿",h[:,i["thigh_L"]],h[:,i["shin_L"]],0.08)):
    D=seg(pt,a[:,None],b[:,None])-rad; q=np.where(hf==1)[0]; m=D[q].min(1); say(m.min()>-0.01,"刀离%s最近 %.1f 厘米（第 %d 格）"%(n,m.min()*100,q[m.argmin()]))
for n,a,b in (("右小臂离头",h[:,i["farm_R"]],h[:,i["hand_R"]]),("右上臂离头",h[:,i["uarm_R"]],h[:,i["farm_R"]])): D=seg(hd,a,b)-0.105-0.04; say(D.min()>-0.015,"%s %.1f 厘米（第 %d 格）"%(n,D.min()*100,D.argmin()))
say(np.isfinite(h).all() and np.isfinite(R).all(),"没有坏数"); print("不过的：",len(bad)); [print("  ",b) for b in bad]
