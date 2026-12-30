"""CMU 走路 → 主角（31 根骨头，带脚趾，右手握刀）。一整条拍下来的，不剪不拼。
  T = track(cl, H, o)     真人那一条变成主角的几条线：胯、脊柱、头、胳膊、两脚踩在哪
  T = hold(T, sway, ...)  前后多站一会儿：站着时身子的晃动取自另一条“站着不动”的真人
  sts, I = solve(T, H, o) 一格一格解出全身
 脚只认真人“什么时候落、什么时候抬、抬多高”，踩住的脚钉死在地上；刀照游戏里现在站着那样垂在身前。"""
import sys, os, math, json
sys.dont_write_bytecode=True
for v in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS"): os.environ.setdefault(v,"1")
HERE=os.path.dirname(os.path.abspath(__file__)); REPO=os.environ.get("REPO",os.path.abspath(os.path.join(HERE,"..","..","..",".."))); OUT=os.environ.get("OUT","/tmp/mocap/out"); RAW=os.environ.get("RAW","/tmp/mocap/raw")   # 仓库、写到哪、真人原片在哪
sys.path[:0]=[HERE,os.path.join(REPO,"tools/art/blender/anim"),os.path.join(HERE,"..","engine")]
import numpy as np
from scipy.ndimage import gaussian_filter1d as G1, maximum_filter1d
from fkv import load
import body3 as B, toes as TO
from body3 import X,Y,Z,unit,rx,ry,rz
C=np.array([[0,0,1],[1,0,0],[0,1,0]],float)
SD=dict(R="Right",L="Left"); SG=dict(R=-1,L=1)
sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
def ortho(R): u,_,vt=np.linalg.svd(R); return u@vt
def euz(R):
    """R = Rz(拧) Ry(前弯) Rx(侧弯) → 度"""
    b=-np.arcsin(np.clip(R[:,2,0],-1,1)); return np.degrees(np.stack([np.arctan2(R[:,1,0],R[:,0,0]),b,np.arctan2(R[:,2,1],R[:,2,2])],1))
class Clip:
    """真人那一条，换到主角坐标（x 前 y 左 z 上，米，按腿长缩放），60 格一秒。walk=False：不走路的，按人面朝哪转正。"""
    def __init__(s,name,t0,t1,stand,leg,rate=1.0,walk=True):
        b,P,R=load("%s/%s.bvh"%(RAW,name)); s.name=name; s.ix=ix=b.idx; fps=1/b.dt
        h=P[:,ix["Hips"]]; a,c=[int(q*fps) for q in stand]
        d=h[int(t1*fps)-1]-h[int(t0*fps)] if walk else R[a:c,ix["Hips"]].mean(0)@np.array([0,0,1.0])
        T=rz(-math.degrees(math.atan2(d[0],d[2])))@C
        al=np.mean([np.linalg.norm(P[0,ix[q+"Leg"]]-P[0,ix[q+"UpLeg"]])+np.linalg.norm(P[0,ix[q+"Foot"]]-P[0,ix[q+"Leg"]]) for q in SD.values()]); s.k=leg/al
        W=np.einsum("ij,ftj->fti",T,P); O=np.einsum("ij,ftjk,lk->ftil",T,R,T)
        s.ref=ref=ortho(O[a:c].mean(0)); s.std=W[a:c].mean(0)
        t=np.arange(t0*fps,t1*fps,fps/60*rate); i0=np.minimum(np.floor(t).astype(int),len(W)-1); f=(t-i0)[:,None,None]
        W=G1(W,1.5,axis=0); W=W[i0]*(1-f)+W[np.minimum(i0+1,len(W)-1)]*f; s.n=len(t)
        s.D=ortho(G1(np.einsum("ftij,tkj->ftik",O[i0],ref),1.0,axis=0))      # 相对站着转了多少
        o=s.std[ix["Hips"]].copy(); o[2]=min(s.std[ix["LeftToeBase"],2],s.std[ix["RightToeBase"],2])
        s.P=(W-o)*s.k; s.S=(s.std-o)*s.k
    def p(s,n): return s.P[:,s.ix[n]]
    def d(s,n): return s.D[:,s.ix[n]]
class Hero:
    def __init__(s): s.r=TO.ToeRig(); s.b=TO.ToeBody(s.r); s.geom=s.r.geom; s.leg=float(s.r.L["tR"]+s.r.L["sR"])
