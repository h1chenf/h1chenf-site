"""能一直循环的三段：背着刀站、背着刀慢慢走、拿着刀站。loops.py 站|走|拿刀站"""
from mc4 import *
def tile(H,o,a,P,cyc=4,L=36):
    """真人那条里从第 a 格起的一整步（两脚各一次，P 格），首尾揉平，连着放 cyc 遍。"""
    cl=Clip("104_35",0.7,8.95,(0.7,1.2),H.leg); T=track(cl,H,o); t=np.arange(P); s=sm((t-(P-L)+1)/L); st=float(np.mean(T["pel"][a-L+P:a+P,0]-T["pel"][a-L:a,0])); N=P*cyc; k=np.arange(N)//P; go=np.zeros((N,3)); go[:,0]=k*st
    def per(X,shift=None):
        A_=X[a:a+P].copy(); Bk=X[a-L:a].copy(); 
        if shift is not None: Bk=Bk+np.array([st,0,0])
        w=s[P-L:].reshape(-1,*[1]*(X.ndim-1)); A_[P-L:]=A_[P-L:]*(1-w)+Bk*w; return A_
    def rot(X): A_=X[a:a+P].copy(); A_[P-L:]=np.array([B.slerp_m(p,q,float(w)) for p,q,w in zip(A_[P-L:],X[a-L:a],s[P-L:])]); return A_
    Q=dict(T,n=N); Q["pel"]=np.tile(per(T["pel"],1),(cyc,1))+go; Q["Rh"]=np.tile(rot(T["Rh"]),(cyc,1,1))
    for q in ("tor","hy","hp","kneeR","kneeL"): Q[q]=np.tile(per(T[q]),(cyc,)+(1,)*(T[q].ndim-1))
    for q in ("armR","armL"): Q[q]=[(lambda V:V/np.linalg.norm(V,axis=1)[:,None])(np.tile(per(X),(cyc,1))) for X in T[q]]
    Q["feet"]={}
    for sd,F in T["feet"].items():
        g0=[g for g in F["seg"] if a<=g["a0"]<a+P][0]; g=F["gnd"]; G=dict(path=np.tile(per(F["path"],1),(cyc,1))+go,P=np.tile(per(F["P"]),cyc),Yw=np.tile(per(F["Yw"]),cyc),gnd=np.zeros(N,bool),seg=[]); G["tgt"]=G["path"].copy()
        for c in range(-1,cyc+1):                                # 踩着的那几段：每一遍往前挪一整步
            p,q=g0["a0"]-a+c*P,g0["b"]-a+c*P; u=np.arange(max(0,p),min(N-1,q)+1)
            if len(u): G["gnd"][u]=True; G["tgt"][u]=np.array([g0["at"][0]+c*st,g0["at"][1],0]); G["Yw"][u]=g0["yaw"]; G["seg"].append(dict(g0,a0=int(u[0]),b=int(u[-1]),at=g0["at"]+np.array([c*st,0])))
        # 踩着的时候脚跟抬多少照这一段自己的，别被揉平搅了
        Q["feet"][sd]=G
    Q["st"]=st; return Q
def cut(H,sts,name,a,P,extra,home=None):                         # 人的根：站着不动；走着一格一格匀着往前，胯的一快一慢留在姿势里
    q=sts[a:a+P]; go=np.arange(P)*extra.get("step",0)/P; x=np.array([s["c"]["pel"][0] for s in q]); save(H,q,name,dict(extra,cam=[round(float(v),5) for v in go]),go+(0 if home is None else float(np.mean(x-go))-home))
if __name__=="__main__":
    k=sys.argv[1]; H=Hero(); o=dict(OPT,**OPT4); sj=sheath_json(H); r=H.r; far=10**6
    if k=="走":
        cl=Clip("104_35",0.7,8.95,(0.7,1.2),H.leg); T=track(cl,H,o); gR,gL=T["feet"]["R"]["gnd"],T["feet"]["L"]["gnd"]; on=[g["a0"] for g in T["feet"]["R"]["seg"]]; print("右脚落地",on,"左",[g["a0"] for g in T["feet"]["L"]["seg"]],"两脚都踩着",[int(f) for f in np.where(gR&gL)[0] if 60<f<400])
        a=[p for p in on if 130<p<200][0]+1; P=[p for p in on if p>a][0]+1-a; print("从",a,"起，一整步",P,"格"); Q=tile(H,o,a,P); N=Q["n"]; pl=Plan(H,o,N,far,far); pl.dirs=Q["armR"]; o["hook"]=pl.hook; sts,I=solve(Q,H,o); c=2*P
        e=np.linalg.norm(sts[c]["head"]-(sts[c+P]["head"]-np.array([Q["st"],0,0])),axis=1)*100; e[r.i["root"]]=0; print("接头差 %.2f 厘米"%e.max(),r.names[e.argmax()]); con={sd:[[max(0,int(g["a0"])-c),min(P-1,int(g["b"])-c)] for g in Q["feet"][sd]["seg"] if g["b"]>=c and g["a0"]<c+P] for sd in "RL"}; cut(H,sts,"loop_walk",c,P,dict(sheath=sj,held=[[0,0]],contact=con,grip_l=[],loop=True,step=round(Q["st"],5),speed=round(Q["st"]/P*60,3)),float(T["pel"][0,0]))
        print("一秒走 %.2f 米"%(Q["st"]/P*60),con)
    else:
        T=track(Clip("104_35",0.7,8.95,(0.7,1.2),H.leg),H,o); sw=Sway(Clip("113_21",1.5,9.5,(1.5,9.5),H.leg,walk=False)); m=sw.n-90; n0=3*m+60; T=hold(T,sw,n0,0); T["n"]=n0
        for q in ("pel","Rh","tor","hy","hp","kneeR","kneeL","w"): T[q]=T[q][m-200:2*m+60]
        for q in ("armR","armL"): T[q]=[X[m-200:2*m+60] for X in T[q]]
        T["n"]=N=len(T["pel"])
        for sd in "RL": F=T["feet"][sd]; T["feet"][sd]=dict({q:F[q][m-200:2*m+60] for q in ("tgt","P","Yw","gnd","path")},seg=[dict(F["seg"][0],a0=0,b=N-1)])
        if k=="拿刀站":
            hu,hf=[unit(np.array([math.sin(math.radians(a_)),-.07,-math.cos(math.radians(a_))])) for a_ in (HOLDU,HOLDF)]; T["armR"]=[np.tile(hu,(N,1)),np.tile(hf,(N,1))]; pl=Plan(H,o,N,-10000,far)
        else: pl=Plan(H,o,N,far,far)
        pl.dirs=T["armR"]; o["hook"]=pl.hook; sts,I=solve(T,H,o); c=200; e=np.linalg.norm(sts[c]["head"]-sts[c+m]["head"],axis=1)*100; print(k,"一圈",m,"格，接头差 %.2f 厘米"%e.max(),r.names[e.argmax()]); cut(H,sts,"loop_hold" if k=="拿刀站" else "loop_stand",c,m,dict(sheath=sj,held=[[0,1 if k=="拿刀站" else 0]],contact=dict(R=[[0,m-1]],L=[[0,m-1]]),grip_l=[],loop=True,step=0.0))
