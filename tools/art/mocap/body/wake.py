"""第一章开头要的两段，头尾都接“站定”，刀背在背上：
  python wake.py 醒      出 醒来：单膝点地、低着头 → 抬头、起身、后脚收回来站定
  python wake.py 灯      出 点灯：站定 → 左手抬上去够灯笼底，停一下 → 放下来回站定
醒来的快慢、胯怎么起、后脚怎么收，照真人（CMU 23_03 跪着的那个人起身，第 3.95 到 5.4 秒）；他起身时身子前倾 34 度，用户不要弯腰，这里只留一半，腰背一直是直的。
点灯照 CMU 14_07 第 0.1 到 0.95 秒，右手往上够，左右反过来：手的快慢、先往前再往上的弯法、身子跟着提，都是真人的。他的肘往外张着，正侧面看是一条直胳膊朝前上方伸，像行礼，所以肘改成朝前：小臂在脸前头竖着上去，脸露得出来。
跪着的样子、手停在哪是编的，数在 KNEEL、LAMP。"""
from stance import *
from scipy.interpolate import PchipInterpolator
def line(keys,n,sg=2.0):
    """几个关键格（格, 数）→ 每一格，两头平着起、平着停。"""
    k=sorted(keys); x=np.array([a for a,_ in k],float); y=np.array([np.atleast_1d(np.asarray(b,float)) for _,b in k]); f=np.arange(-40,n+40); v=PchipInterpolator(x,y,axis=0)(np.clip(f,x[0],x[-1])); v=G1(v,sg,axis=0,mode="nearest")[40:n+40]; return v[:,0] if v.shape[1]==1 else v
def prog(v,a,b,sg=1.5):
    """真人那条线走了几成：头是 0，尾是 1。"""
    v=G1(np.asarray(v,float),sg,mode="nearest"); return (v-v[a])/(v[b]-v[a])
def two(a,b,L1,L2,pole):
    """髋（肩）在 a，踝（腕）在 b → 膝（肘）在哪。"""
    d=b-a; D=float(np.clip(np.linalg.norm(d),abs(L1-L2)+1e-4,L1+L2-1e-4)); u=unit(d); x=(L1*L1-L2*L2+D*D)/(2*D); p=unit(pole-u*(pole@u)); return a+u*x+p*math.sqrt(max(0,L1*L1-x*x))
KNEEL=dict(hip=(-0.222,0.004,0.462),toe=(-0.600,-0.112,0.050),foot=-84.0)      # 跪着：两胯中间在哪、右脚趾根在哪、右脚跟抬到几度（脚趾撑着地）。左脚就是站定那只，全程不动
LEAN=((0,2.0),(9,0.8),(18,3.0),(40,13.0),(56,16.0),(72,9.5),(87,0.6),(98,-1.4),(114,-0.3))     # 整条腰背往前倾多少度（格从头算）。真人最多 34 度
def body(H,n,hip,lean,yaw,lst,twist,side,look,turn):
    """胯在哪、腰背往前倾多少……→ 站定那一套 T，换成这些线。腰背弯多少不动，倾全在胯上，所以背一直是直的。"""
    r,i=H.r,H.r.i; T,o=build(H,{},n=n); b0=T["bend0"]; T=dict(T); Rh=np.zeros((n,3,3)); tor=np.zeros((n,3)); pel=np.zeros((n,3)); m0=(r.rh[i["thigh_R"]]+r.rh[i["thigh_L"]])/2-r.rh[i["hips"]]
    for f in range(n):
        p,b=S0["lean"]+(lean[f]-S0["trunk"])*0.9,b0
        for _ in range(12):
            R=rz(yaw[f])@ry(p)@rx(lst[f]); Rs,Rc=chest(R,(twist[f],b,side[f])); v=R@(r.rh[i["spine"]]-r.rh[i["hips"]])+Rs@(r.rh[i["chest"]]-r.rh[i["spine"]])+Rc@(r.rh[i["neck"]]-r.rh[i["chest"]]); e=lean[f]-math.degrees(math.atan2(v[0],v[2])); p+=e*0.8; b+=e*0.25
        Rh[f]=R; tor[f]=(twist[f],b,side[f]); pel[f]=hip[f]-R@m0
    T.update(pel=pel,Rh=Rh,tor=tor,hy=turn,hp=look); return T,o