OPT=dict(soft0=0.985, dropw=(15,5.0), pullw=(4.0,6.0), hermite=1.0, upright=(-1.8,-0.8), stride=0.94,               # 步子收一点：主角脚踝高、腿往前够得没真人远
    pelx=0.0, stagger0=(0.08,-0.06), stagger1=(0.08,-0.06),   # 站着时右脚在前、左脚在后，侧面才看得见两条腿
    toe_out=7.0, heelstrike=0.8, straight=0.9965, soft=0.965, heel_more=14.0, clear=0.012, standup=0.0, straight0=0.9965, toe_max=52.0, toe_up=22.0,
    lean=0.0, look=0.35, lookyaw=0.05, chin=16.0, neck=-22.0, pelvis=3.0, clav=-0.015,      # 站直（用户：不许罗锅）：骨盆立着、胸口打开、脖子往后收 22 度、下巴跟着放平、肩往后 1.5 厘米
    armR=dict(swing=0.55,out=4.0,fwd=0.0,bend=0.0), armL=dict(swing=0.85,out=3.0,fwd=0.0,bend=0.0), fistL=0.8, palmL=40.0, fistR=0.8, palmR=40.0, sheath=None,        # 左手：掌心朝后内、松松地握着，侧面看才是一团，不是五根叉开的指头
    th=-46.0, out=2.0, follow=0.35, lag=3, tip=0.05)
# 刀鞘挂哪儿：跟着哪根骨头、鞘口在哪、往哪斜（刀尖那头）、刃朝哪。都是主角站直（静止姿势）时的位置，米，x 前 y 左 z 上。
# 左腰的数是角色设计师 12-30 12:46Z 给的准话：鞘口从胯往前 11.5、往左 16.5、往上 13 厘米，斜 60 度，尾巴往外撇，刃朝前朝下
SHEATH=dict(waist=("hips",np.array([0.007+0.115,0.165,0.906+0.130]),unit(np.array([-0.481,0.138,-0.866])),unit(np.array([0.866,0.0,-0.481]))),
            back=None)
# 刀背在背上哪儿、要拔的时候往上蹿多少，三个岗位只认一份：刀背在哪.json（环境变量 STOW 指别的那份，用来试）。从肩胛斜到胯后头，柄不过肩：再高，侧面看柄就跟头连成一条，像辫子（用户 12-30）。
# 位置跟 chest，朝向照 spine，跑起来刀尖才不甩。slide：手从肩上够不着平时那个位置，刀顺着自己往上蹿一截；插回去松了手再滑下来
STOW=json.load(open(os.environ.get("STOW") or os.path.join(HERE,"..","sling","刀背在哪.json"),encoding="utf-8")); SHEATH["back"]=("chest",np.array(STOW["mouth"],float),unit(np.array(STOW["d"],float)),unit(np.array(STOW["e"],float))); SLIDE=float(STOW["slide"]["draw"])
def plants(cl,sd,vmax=0.30,zmax=0.020):
    """这只脚哪几段踩着地：脚掌根又慢又低。"""
    q=SD[sd]+"ToeBase"; b=cl.p(q); v=np.linalg.norm(np.gradient(G1(b,2,axis=0),axis=0)[:,:2],axis=1)*60; up=lambda k:cl.p(k)[:,2]-cl.S[cl.ix[k],2]
    z=np.minimum(np.minimum(up(SD[sd]+"Foot"),up(q)),up(q+"_End")+0.025); on=(v<vmax)&(z<zmax); out=[]; i=0
    while i<len(on):
        if not on[i]: i+=1; continue
        j=i
        while j+1<len(on) and on[j+1]: j+=1
        if out and i-out[-1][1]<5: out[-1][1]=j
        elif j-i>5: out.append([i,j])
        i=j+1
    return out
