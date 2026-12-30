import sys; from stance import *
H=Hero(); r=H.r; i=r.i; names=r.names; P=np.array(r.par)
for nm in ("慢拔","慢收"):
    Z_=np.load(OUT+"/%s.npz"%nm); J=json.load(open(OUT+"/%s.json"%nm)); h,R=Z_["head"],Z_["Rw"]; N=len(h); print("==",nm,N,J["held"])
    q=[]
    for n in range(len(names)):
        if P[n]<0 or names[n]=="root": continue
        L=np.einsum("fji,fjk->fik",R[:,P[n]],R[:,n]) if names[n]!="sword" else R[:,n]; D=np.einsum("fji,fjk->fik",L[:-1],L[1:]); a=np.degrees(np.arccos(np.clip((np.trace(D,axis1=1,axis2=2)-1)/2,-1,1))); d=np.abs(np.diff(a)); q.append((round(float(d.max()),1),round(float(a.max()),1),names[n],int(a.argmax()),int(d.argmax())))
    print("转速变化最急",sorted(q,reverse=True)[:6]); A=np.linalg.norm(np.diff(h,2,axis=0),axis=2)*100; print("加速度 厘米/格²",sorted([(round(float(A[:,k].max()),2),names[k],int(A[:,k].argmax())) for k in range(len(names)) if not names[k].startswith("skirt")],reverse=True)[:5])
    ang=lambda a,b,c:(lambda u,v:np.degrees(np.arccos(np.clip((u*v).sum(1)/np.linalg.norm(u,axis=1)/np.linalg.norm(v,axis=1),-1,1))))(b-a,c-b); el=ang(h[:,i["uarm_R"]],h[:,i["farm_R"]],h[:,i["hand_R"]]); print("右肘最弯 %.0f 第 %d 格"%(el.max(),el.argmax()))
    G,d=Z_["G"],Z_["d"]; Rh=np.array([R[f,i["hand_R"]]@r.rr[i["hand_R"]] for f in range(N)]); pc=h[:,i["hand_R"]]+np.einsum("fij,j->fi",Rh,np.array([-0.020,B.PALM,0])); er=np.linalg.norm(pc-G,axis=1)*100; g=J["held"][1][0]; on=np.arange(N)>=g if nm=="慢拔" else np.arange(N)<g; print("拿着时手离柄最多 %.2f 厘米；换手那格 %.2f %.2f"%(er[on].max(),er[g-1],er[g]))
    tip=G+d*r.blade_tip; print("刀尖最低 %.1f 第 %d 格，一格最多挪 %.1f 厘米"%(tip[:,2].min()*100,tip[:,2].argmin(),np.linalg.norm(np.diff(tip,axis=0),axis=1).max()*100))
    fo=h[:,i["hand_R"]]-h[:,i["farm_R"]]; fo/=np.linalg.norm(fo,axis=1)[:,None]; wr=np.degrees(np.arccos(np.clip((fo*Rh[:,:,1]).sum(1),-1,1))); print("手腕最弯 %.0f 第 %d 格"%(wr.max(),wr.argmax()))
    print("手离柄：",[(k,round(float(er[k]),2)) for k in (range(N-22,N,3) if nm=="慢拔" else range(0,22,3))])