def still(H):
    """站定那一格：身子、两只脚踝、两胯中间在哪。"""
    r,i=H.r,H.r.i; T,o=build(H,{},n=4); s=solve(T,H,o)[0]; return T,o,s,(s[0]["head"][i["thigh_R"]]+s[0]["head"][i["thigh_L"]])/2
def settle(H,sts,ref,k=16,head=0):
    """最后 k 格慢慢换成站定那一格，一毫米不差，下摆也是；head 是头几格也这么接。"""
    r,i=H.r,H.r.i; n=len(sts); nm=[q for q in r.names if q.startswith("skirt")]
    for f in [*range(head),*range(n-k,n)]:
        w=float(sm((f-(n-k)+1)/k) if f>=n-k else 1-sm(f/head)); a=sts[f]
        for q in r.names:                                        # 身子只差零点几毫米，直接匀过去
            if q in nm: continue
            j=i[q]; a["head"][j]=a["head"][j]*(1-w)+ref["head"][j]*w; a["Rw"][j]=B.slerp_m(a["Rw"][j],ref["Rw"][j],w)
        for q in ("G","Gh","d","dh","sword_o","sword_R"): a[q]=np.asarray(a[q],float)*(1-w)+np.asarray(ref[q],float)*w
        for q in sorted(nm,key=lambda s:s[-1]):
            j=i[q]; p=r.par[j]; La,Lb=a["Rw"][p].T@a["Rw"][j],ref["Rw"][p].T@ref["Rw"][j]; oa,ob=a["Rw"][p].T@(a["head"][j]-a["head"][p]),ref["Rw"][p].T@(ref["head"][j]-ref["head"][p]); a["head"][j]=a["head"][p]+a["Rw"][p]@(oa*(1-w)+ob*w); a["Rw"][j]=a["Rw"][p]@B.slerp_m(La,Lb,w)
class Hang(B.Skirt):
    """后片不管小腿，只管垂着、跟着晃。"""
    def _collide(s,P,k,legs,o,lat): return super()._collide(P,k,legs[::2] if k=="B" else legs,o,lat)
def drape(H,sts,thick=(0.085,0.060)):
    """跪着的时候小腿是平的，后片下半截该搭在小腿肚子上。引擎只会把布往后顶，布从腿里穿到地上，起身时一格弹出去五厘米。
    所以先让它自己垂着，再一格一格量：要往后翘多少度才刚好搭在小腿上头（腿竖起来了就是贴在后头），取大的，前后匀开。"""
    r,i=H.r,H.r.i; k=Hang(r); k.reset(sts[0])
    for _ in range(80): k.step(sts[0],sts[0])
    for a,b in zip(sts,sts[1:]): k.step(a,b)
    j=i["skirt_B2"]; ax=unit(r.rt[j]-r.rh[j]); L=k.L2; low=np.radians(np.arange(-25,111,0.5)); free,need,side=[],[],[]
    for s in sts:
        lat=s["Rw"][i["hips"]]@Y; lat=unit(lat*np.array([1,1,0])); back=np.cross(lat,-Z); p=s["head"][j]; d=s["Rw"][j]@ax; free.append(math.atan2(d@back,-d@Z)); side.append(d@lat)
        ds=np.cos(low)[:,None]*-Z+np.sin(low)[:,None]*back; ok=np.ones(len(low),bool)
        for q in (0.55,0.8,1.0):
            P=p+ds*L*q; ok&=P[:,2]>0.03; a=s["head"][i["shin_R"]]; e=s["head"][i["foot_R"]]; flat=lambda v:v-np.multiply.outer(v@lat,lat); a,e=flat(a),flat(e); u=unit(e-a); t=((flat(P)-a)@u)/np.linalg.norm(e-a); h=(flat(P)-a)@np.cross(lat,u); ok&=~((t>0)&(t<1.05)&(h<thick[0]+(thick[1]-thick[0])*np.clip(t,0,1)))
        need.append(low[np.argmax(ok)] if ok.any() else low[-1])
    free,need=np.array(free),np.array(need); w=0.06; g=G1(np.where(need>free-0.5,free+w*np.logaddexp(0,(need-free)/w),free),2.0,mode="nearest")
    for f,s in enumerate(sts):
        lat=unit(s["Rw"][i["hips"]]@Y*np.array([1,1,0])); back=np.cross(lat,-Z); d=unit((math.cos(g[f])*-Z+math.sin(g[f])*back)*math.sqrt(max(0,1-side[f]**2))+lat*side[f]); s["Rw"][j]=B.between(s["Rw"][i["hips"]]@ax,d)@s["Rw"][i["hips"]]
    return np.degrees(free),np.degrees(need),np.degrees(g)