def track(cl,H,o):
    r,ix,i,n=H.r,cl.ix,H.r.i,cl.n
    mid=(cl.p("LeftUpLeg")+cl.p("RightUpLeg"))/2; mid0=(cl.S[ix["LeftUpLeg"]]+cl.S[ix["RightUpLeg"]])/2
    Rh=np.einsum("fij,jk->fik",cl.d("Hips"),ry(o["lean"])); rest=(r.rh[i["thigh_R"]]+r.rh[i["thigh_L"]])/2; off=np.einsum("fij,j->fi",Rh,r.rh[i["hips"]]-rest)
    pel=mid+off; pel[:,2]=rest[2]+(mid[:,2]-mid0[2])+off[:,2]; pel[:,0]=mid[:,0]*o["stride"]+off[:,0]
    # 动捕骨架站着时脚踝比髋靠后得多（骨架的毛病），照主角站直的样子挪正
    dx=np.mean([(r.rh[i["thigh_"+a]]-r.rh[i["foot_"+a]])[0]-(cl.S[ix[q+"UpLeg"]]-cl.S[ix[q+"Foot"]])[0] for a,q in SD.items()]); pel[:,0]+=dx+o["pelx"]
    T=dict(n=n,pel=pel,Rh=Rh,feet={},dx=dx)
    for sd in "RL":
        S=SD[sd]; F=cl.d(S+"Foot")[:,:,0]; pitch=np.degrees(np.arcsin(np.clip(F[:,2],-1,1))); yaw=np.degrees(np.unwrap(np.arctan2(F[:,1],F[:,0])))
        ball=cl.p(S+"ToeBase").copy(); ball[:,2]-=cl.S[ix[S+"ToeBase"],2]; ball[:,0]*=o["stride"]; ankz=cl.p(S+"Foot")[:,2]
        hl=cl.p(S+"Foot")+np.einsum("fij,j->fi",cl.d(S+"Foot"),np.array([-0.05,0,-0.075])); hv=np.linalg.norm(np.gradient(hl[:,:2],axis=0),axis=1)*60; seg=[]
        for a,b in plants(cl,sd):
            q=slice(a+2,max(a+3,b-1)); g=dict(a=a,b=b,at=np.median(ball[q],0)[:2],yaw=float(np.median(yaw[q])))
            while a>0 and pitch[a-1]>1.5 and g["a"]-a<10 and hv[a-1]<0.45: a-=1     # 脚跟先碰地、已经停住的那几格
            g["a0"]=a; seg.append(g)
        for q,st in ((0,o["stagger0"]),(-1,o["stagger1"])): seg[q]["at"]=seg[q]["at"]+np.array([st["RL".index(sd)],0])
        if o.get("same"): seg[-1]["at"]=np.array([seg[-1]["at"][0],seg[0]["at"][1]]); seg[-1]["yaw"]=seg[0]["yaw"]             # 停下时两脚的宽窄、朝向跟起步前一样，站着的循环前后都接得上
        tgt=ball.copy(); Yw=yaw.copy(); gnd=np.zeros(n,bool); path=cl.p(S+"Foot").copy(); path[:,0]*=o["stride"]
        for g in seg: q=slice(g["a0"],g["b"]+1); tgt[q,:2]=g["at"]; tgt[q,2]=0; Yw[q]=g["yaw"]; gnd[q]=True
        for k in range(len(seg)+1):                              # 迈步时脚朝哪：两头对上踩着的朝向
            lo=seg[k-1]["b"]+1 if k else 0; hi=seg[k]["a0"]-1 if k<len(seg) else n-1
            if hi<lo: continue
            e=lambda f:Yw[f]-yaw[f]; dl=e(lo-1) if k else e(hi+1); dh=e(hi+1) if k<len(seg) else dl; u=sm((np.arange(lo,hi+1)-lo)/max(1,hi-lo)); Yw[lo:hi+1]=yaw[lo:hi+1]+dl*(1-u)+dh*u
        P=np.where(gnd,np.sign(pitch)*np.maximum(0,np.abs(pitch)-2.0),pitch); P=G1(P,0.8); P=np.where(P>0,P*o["heelstrike"],P)
        T["feet"][sd]=dict(seg=seg,tgt=tgt,P=P,Yw=Yw,gnd=gnd,path=path)
    T["tor"]=euz(ortho(np.einsum("fji,fjk->fik",cl.d("Hips"),cl.d("Spine1"))))
    hd=cl.d("Head"); T["hy"]=np.degrees(np.unwrap(np.arctan2(hd[:,1,0],hd[:,0,0]))); T["hp"]=-np.degrees(np.arcsin(np.clip(hd[:,2,0],-1,1)))
    # 胳膊：上臂、小臂指哪，相对胸口（长度用主角自己的）
    Rc=np.array([chest(T["Rh"][f],T["tor"][f])[1] for f in range(n)])
    for sd in "RL":
        S,k=SD[sd],o["arm"+sd]; a,e,w=cl.p(S+"Arm"),cl.p(S+"ForeArm"),cl.p(S+"Hand"); L=[]
        for j,q in enumerate((e-a,w-e)):
            q=np.einsum("fji,fj->fi",Rc,q/np.linalg.norm(q,axis=1)[:,None]); m=np.median(q,0); q=m+(q-m)*k["swing"]
            q=q@(rx(k["out"]*SG[sd])@ry(-k["fwd"]-(k["bend"] if j else 0))).T; L.append(q/np.linalg.norm(q,axis=1)[:,None])
        if k.get("flex"):
            u,f_=L; be=np.degrees(np.arccos(np.clip((u*f_).sum(1),-1,1))); mid_,gain,lo=k["flex"]; q=mid_+(be-np.median(be))*gain; q=lo+np.log1p(np.exp((q-lo)/2.0))*2.0; ax=np.cross(u,f_); ax=G1(ax/np.linalg.norm(ax,axis=1)[:,None],2,axis=0); L[1]=np.array([B.rot(unit(a),b)@v for a,b,v in zip(ax,q,u)])
        T["arm"+sd]=L
    for sd in "RL": T["knee"+sd]=cl.p(SD[sd]+"Leg")-cl.p(SD[sd]+"UpLeg")
    straighten(T,H,o); return T
