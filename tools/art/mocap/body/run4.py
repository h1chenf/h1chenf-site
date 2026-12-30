from mc4 import *; import pickle,time
def cam4(x,n0,nw):                                               # 镜头：站着不动，走起来跟着，匀的
    b=x.copy(); b[:n0]=x[n0]; b[n0+nw:]=x[n0+nw]; return [round(float(v),5) for v in G1(b,25,mode="nearest")]
if __name__=="__main__":
    t0=time.time(); H,T,sts,I,P=film(); r=H.r; i=r.i; x=np.array([s["c"]["pel"][0] for s in sts]); nw=Clip("104_35",0.7,8.95,(0.7,1.2),H.leg).n
    root=x.copy(); root[:100]=x[100]; root[100+nw:]=x[100+nw]; root-=root[0]; x-=x[0]                 # 人的根：站着一点不动，走起来跟着胯
    sj=sheath_json(H); con={sd:[[int(g["a0"]),int(g["b"])] for g in T["feet"][sd]["seg"]] for sd in "RL"}
    save(H,sts,"m4",dict(cam=cam4(x,100,nw),sheath=sj,held=P.held(),contact=con,grip_l=[]),root); pickle.dump(dict(D=P.D,S=P.S,grip=P.grip,rel=P.rel,TE=P.KD[-1][0],TR=P.KS[-1][0],nw=nw,P={sd:I['feet'][sd]['P'] for sd in 'RL'},c=[{k:v for k,v in s["c"].items()} for s in sts]),open(OUT+"/m4.pkl","wb")); print("拔",P.D,"收",P.S,"总",len(sts),"%.0f 秒"%(time.time()-t0))