def wake(H,lead=16,tail=20,lean=LEAN):
    r,i=H.r,H.r.i; cl=Clip("23_03",3.95,5.45,(5.25,5.55),H.leg,walk=False); m=cl.n; n=lead+m+tail; ix=np.clip(np.arange(n)-lead,0,m-1); t=np.arange(n)
    T0,o0,S,hip1=still(H); mid=(cl.p("LeftUpLeg")+cl.p("RightUpLeg"))/2-np.median(cl.p("LeftFoot")[:20],0); up=int(round((4.98-3.95)*60))
    uz=np.clip(G1(prog(mid[:,2],0,up),1.5),None,1.0); uz[up:]=1.0; ux=prog(np.maximum.accumulate(G1(mid[:,0],3)),0,m-1); h0=np.array(KNEEL["hip"]); hip=np.zeros((n,3))
    hip[:,2]=G1(h0[2]+(hip1[2]-h0[2])*uz[ix],2.0,mode="nearest"); hip[:,0]=G1(h0[0]+(hip1[0]-h0[0])*ux[ix],3.0,mode="nearest"); hip[:,1]=line([(0,h0[1]),(lead,h0[1]),(lead+44,0.042),(lead+62,0.040),(n-16,hip1[1]),(n,hip1[1])],n)
    L=line([(a,b) for a,b in lean],n,3.0); L[-6:]=S0["trunk"]
    T,o=body(H,n,hip,L,line([(0,-5),(lead+8,-5),(lead+48,0),(lead+70,7),(n-14,5),(n,5)],n,3),line([(0,0.5),(lead+10,0.5),(lead+46,4.6),(n-16,3),(n,3)],n,3),line([(0,3),(lead+8,3),(lead+48,-1),(lead+70,-7),(n-14,-6),(n,-6)],n,3),line([(0,-0.5),(lead+10,-0.5),(lead+46,-4.8),(n-16,-3.5),(n,-3.5)],n,3),line([(0,34),(6,33),(lead+10,18),(lead+34,9),(lead+66,4),(n-12,4.5),(n,4.5)],n,4),np.zeros(n))
    # 右脚：脚趾撑着地，脚跟跟着胯往上转；蹬完离地，收到站定那一格的地方
    A_,B_=cl.p("RightFoot"),cl.p("RightToeBase"); an=np.degrees(np.unwrap(np.arctan2((B_-A_)[:,2],(B_-A_)[:,0]))); an=G1(an-an[-15:].mean(),1.5,mode="nearest"); P=an*KNEEL["foot"]/an[:8].mean(); off,on=int(round((4.63-3.95)*60)),int(round((5.12-3.95)*60)); P=P*(1-sm((np.arange(m)-on+9)/9))
    j=np.array([0,0,TO.TOE_Z]); g=H.geom["R"]; yw1=S0["yawR"]; J=np.array(KNEEL["toe"]); A1=S[0]["head"][i["foot_R"]]; An=np.zeros((m,3)); Q=np.zeros((m,3,3)); yw=line([(0,-3),(off,-3),(on,yw1),(m,yw1)],m,2)
    for f in range(m): Q[f]=rz(yw[f])@ry(-P[f]); An[f]=J+Q[f]@(g["ank"]-j)
    M=A_-A_[off]; s=sm((np.arange(m)-off)/(on-off))[:,None]; An[off:]=(An[off]+M[off:]*np.array([1,0,1.0]))*(1-s[off:])+(A1+(A_[off:]-A_[on])*np.array([1,0,1.0]))*s[off:]; An[on:]=A1; e=An.copy(); An=G1(An,1.5,axis=0,mode="nearest"); An[on+3:]=A1; An[:off-6]=e[:off-6]
    be=np.clip(-P,0,52.0); be=np.where(np.arange(m)<=off,be,be[off]*np.exp(-(np.arange(m)-off)/5.0)); be[on:]=0; be=G1(be,1.0,mode="nearest")
    # 左手：搭在膝盖上，起身时顺着大腿往回滑，借一把力，松开垂回去
    r1=lambda k,v:line([(a+lead if a else 0,b) for a,b in k],n,v); sl=r1([(0,0.08),(6,0.08),(34,0.34),(50,0.52),(90,0.52)],3); wl=1-sm((t-lead-29)/22)
    arm=T0["armR"][0][0],T0["armR"][1][0]; al=T0["armL"][0][0],T0["armL"][1][0]; Rc0=S[0]["Rw"][i["chest"]]; swR=r1([(0,-4),(10,-4),(34,-2),(52,-6),(72,3),(90,0),(110,0)],4); swL=r1([(0,0),(40,-2),(60,-9),(78,-4),(94,1),(104,0),(112,0)],4); bdR=r1([(0,-14),(12,-14),(40,-8),(62,-6),(84,1),(98,0),(110,0)],4)
    Rcs=[chest(T["Rh"][f],T["tor"][f])[1] for f in range(n)]
    for sd,(u,v),sw in (("R",arm,swR),("L",al,swL)):                 # 垂着的胳膊照地心垂，不跟着身子倾
        U=np.array([Rcs[f].T@(ry(-sw[f])@Rc0@u) for f in range(n)]); V=np.array([Rcs[f].T@(ry(-sw[f]*1.3-(bdR[f] if sd=="R" else 0))@Rc0@v) for f in range(n)]); T["arm"+sd]=[U,V]
    log={}
    def hook(f,c,Rc,hc,hand):
        k=ix[f]; hl=c["pel"]+c["R"]@(r.rh[i["thigh_L"]]-r.rh[i["hips"]]); w=float(sm((f-lead-40)/36)); kp=rz(16+(S0["yawL"]-16)*w)@X; c["knee_L"]=unit(kp*(1-w)+c["knee_L"]*w)
        if f<lead+on+3: c["ank_R"],c["foot_R"],c["toe_R"]=An[k],Q[k],Q[k]@ry(-be[k]); w=float(sm((k-off)/(on-off))); c["knee_R"]=unit(unit(np.array([1.0,-0.05,0.0]))*(1-w)+c["knee_R"]*w)
        if wl[f]>0:
            K=two(hl,c["ank_L"],r.L["tL"],r.L["sL"],c["knee_L"]); th=unit(K-hl); nn=unit(np.array([0,0,1.0])-th*th[2]); nn=unit(nn+th*0.12); fg=unit(th*0.94-nn*0.22-Y*0.10); pm=K+(hl-K)*sl[f]+nn*0.086; W=pm-fg*B.PALM+nn*0.016; W0,f0,p0=c["Lfree"]; w_=float(wl[f]); c["Lfree"]=(W0*(1-w_)+W*w_,unit(f0*(1-w_)+fg*w_),unit(p0*(1-w_)-nn*w_)); c["pole_L"]=unit(c["pole_L"]*(1-w_)+Rc.T@unit(np.array([-0.55,0.62,-0.35]))*w_); c["fist"]=(c["fist"][0],c["fist"][1]*(1-w_)+0.36*w_); log[f]=(K,pm)
    o.update(hook=hook,heel_more=0.0); sts,I=solve(T,H,o); drape(H,sts); settle(H,sts,S[0]); return sts,T,I,dict(n=n,lead=lead,off=lead+off,on=lead+on,drop=float(I["drop"].max()),K=log)