def lean_of(T,H):
    r,i=H.r,H.r.i; q=[]
    for f in range(T["n"]):
        Rs,Rc=chest(T["Rh"][f],T["tor"][f]); v=T["Rh"][f]@(r.rh[i["spine"]]-r.rh[i["hips"]])+Rs@(r.rh[i["chest"]]-r.rh[i["spine"]])+Rc@(r.rh[i["neck"]]-r.rh[i["chest"]]); q.append(math.degrees(math.atan2(v[0],v[2])))
    return np.array(q)
def straighten(T,H,o):
    """身子前后倒多少：一步一步的起伏照真人，慢慢漂的那部分换成站着 upright[0] 度、走着 upright[1] 度。"""
    if o["upright"] is None: return
    T["Rh"]=np.array([R@ry(o["pelvis"]) for R in T["Rh"]]); T["tor"][:,1]-=o["pelvis"]
    v=np.clip(np.gradient(G1(T["pel"][:,0],8))*60/0.6,0,1)
    for _ in range(3):
        q=lean_of(T,H); want=o["upright"][0]+(o["upright"][1]-o["upright"][0])*G1(v,15); e=want-G1(q,30,mode="nearest")
        T["tor"][:,1]+=e*0.6; T["Rh"]=np.array([ry(g*0.4)@R for g,R in zip(e,T["Rh"])])
def chest(Rh,tor):
    t,b,s=tor; Rs=Rh@rz(t*.4)@ry(b*.45)@rx(s*.45); return Rs,Rs@rz(t*.6)@ry(b*.55)@rx(s*.55)
class Sway:
    """真人站着不动时身子的晃：胯往哪偏、转多少，脊柱、头各动多少（都减掉平均）。"""
    def __init__(s,cl,amp=1.0):
        m=(cl.p("LeftUpLeg")+cl.p("RightUpLeg"))/2; s.n=cl.n; s.p=G1(m-np.median(m,0),4,axis=0)*np.array([0.5,0.5,0.0])*amp
        e=euz(cl.d("Hips")); s.h=G1(e-np.median(e,0),4,axis=0)*np.array([0.7,0.6,0.4])*amp; t=euz(ortho(np.einsum("fji,fjk->fik",cl.d("Hips"),cl.d("Spine1")))); s.t=G1(t-np.median(t,0),4,axis=0)*np.array([0.6,0.6,0.4])*amp
        q=euz(cl.d("Head")); s.q=G1(q-np.median(q,0),4,axis=0)*amp
    def longer(s,n,lap=90):
        if s.n>=n: return
        m=s.n-lap; f=np.arange(n)%m; w=sm(f/lap)[:,None]*(f<lap)[:,None]+(f>=lap)[:,None]; w[:lap]=1
        for q in ("p","h","t","q"): a=getattr(s,q); setattr(s,q,G1(a[f]*w+a[np.minimum(f+m,s.n-1)]*(1-w),2,axis=0))
        s.n=n
