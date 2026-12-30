"""新旧各一条，一格一格对得上：旧的直接取用户电脑上那份总包里的格子，新的从 loco 现算。 duel.py 旧|新 走|跑 出名 [anim目录]"""
import sys,os,json,gzip; sys.dont_write_bytecode=True
import numpy as np
who,kind,nm=sys.argv[1:4]; HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.environ.setdefault("OUT","/tmp/mocap/out"); DATA=os.path.join(HERE,"..","data")
IDLE0,IDLE1=36,44
if who=="旧":
    P=os.environ["OLD"]+"/taper/hero/data/"; J=json.load(open(P+"moves.json")); L=json.load(open(P+"loco.json")); D=np.frombuffer(gzip.open(P+"poses.bin.gz").read(),np.float32).reshape(-1,219); st0=J["clips"]["loco_back"]["start"]; C={c[0]:c for c in L["clips"]}; adv=L["adv"]
    fr=[];x=[0.0];face=[];f=1
    def play(name,a=0,b=None):
        c=C[name]; b=c[2] if b is None else b
        for k in range(a,b): j=c[1]+(k%c[2] if c[3] else k); fr.append(D[st0+j]); face.append(f); x.append(x[-1]+f*adv[j])
    def flip():
        global f; f=-f
    if kind=="走":
        play("idle",0,IDLE0); play("起步走"); play("walk",27,53+27); play("走转0.52"); flip(); play("转后走右",1); play("walk",1,53+27); play("走停0.52"); play("idle",1,IDLE1)
    else:
        play("idle",0,20); play("起步跑"); play("run",19,36+32); play("跑转R"); flip(); play("跑转接跑R",1); play("run",3,36+14); play("跑转L"); flip(); play("跑转接跑L",1); play("run",21,36+int(os.environ.get("BR","27"))); play("刹R"); play("idle",1,IDLE1)
    A=np.array(fr); n=len(A)
    # 刀照游戏里那样，跟着胸口摆
    sys.path.insert(0,os.path.join(HERE,"..","reskin")); import importlib; T=importlib.import_module("换模型"); src=T.Skel.load(os.path.join(HERE,"..","reskin","骨架_母本.json")); ns=31; ch,sw=src.names.index("chest"),src.names.index("sword"); cq=J["carry"]
    Lc=A[:,:217].reshape(n,ns,7).astype(float); W=np.zeros((n,ns,3)); G=np.zeros((n,ns,3,3)); b0=T.unit(src.base[:3,:3].T).T
    def fk():
        for j in src.order:
            m=src.par[j]; R=T.mat(Lc[:,j,3:])
            if m<0: W[:,j]=(src.base[:3,:3]@Lc[:,j,:3,None])[...,0]+src.base[:3,3]; G[:,j]=b0@R
            else: W[:,j]=W[:,m]+(G[:,m]@Lc[:,j,:3,None])[...,0]*src.scale; G[:,j]=G[:,m]@R
    fk(); m=src.par[sw]; at=W[:,ch]+(G[:,ch]@np.array(cq[:3])[None,:,None])[...,0]; R=G[:,ch]@T.mat(np.array([cq[3:]]*n)); lp=np.einsum("nji,nj->ni",G[:,m],at-W[:,m])/src.scale; lr=np.einsum("nji,njk->nik",G[:,m],R); Lc[:,sw,:3]=lp; Lc[:,sw,3:]=T.quat(lr); A=np.concatenate([Lc.reshape(n,-1),A[:,217:]],1).astype(np.float32)
    ref=json.load(open(DATA+"/站定_背刀.json",encoding="utf-8")); X=x[:-1]; O=dict(fps=60,bones=ref["bones"],held=[[0,0]],loop=False)
    A.tofile(OUT+"/%s.bin"%nm)
else:
    sys.argv=[sys.argv[0],sys.argv[4]]; CHAIN=os.path.join(HERE,"chain.py"); exec(open(CHAIN,encoding="utf-8").read()); F=Film(); W=S.walk; R=S.run
    B_=lambda q:q if hasattr(q,'frames') else (q.build(),q)[1]
    def lp(Lp,a,b): F.add([Lp.frame((k%Lp.n)/Lp.n,0.0) for k in range(a,b)],[Lp.C*(k-a)/Lp.n for k in range(a,b)],Lp.C*(b-a)/Lp.n)
    if kind=="走":
        F.idle(S.idle,0,IDLE0); a=B_(S.start_walk()); F.seq(a,upto=22); lp(W,27,53+27); a=S.turn_walk(0.52); F.seq(a,flip=True); b=S.turned_walk(a.sg); F.seq(b); lp(W,int(round((b.pb%1.0)*53)),53+27); c=B_(S.stop_walk(0.52)); F.seq(c); F.idle(S.idle,0,IDLE1-1)
    else:
        F.idle(S.idle,0,21); a=B_(S.start_run()); F.seq(a); lp(R,19,36+32); a=S.pivot_run(32); F.seq(a,flip=True); b=S.turned_run2("R"); F.seq(b); lp(R,int(round((b.pb%1.0)*36)),36+14); a=S.pivot_run(14); F.seq(a,flip=True); b=S.turned_run2("L"); F.seq(b); lp(R,int(round((b.pb%1.0)*36)),36+int(os.environ.get("BR","27"))); c=B_(S.brake("R")); F.seq(c); F.idle(S.idle,0,IDLE1-1)
    F.save(nm); O=json.load(open(OUT+"/%s.json"%nm)); X=O["x"]; face=O["face"]
X=list(map(float,X)); cam=np.convolve(np.pad(X,14,mode="edge"),np.ones(29)/29,mode="valid"); O.update(x=X,cam=[float(v) for v in cam],face=face); json.dump(O,open(OUT+"/%s.json"%nm,"w")); print(nm,len(X),"格，走到",round(X[-1],3),"换向在",[k for k in range(1,len(face)) if face[k]!=face[k-1]])