LAMP=dict(at=(0.35,0.10,1.90),wrist=(0.311,0.108,1.765),heel=-8.0,up=12.0)     # 点灯：捏着的指头停在哪（根前面 0.35、往左 0.10、离地 1.90 米），手腕停在哪；左脚跟最多抬几度；抬头几度
def reach(H,T,W,pole,o):
    """左手腕每一格要在 W，肘往 pole(格, 肩) 那边弯 → 上臂、小臂的方向（胸口坐标）。肩头跟着耸多少一起算进去。"""
    r,i=H.r,H.r.i; U,V=np.zeros((len(W),3)),np.zeros((len(W),3))
    for f,w in enumerate(W):
        Rs,Rc=chest(T["Rh"][f],T["tor"][f]); hc=T["pel"][f]+T["Rh"][f]@(r.rh[i["spine"]]-r.rh[i["hips"]])+Rs@(r.rh[i["chest"]]-r.rh[i["spine"]]); u=np.array([0,0,-1.0])
        for _ in range(6): A=hc+Rc@(r.rh[i["shoulder_L"]]-r.rh[i["chest"]]+shoulder(r,"L",rise(u,o["clav"]))[1]); E=two(A,w,r.L["uL"],r.L["fL"],pole(f,A)); u=Rc.T@unit(E-A)
        U[f],V[f]=u,Rc.T@unit(w-E)
    return U,V