def hold(T,sw,n0,n1,j0=0,j1=None,fade=45,along=0.8):
    """前面多站 n0 格、后面多站 n1 格。晃动在接上走路之前收干净。"""
    sw.longer(j0+n0+60+n1+5); n=T["n"]; idx=np.concatenate([np.zeros(n0,int),np.arange(n),np.full(n1,n-1)]); N=len(idx); w=np.zeros(N); w[:n0]=sm((n0-np.arange(n0))/fade); w[n0+n:]=sm((np.arange(n1)+1)/fade)
    k=np.zeros(N,int); k[:n0]=j0+np.arange(n0); k[n0+n:]=(j0+n0+60 if j1 is None else j1)+np.arange(n1); k=k%sw.n
    Q=dict(T); W=w[:,None]
    for q in ("pel","Rh","tor","hy","hp","kneeR","kneeL"): Q[q]=T[q][idx].copy()
    # 重心在两只脚之间挪：主角一脚在前一脚在后，往哪只脚挪就得跟着往前、往后（真人那条是两脚并排站的，只有左右）
    sl=np.zeros(N)
    for q,f in ((slice(0,n0),0),(slice(n0+n,N),n-1)): d=T["feet"]["R"]["tgt"][f]-T["feet"]["L"]["tgt"][f]; sl[q]=np.clip(d[0]/d[1],-along,along)
    Q["pel"]+=sw.p[k]*W; Q["pel"][:,0]+=sw.p[k,1]*w*sl; Q["Rh"]=np.array([rz(a*g)@ry(b*g)@rx(c*g)@R for (a,b,c),g,R in zip(sw.h[k],w,Q["Rh"])]); Q["tor"]+=sw.t[k]*W; Q["hy"]+=sw.q[k,0]*w; Q["hp"]+=sw.q[k,1]*w
    for a in ("armR","armL"): Q[a]=[q[idx] for q in T[a]]
    Q["feet"]={}
    for sd,F in T["feet"].items():
        G={q:F[q][idx].copy() for q in ("tgt","P","Yw","gnd","path")}; G["seg"]=[dict(g,a0=g["a0"]+n0 if g["a0"] else 0,b=g["b"]+n0+(n1 if g["b"]==n-1 else 0)) for g in F["seg"]]; Q["feet"][sd]=G
    Q["n"]=N; Q["w"]=w; return Q
def rise(u,back=0.0):
    """肩头该挪多少（胸口坐标，米）：往后收 back；胳膊抬过平以后肩跟着耸一点。"""
    el=math.degrees(math.asin(np.clip(unit(u)[2],-1,1))); k=float(sm((el+50)/110)); return np.array([back*(1-k)+0.004*k,0,0.040*k])
def shoulder(r,sd,off):
    c0=r.rh[r.i["uarm_"+sd]]-r.rh[r.i["shoulder_"+sd]]; Rk=B.between(c0,c0+off); return Rk,Rk@c0
def clav(r,sd,Rc,S,W,off):
    """引擎自己要拉的那一截减掉，换成 off。"""
    v=Rc.T@(W-S); q=np.linalg.norm(v)/(r.L["u"+sd]+r.L["f"+sd]); return off-unit(v)*(0.018+0.062*B.smooth((q-0.66)/0.42))*np.array([1.0,0.75,1.0])