def lamp(H,lead=4,soft=9,stay=14,down=50,tail=22):
    """左手抬上去够灯笼底，停一下，放下来。右胳膊一直垂着。"""
    r,i=H.r,H.r.i; T0,o0,S,h1=still(H); cl=Clip("14_07",0.10,0.95,(0.2,0.35),H.leg,walk=False); h=G1(cl.p("RightHand"),1.5,axis=0,mode="nearest")*np.array([1,-1.0,1])
    # 真人的手走到几成：录的时候手已经在动了，前面补 soft 格慢慢起
    q=np.maximum.accumulate(h[:,2]); q=(q-q[0])/(q[-1]-q[0]); out=h-(h[0]+(h[-1]-h[0])*q[:,None]); v=(q[4]-q[0])/4; pre=-v*soft/2+np.cumsum(v*sm(np.arange(soft)/soft)); up=soft+len(q); q=np.concatenate([pre,q]); q=(q-q[0])/(1-q[0]); out=np.concatenate([np.zeros((soft,3)),out])
    k0,k1,k2,k3=lead,lead+up,lead+up+stay,lead+up+stay+down; n=k3+tail; t=np.arange(n); g=np.zeros(n); g[k0:k1]=q; g[k1:k2]=1; g[k2:k3]=1-sm(np.arange(down)/down); g=G1(g,1.5,mode="nearest")
    lz=line([(0,0),(k0+4,0),(k1,1),(k2+2,1),(k3+4,0),(n,0)],n,4); hip=h1+lz[:,None]*np.array([0.040,-0.006,0.012])               # 身子跟着手提上去，再放下来
    T,o=body(H,n,hip,S0["trunk"]+1.2*lz,S0["yaw"]-3.0*lz,S0["list"]+0.5*lz,S0["twist"]-9.0*lz,S0["side"]+7.5*lz,S0["look"]-(S0["look"]+LAMP["up"])*line([(0,0),(k0+6,0),(k1-12,1),(k2,1),(k3-6,0),(n,0)],n,5),np.zeros(n))
    T["feet"]["L"]["P"]=LAMP["heel"]*lz; Rc0=S[0]["Rw"][i["chest"]]; Rcs=[chest(T["Rh"][f],T["tor"][f])[1] for f in range(n)]; T["armR"]=[np.array([R.T@Rc0@a[0] for R in Rcs]) for a in T0["armR"]]
    # 手腕走哪：上去照真人先往前、往外鼓再收，放下来贴着身子一点
    W0=S[0]["head"][i["hand_L"]]; W1=np.array(LAMP["wrist"]); arc=np.zeros((n,3)); arc[k0:k1]=out*np.array([0.55,0.5,0]); arc[k2:k3]=(4*g[k2:k3]*(1-g[k2:k3]))[:,None]*np.array([0.02,0.03,0]); sway=np.zeros((n,3)); z=np.arange(stay)/stay*math.pi; sway[k1:k2]=np.stack([0*z,0.005*np.sin(2*z),-0.004*np.sin(z)],1); W=W0+(W1-W0)*g[:,None]+G1(arc+sway,2.0,axis=0,mode="nearest")
    E0,A0=S[0]["head"][i["farm_L"]],S[0]["head"][i["uarm_L"]]; near=sm(g/0.30)
    def pole(f,A):
        u=unit(W[f]-A); p=unit(np.array([u[2],0.0,-u[0]])+Y*1.0); return unit(unit(E0-(A0+W0)/2)*(1-near[f])+p*near[f])         # 手在下头肘朝后，手到了上头肘朝前、朝外各一半
    T["armL"]=list(reach(H,T,W,pole,o)); T["armL"]=[np.where(near[:,None]>0,a,np.array([R.T@Rc0@b[0] for R in Rcs])) for a,b in zip(T["armL"],T0["armL"])]
    lag=line([(0,0),(k0+4,0),(k0+22,26),(k1-10,0),(k2,0),(k2+20,-20),(k3-4,0),(n,0)],n,3); tipw=sm((g-0.55)/0.45); fist=line([(0,S0["fistL"]),(k0+6,S0["fistL"]),(k1-16,0.15),(k1-2,0.15),(k1+5,0.40),(k2,0.40),(k2+18,0.36),(k3,S0["fistL"]),(n,S0["fistL"])],n,2.0); at=unit(np.array(LAMP["at"])-W1)
    def hook(f,c,Rc,hc,hand):                                      # 手掌：抬的时候手指头拖在后面，快到了才翻上去；放的时候也拖着
        w,f0,p0=c["Lfree"]; fw=hand("L",f)[2]; fg=unit(ry(lag[f])@fw*(1-tipw[f])+at*tipw[f]); fg=unit(f0*(1-near[f])+fg*near[f]); inn=unit(-Y+fg*fg[1]); c["Lfree"]=(w,fg,unit(p0*(1-near[f])+B.rot(fg,o["palmL"])@inn*near[f])); c["fist"]=(c["fist"][0],float(fist[f]))
    o.update(hook=hook,heel_more=0.0); sts,I=solve(T,H,o); settle(H,sts,S[0],head=10); return sts,T,I,dict(n=n,k=(k0,k1,k2,k3),drop=float(I["drop"].max()),W=W)