def solve(T,H,o,legs_only=False):
    r,i,n=H.r,H.r.i,T["n"]; pel=T["pel"].copy(); Rh=T["Rh"]; feet={sd:dict(F,P=F["P"].copy(),tgt=F["tgt"].copy()) for sd,F in T["feet"].items()}
    Lm={sd:r.L["t"+sd]+r.L["s"+sd] for sd in "RL"}; yo={sd:o["toe_out"]*SG[sd] for sd in "RL"}
    go=np.clip((np.abs(np.gradient(G1(pel[:,0],8)))*60-0.12)/0.3,0,1); stf=o["soft0"]+(o["soft"]-o["soft0"])*G1(maximum_filter1d(go,25),8)      # 站着腿肯多伸直一点
    st_=1-G1(maximum_filter1d(go,25),8); pel[:,2]+=o["standup"]*st_
    def soft(D,L,f):                                            # 腿越接近伸直，越不肯再长：膝盖就不会“咔”地绷直
        a,m=stf[f]*L,(o["straight"]+(o["straight0"]-o["straight"])*st_[f])*L; return D if D<=a else a+(m-a)*(1-math.exp(-(D-a)/(m-a)))
    def ankle(sd,f,p):
        g=H.geom[sd]; F=feet[sd]; Rz=rz(F["Yw"][f]+yo[sd]); q=Rz@ry(-p)
        if not F["gnd"][f] and "air" in F: return F["air"][f],q,Rz
        if p>0: return F["tgt"][f]+Rz@g["heel"]+q@(g["ank"]-g["heel"]),q,Rz
        j=Z*TO.TOE_Z; return F["tgt"][f]+Rz@j+q@(g["ank"]-j),q,Rz
    def low(sd,A,q,be):                                         # 脚跟、脚掌根、脚尖离地多高
        g=H.geom[sd]; ball=A-q@g["ank"]; J=ball+q@(Z*TO.TOE_Z); return (ball+q@g["heel"])[2],ball[2],(J+q@ry(-be)@(g["toe"]-Z*TO.TOE_Z))[2]
    hip=lambda sd,f:pel[f]+Rh[f]@(r.rh[i["thigh_"+sd]]-r.rh[i["hips"]])
    # 一、蹬地的后脚够不着：先多抬一点脚跟
    for sd in "RL":
        F=feet[sd]; ex=np.zeros(n)
        for f in np.where(F["gnd"])[0]:
            h=hip(sd,f)
            if h[0]<F["tgt"][f][0]-0.02: continue
            while np.linalg.norm(ankle(sd,f,min(F["P"][f],0)-ex[f])[0]-h)>o["soft"]*Lm[sd] and ex[f]<o["heel_more"]: ex[f]+=0.5
        ex=G1(ex*go,2.0); F["P"]=np.where(ex>0.05,np.minimum(F["P"],F["P"]-ex),F["P"])
    # 二、踩着的腿还够不着：胯压低一点（前后匀开）
    need=np.zeros(n)
    for sd in "RL":
        for f in np.where(feet[sd]["gnd"])[0]:
            dv=hip(sd,f)-ankle(sd,f,feet[sd]["P"][f])[0]; D=np.linalg.norm(dv); m=soft(D,Lm[sd],f); hz=math.hypot(dv[0],dv[1])
            if D>m: need[f]=max(need[f],dv[2]-math.sqrt(max(0,m*m-hz*hz)))
    drop=G1(maximum_filter1d(need,o["dropw"][0]),o["dropw"][1]); pel[:,2]-=drop
    # 三、迈步的脚：别擦着地，也别把腿抻直
    for sd in "RL":
        F=feet[sd]; F["be"]=np.zeros(n); F["pull"]=np.zeros((n,3)); g=F["gnd"]; be=0.0
        runs=[]; f=0
        while f<n:
            if g[f]: f+=1; continue
            e=f
            while e+1<n and not g[e+1]: e+=1
            runs.append((f,e)); f=e+1
        air=F["path"].copy()
        for a,b in runs:
            e=lambda f:(lambda f:ankle(sd,f,F["P"][f])[0]-F["path"][f])(min(max(f,0),n-1)); dl,dh=e(a-1),e(b+1); m=b-a+2; u=((np.arange(a,b+1)-a+1)/m)[:,None]
            ml,mh=(dl-e(a-2))*m if g[a-2] else 0,(e(b+2)-dh)*m if g[min(b+2,n-1)] else 0      # 两头连速度也对上，脚落地才不顿
            k_=o["hermite"]; air[a:b+1]+=(2*u**3-3*u**2+1)*dl+(u**3-2*u**2+u)*ml*k_+(-2*u**3+3*u**2)*dh+(u**3-u**2)*mh*k_
        F["air"]=air
        for a,b in runs:
            u=(np.arange(a,b+1)-a+1)/(b-a+2); lift=np.sin(np.pi*u)**1.2; A=0.0
            for _ in range(80):
                bad=0.0
                for f in range(a+2,b):
                    k=f-a
                    if lift[k]<0.45: continue
                    an,q,_z=ankle(sd,f,F["P"][f]); an=an+Z*A*lift[k]; c=o["clear"]*min(1,lift[k]*1.5); l=low(sd,an,q,o["toe_up"] if F["P"][f]<0 else 0.0); bad=max(bad,(c-min(l))/lift[k])
                if bad<=1e-4: break
                A+=max(bad*0.6,0.0005)
            air[a:b+1,2]+=A*lift; res=np.zeros(b-a+1)
            for f in range(a,b+1): an,q,_z=ankle(sd,f,F["P"][f]); res[f-a]=max(0.0,-min(low(sd,an,q,o["toe_max"] if F["P"][f]<0 else 0.0)))
            air[a:b+1,2]+=G1(maximum_filter1d(res,3),1.2); F.setdefault("res",[]).append(round(float(res.max())*100,1))
            F.setdefault("lift",[]).append(round(float(A)*100,1))
            for f in range(a,b+1):
                an=ankle(sd,f,F["P"][f])[0]; h=hip(sd,f); D=np.linalg.norm(an-h); w=sm((f-a+1)/o["pullw"][0])*sm((b+1-f)/o["pullw"][1]); F["pull"][f]=(h-an)/D*(D-soft(D,Lm[sd],f))*w
        if legs_only:
            K=np.zeros(n)
            for f in range(n): L1,L2=r.L["t"+sd],r.L["s"+sd]; D=min(np.linalg.norm(ankle(sd,f,F["P"][f])[0]+F["pull"][f]-hip(sd,f)),(L1+L2)*0.9985); K[f]=180-math.degrees(math.acos(np.clip((L1*L1+L2*L2-D*D)/(2*L1*L2),-1,1)))
            F["K"]=K; continue
        for f in range(n):                                       # 脚趾：踩着、脚跟抬着就平铺；离地以后放松，但地还顶着就还弯着
            p=F["P"][f]
            if g[f]: be=max(0.0,-p)
            else:
                be*=0.80; an,q,_z=ankle(sd,f,p); an=an+F["pull"][f]
                while low(sd,an,q,be)[2]<0.002 and be<o["toe_max"]: be+=0.5
            F["be"][f]=min(be,o["toe_max"])
        k=~g; F["be"][k]=G1(F["be"],1.0)[k]
    if legs_only: return dict(drop=drop,feet=feet,pel=pel)
    tor=T["tor"]; dirs={sd:T["arm"+sd] for sd in "RL"}; J=[chest(Rh[f],tor[f]) for f in range(n)]; Rcs=np.array([q[1] for q in J])
    Hc=np.array([pel[f]+Rh[f]@(r.rh[i["spine"]]-r.rh[i["hips"]])+J[f][0]@(r.rh[i["chest"]]-r.rh[i["spine"]]) for f in range(n)])
    # 刀指哪：照现在站着那样，跟着小臂只摆一点、晚一点
    fore=np.einsum("fij,fj->fi",Rcs,dirs["R"][1]); fa=G1(np.degrees(np.arctan2(fore[:,0],-fore[:,2])),2); lag=o["lag"]; fa=np.concatenate([np.repeat(fa[:1],lag),fa[:-lag]]); th=o["th"]+(fa-np.median(fa[:40]))*o["follow"]
    sts=[]; ou=math.radians(o["out"]); lim=np.zeros(n); hands=[]
    fp=lambda fw,d:(lambda q:q+(-Z-d*(-Z@d))*0.25)(fw-d*(fw@d)); blade=lambda t_:np.array([math.cos(t_)*math.cos(ou),-math.sin(ou),math.sin(t_)*math.cos(ou)])
    def hand(sd,f):
        Rc,hc=Rcs[f],Hc[f]; S0=hc+Rc@(r.rh[i["shoulder_"+sd]]-r.rh[i["chest"]]+shoulder(r,sd,rise(dirs[sd][0][f],o["clav"]))[1]); E=S0+Rc@dirs[sd][0][f]*r.L["u"+sd]; W=E+Rc@dirs[sd][1][f]*r.L["f"+sd]
        nn=unit(W-S0); po=(E-S0)-nn*((E-S0)@nn); po=po if np.linalg.norm(po)>0.01 else -(Rc@X); return W,Rc.T@unit(po),Rc@dirs[sd][1][f]
    for f in range(n):                                           # 刀尖离地至少 tip：抬一点刀，抬多少前后匀开
        W,po,fw=hand("R",f); hands.append((W,po,fw)); d=blade(math.radians(th[f])); G=W+unit(fw*0.8+unit(fp(fw,d))*0.35)*B.PALM
        lim[f]=max(0.0,math.degrees(math.asin(max(-1,-(G[2]-o["tip"])/r.blade_tip/math.cos(ou))))-th[f])
    th=th+G1(maximum_filter1d(lim,9),4.0)
    sh=SHEATH[o["sheath"]] if o.get("sheath") else None
    for f in range(n):
        c=dict(pel=pel[f],R=Rh[f],twist=tor[f,0],bend=tor[f,1],side=tor[f,2],look=(T["hy"][f]*o["lookyaw"],T["hp"][f]*o["look"]+o["chin"],1.0),neck=o["neck"],lw=0.0,rw=1.0,fist=(1.0,o["fistL"]))
        W,po,fw=hands[f]; d=blade(math.radians(th[f])); e=unit(fp(fw,d)); c.update(G=W+unit(fw*0.8+e*0.35)*B.PALM,d=d,e=e,pole_R=po,Rfree=None)
        W,po,fw=hand("L",f); Rc=Rcs[f]; s_=unit(np.cross(fw,Rc@X)); fg=unit(fw+Rc@X*0.12); c["Lfree"]=(W,fg,B.rot(fg,o["palmL"])@(-s_ if s_@(Rc@Y)>0 else s_)); c["pole_L"]=po
        if sh:                                                   # 刀在鞘里：鞘钉在胯上或者背上，右手跟左手一样空着摆
            bn,M,dd,ee=sh; Rb,hb,b0=(Rh[f],pel[f],r.rh[i["hips"]]) if bn=="hips" else (Rcs[f],Hc[f],r.rh[i["chest"]]); m=hb+Rb@(M-b0); Rk=Rb if bn=="hips" else J[f][0]; d=Rk@unit(dd); c.update(G=m-d*r.blade_from,d=d,e=Rk@ee,rw=0.0,fist=(o["fistR"],o["fistL"]))
            W,po,fw=hand("R",f); s_=unit(np.cross(fw,Rc@X)); fg=unit(fw+Rc@X*0.12); c["Rfree"]=(W,fg,B.rot(fg,-o["palmR"])@(s_ if s_@(Rc@Y)>0 else -s_)); c["pole_R"]=po
        for sd in "RL":
            F=feet[sd]; a,q,Rz=ankle(sd,f,F["P"][f]); a=a+F["pull"][f]; c["ank_"+sd],c["foot_"+sd]=a,q; kn=T["knee"+sd][f]; nv=unit(a-hip(sd,f)); fwd=Rz@X
            c["knee_"+sd]=unit(fwd*0.8+unit(kn-nv*(kn@nv)+fwd*0.02)*0.2); c["toe_"+sd]=q@ry(-F["be"][f])
        for sd in "RL":
            off=rise(dirs[sd][0][f],o["clav"]); c["clav_"+sd]=clav(r,sd,Rc,Hc[f]+Rc@(r.rh[i["shoulder_"+sd]]-r.rh[i["chest"]]+shoulder(r,sd,off)[1]),hand(sd,f)[0],off)
        c["Rs"]=J[f][0]
        if o.get("hook"): o["hook"](f,c,Rc,Hc[f],hand)
        st=H.b.solve(c); st["c"]=c; sts.append(st)
    sk=B.Skirt(r); sk.reset(sts[0])
    for _ in range(80): sk.step(sts[0],sts[0])
    for k in range(1,n): sk.step(sts[k-1],sts[k])
    return sts,dict(drop=drop,feet=feet,pel=pel,tor=tor,hp=T["hp"],hy=T["hy"],th=th)
def save(H,sts,name,extra=None,root=None):                         # root：人的根每一格在哪（工程里就是角色的 position.x）；不给就跟着胯
    import importlib; BJ=importlib.import_module("主角骨架"); LS=importlib.import_module("理顺"); r=BJ.Rig(REPO)
    z={q:np.array([np.asarray(st[q],float) for st in sts]) for q in ("head","Rw","G","Gh","d","dh","sword_o","sword_R")}
    z["fist"]=np.array([st["c"]["fist"] for st in sts],float); z["names"]=np.array(H.r.names); x=np.array([st["c"]["pel"][0] for st in sts]) if root is None else np.asarray(root,float); x=x-(x[0] if root is None else 0)
    Hh,Q=r.world(z); LS.calm(r,Hh,Q); P=Hh-np.stack([x,0*x,0*x],1)[:,None]; P[:,0],Q[:,0]=0.0,np.eye(3); L=r.local(P,Q); n=len(sts)
    A=np.concatenate([L.reshape(n,-1),z["fist"]],1).astype(np.float32); os.makedirs(OUT,exist_ok=True); A.tofile("%s/%s.bin"%(OUT,name)); json.dump(dict(x=[round(float(v-x[0]),5) for v in x],**(extra or {})),open("%s/%s.json"%(OUT,name),"w"))
    np.savez_compressed("%s/%s.npz"%(OUT,name),x=x,**z); print(name,A.shape,"走了 %.2f 米"%(x[-1]-x[0]))
def make(o=None,clip=("104_35",0.7,8.95,(0.7,1.2)),stand=("113_21",1.5,9.5,(1.5,9.5)),n0=130,n1=100,rate=1.0,H=None):
    H=H or Hero(); o=dict(OPT,**(o or {})); cl=Clip(*clip,H.leg,rate=rate); T=track(cl,H,o)
    if n0 or n1: T=hold(T,Sway(Clip(*stand,H.leg,walk=False)),n0,n1)
    sts,I=solve(T,H,o); return H,T,sts,I