def write(H,sts,nm,contact,source):
    n=len(sts); save(H,sts,nm,{},root=np.zeros(n)); from draw_stand import stow_of,sheath_json; J=json.load(open(OUT+"/%s.json"%nm)); bones,stow=stow_of(nm,-1); J.update(x=[0.0]*n,cam=[0.0]*n,held=[[0,0]],contact=contact,sheath=sheath_json(H),fps=60,bones=bones,stow=stow,grip_l=[],loop=False,step=0.0,source=source); json.dump(J,open(OUT+"/%s.json"%nm,"w"),ensure_ascii=False)
def check(H,sts,nm,ref,head=False):
    r,i=H.r,H.r.i; h=np.array([s["head"] for s in sts]); tip=np.array([s["G"]+s["d"]*r.blade_tip for s in sts]); print("%s %d 格  刀尖最低 %.1f 厘米 第 %d 格"%(nm,len(sts),tip[:,2].min()*100,tip[:,2].argmin()))
    for lab,k in ((("头",0),) if head else ())+(("尾",-1),): print("  %s离站定最多 %.2f 毫米"%(lab,np.linalg.norm(h[k]-ref["head"],axis=1).max()*1000))
    d=np.linalg.norm(np.diff(h,2,axis=0),axis=2)*100; print("  最急的 厘米/格²",sorted([(round(float(d[:,k].max()),2),r.names[k],int(d[:,k].argmax())) for k in range(1,len(r.names)) if not r.names[k].startswith("skirt")],reverse=True)[:5])
    ang=lambda a,b,c:(lambda u,v:np.degrees(np.arccos(np.clip((u*v).sum(1)/np.linalg.norm(u,axis=1)/np.linalg.norm(v,axis=1),-1,1))))(b-a,c-b); print("  弯：左膝 %.0f 右膝 %.0f 左肘 %.0f 右肘 %.0f"%tuple(ang(h[:,i[a]],h[:,i[b]],h[:,i[c]]).max() for a,b,c in (("thigh_L","shin_L","foot_L"),("thigh_R","shin_R","foot_R"),("uarm_L","farm_L","hand_L"),("uarm_R","farm_R","hand_R")))); print("  右膝最低 %.1f 厘米，左脚滑 %.2f 毫米，腿够不着 %.2f 毫米"%(h[:,i["shin_R"],2].min()*100,np.linalg.norm(h[:,i["foot_L"]]-h[0,i["foot_L"]],axis=1).max()*1000,max(max(s["over_leg"].values()) for s in sts)*1000))
    v=h[:,i["neck"]]-h[:,i["hips"]]; print("  腰背往前最多 %.0f 度"%np.degrees(np.arctan2(v[:,0],v[:,2])).max(),"；背弓",round(float(max(math.degrees(math.acos(np.clip(unit(a[i["chest"]]-a[i["hips"]])@unit(a[i["neck"]]-a[i["chest"]]),-1,1))) for a in h)),1),"度，站定时",round(math.degrees(math.acos(np.clip(unit(ref["head"][i["chest"]]-ref["head"][i["hips"]])@unit(ref["head"][i["neck"]]-ref["head"][i["chest"]]),-1,1))),1))
if __name__=="__main__":
    H=Hero(); w=sys.argv[1]; S=still(H)[2]
    if w=="醒":
        sts,T,I,q=wake(H); n=q["n"]; write(H,sts,"醒来",dict(L=[[0,n-1]],R=[[0,q["off"]],[q["on"],n-1]]),"CMU mocap 23_03 137_28 (mocap.cs.cmu.edu)"); check(H,sts,"醒来",S[0]); print("  右脚离地第 %d 格，落下第 %d 格；胯压低 %.1f 毫米"%(q["off"],q["on"],q["drop"]*1000))
    if w=="灯":
        sts,T,I,q=lamp(H); n=q["n"]; write(H,sts,"点灯",dict(L=[[0,n-1]],R=[[0,n-1]]),"CMU mocap 14_07 137_28 (mocap.cs.cmu.edu)"); check(H,sts,"点灯",S[0],True); k0,k1,k2,k3=q["k"]; i=H.r.i; f=(k1+k2)//2; h=sts[f]["head"]; c=sts[f]["c"]; print("  第 %d 到 %d 格手停着：手腕 %s，捏着的指头 %s；左脚跟抬 %.1f 厘米；胯压低 %.1f 毫米"%(k1,k2,np.round(h[i["hand_L"]],3).tolist(),np.round(h[i["hand_L"]]+unit(c["Lfree"][1])*np.linalg.norm(np.array(LAMP["at"])-LAMP["wrist"]),3).tolist(),0.17*math.sin(math.radians(-LAMP["heel"]))*100,q["drop"]*1000))
