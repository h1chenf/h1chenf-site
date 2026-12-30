"""背着刀的主角：站、走、停、慢慢拔刀、拿着刀站、慢慢收刀，一整条。
身子：走取自 CMU 104_35，站着的晃取自 113_21，抬手过肩取自 81_01，放手取自 81_18。刀翻过肩那一段的路线是编的，数在 KEY 里。
刀的事都按胸口的坐标写（主角站直时的位置，米，x 前 y 左 z 上），身子怎么晃刀都跟着；背在背上的时候位置跟胸口、朝向跟脊背。背着的时候柄不过肩，右手从肩上够不着：左手拽一把背带，刀顺着自己往上蹿 SLIDE 米，手才握得住（mc3.py 里的数）。"""
from mc3 import *
from scipy.interpolate import CubicSpline, PchipInterpolator
def sheath_json(H,k="back",L=0.20):                              # 背上那一小截扣，写成跟着 chest 骨头走的数（工程的坐标）
    C_=np.array([[1.0,0,0],[0,0,1],[0,-1,0]]); r=H.r; bn,M,dd,ee=SHEATH[k]; i=r.i[bn]; Rb=C_@r.rr[i]; loc=lambda v:[round(float(t),5) for t in Rb.T@(C_@v)]; d=unit(dd); return dict(bone=bn,at=loc(M-r.rh[i]),dir=loc(d),edge=loc(unit(ee-d*(ee@d))),len=L)
ARM=dict(swing=0.75,out=4.0,fwd=10.0,bend=0.0,flex=(18.0,0.8,9.0)); ARL=dict(swing=0.9,out=3.0,fwd=10.0,bend=0.0,flex=(18.0,0.9,9.0))      # 真人那条的肘弯 56 度，手老端着；放下来
OPT4=dict(same=True,look=0.15,chin=0.0,neck=0.0,stagger0=(0.08,-0.007),stagger1=(0.08,0.036),standup=0.02,straight0=0.9985,soft0=0.9965,soft=0.97,armR=ARM,armL=ARL)
SHRUG=np.array([0.005,0.005,0.042])                                # 手够到背上那一下，肩头多耸一点、往前送一点，肘就不用折得那么死（米）
PK=(.38,-.74,.56)                                                # 握上、松手那一格肘往哪顶：刀放低了，肘得抬过肩膀，手才从肩上翻得下去
LIFT=0.13                                                        # 往上提多少脱扣（扣是右肩后头 20 厘米一截，角色设计师定的）
HOLDU,HOLDF=-1.0,30.0                                            # 拿着刀站：上臂、小臂往前几度
class Reach:
    """真人抬手过肩、放手：身子各动多少（减掉开头），两条胳膊指哪（相对胸口）。"""
    def __init__(s,H,name,a,b,stand):
        cl=Clip(name,a,b,stand,H.leg,walk=False); s.n=cl.n; s.a=a; hp=cl.d("Hips"); s.tor=euz(ortho(np.einsum("fji,fjk->fik",hp,cl.d("Spine1")))); s.hip=euz(hp); s.head=euz(cl.d("Head")); s.mid=(cl.p("LeftUpLeg")+cl.p("RightUpLeg"))/2
        Rc=np.array([chest(R,t)[1] for R,t in zip(hp,s.tor)]); s.arm={}
        for sd in "RL":
            S=SD[sd]; A,E,W=cl.p(S+"Arm"),cl.p(S+"ForeArm"),cl.p(S+"Hand"); L=[]
            for q in (E-A,W-E): q=np.einsum("fji,fj->fi",Rc,q/np.linalg.norm(q,axis=1)[:,None]); L.append(G1(q,1.5,axis=0))
            s.arm[sd]=L
    def at(s,arr,sec): k=np.clip((np.asarray(sec)-s.a)*60,0,s.n-1.001); i=np.floor(k).astype(int); w=(k-i).reshape(-1,*[1]*(arr.ndim-1)); return arr[i]*(1-w)+arr[i+1]*w
def bump(t,a,b,c,d): return sm((t-a)/max(1e-6,b-a))*(1-sm((t-c)/max(1e-6,d-c)))
def arc(a,b,w):
    a,b=unit(a),unit(b); t=math.acos(float(np.clip(a@b,-1,1))); return a if t<1e-6 else (a*math.sin((1-w)*t)+b*math.sin(w*t))/math.sin(t)
def turn(u0,f0,u1,f1):
    """上臂从 u0 转到 u1（走最短那条弧），小臂跟着：弯几度变几度、绕上臂转到哪边去。→ 弯(前,后)、差多少弧度、两根轴"""
    q=B.between(u0,u1).T@f1; e1=unit(f0-u0*(u0@f0)); e2=np.cross(u0,e1); an=lambda a,b:math.acos(float(np.clip(a@b,-1,1))); return an(u0,f0),an(u1,f1),math.atan2(q@e2,q@e1),e1,e2
def onway(u0,u1,tr,da,kp,k):
    """→ 走到半路时上臂、小臂指哪。kp 上臂走了几成，k 小臂走了几成"""
    t0,t1,_,e1,e2=tr; ua=arc(u0,u1,kp); t=t0*(1-k)+t1*k; return ua,B.between(u0,ua)@(u0*math.cos(t)+(e1*math.cos(da*k)+e2*math.sin(da*k))*math.sin(t))
def Dc(ph,la): ph,la=np.radians(ph),np.radians(la); return np.stack([np.cos(la)*np.cos(ph),np.sin(la),np.cos(la)*np.sin(ph)],-1)
class Plan:
    """刀的事。D：慢慢拔刀从第几格开始；S：慢慢收刀从第几格开始。KEY 里每行：第几格、拳心在哪（胸口坐标）、刀身在侧面看的角度（-90 朝下、-180 朝后、-270 朝上、-406 = 前下 46 度）、往左偏几度、肘往哪顶。"""
    def __init__(s,H,o,N,D,S,KD=None,KS=None):
        r=s.r=H.r; s.H,s.o,s.N,s.D,s.S=H,o,N,D,S; s.da,s.way={},{}; s.b0=r.rh[r.i["chest"]]; q=SHEATH["back"]; s.d0=unit(q[2]); s.e0=unit(q[3]-s.d0*(q[3]@s.d0)); s.G0=q[1]-s.d0*(r.blade_from+SLIDE); G1_=s.G0-s.d0*LIFT
        ph0=math.degrees(math.atan2(s.d0[2],s.d0[0])); la0=math.degrees(math.asin(s.d0[1])); s.idle=(-406.0,-2.0); GI=np.array([0.14,-0.235,0.865])
        s.KD=KD or [(58,s.G0,ph0,la0,PK),(75,G1_,ph0-3,la0-1,(.48,-.68,.55)),(90,(-.03,-.28,1.655),-142,8,(.84,-.42,.34)),(107,(.24,-.285,1.60),-232,-6,(.55,-.60,-.58)),(122,(.40,-.255,1.33),-312,-5,(.10,-.60,-.79)),(135,(.32,-.24,1.06),-368,-3,(-.45,-.45,-.77)),(150,GI,s.idle[0],s.idle[1],(-.90,-.25,-.35))]
        s.KS=KS or [(8,GI,s.idle[0],s.idle[1],(-.90,-.25,-.35)),(30,(.37,-.25,1.20),-338,-4,(.0,-.55,-.83)),(48,(.27,-.285,1.56),-262,-7,(.50,-.60,-.62)),(67,(-.03,-.28,1.65),-160,6,(.84,-.42,.34)),(87,G1_,ph0-3,la0-1,(.48,-.68,.55)),(106,s.G0,ph0,la0,PK)]
        s.cd,s.cs=[s.curve(K) for K in (s.KD,s.KS)]; s.grip=s.KD[0][0]; s.rel=s.KS[-1][0]; s.wrap=int(s.KD[-1][0]); s.tail=52
        s.reach=(o.get('reach') or (24,57)); s.away=o.get('away') or 34; s.slip=o.get('slip') or (26,6,28); s.over=o.get('over') or (.0,.0,.0); s.hz=o.get('hz') or (38,18); s.lead=o.get('lead') or (22,34,4,40)          # 刀往上蹿：搭上前几格开始；松手后等几格、几格滑下来
    TUG=tuple(np.array(p,float) for p in STOW.get("strap",([.170,-.005,1.275],[.168,.095,1.115])))      # 左手抓背带的地方：拽之前、拽到底（拳心，胸口坐标）。身子厚薄不一样，tryon/贴.py 会量好写进 刀背在哪.json
    def tug(s,D,S):
        """→ 左手去几成、拳心在哪、拳握几成。拔：6 到 28 格手过去，跟着刀一起往下拽，刀离了背再放开；收：松手前先抓住，刀滑到底再放。"""
        g,rl=s.grip,s.rel; a,b,c_=s.slip
        if D<s.KD[-1][0]: k=float(sm((D-4)/24)*(1-sm((D-g-10)/30))); u=float(sm((D-g+a)/a)); fl=float(sm((D-20)/8)*(1-sm((D-g-8)/10)))
        elif S>=s.KS[0][0]: k=float(sm((S-rl+34)/26)*(1-sm((S-rl-b-c_+2)/24))); u=float(1-sm((S-rl-b)/c_)); fl=float(sm((S-rl+16)/8)*(1-sm((S-rl-b-c_)/10)))
        else: return None
        return None if k<1e-4 else (k,s.TUG[0]*(1-u)+s.TUG[1]*u,fl)
    def curve(s,K):
        t=np.array([k[0] for k in K],float); V=np.array([[*np.array(k[1],float),k[2],k[3],*unit(np.array(k[4],float))] for k in K]); return PchipInterpolator(t,V,axis=0) if s.o.get("pchip") else CubicSpline(t,V,axis=0,bc_type="clamped")
    def settle(s):
        """头一遍算完：小臂往哪边绕，从手搭着刀的那一格往外一格一格接着数，不许半路换边。算完再算第二遍。"""
        s.way={}
        for ks in (sorted((f for f in s.da if f<s.D+s.grip),reverse=True),sorted(f for f in s.da if f>=s.S+s.rel)):
            b=0.0
            for f in ks: b=s.da[f]+2*math.pi*round((b-s.da[f])/(2*math.pi)); s.way[f]=b
    def held(s): return [[0,0],[s.D+s.grip,1],[s.S+s.rel,0]]
    def hook(s,f,c,Rc,hc,hand):
        r=s.r; w2=lambda p:hc+Rc@(np.asarray(p)-s.b0); D,S=f-s.D,f-s.S; TE=s.KD[-1][0]; TS=s.KS[0][0]
        W,po,fw=hand("R",f)                                      # 拿着刀站：手照胳膊，刀照现在站着那样往前下垂 46 度
        th=math.radians(s.idle[0]); ob=math.radians(getattr(s,"ob",2.0)); di=Rc.T@np.array([math.cos(th)*math.cos(ob),-math.sin(ob),math.sin(th)*math.cos(ob)])
        fp=lambda fw,d:(lambda q:q+(-Z-d*(-Z@d))*0.25)(fw-d*(fw@d)); dw=Rc@di; Gi=s.b0+Rc.T@(W+unit(fw*0.8+unit(fp(fw,dw))*0.35)*B.PALM-hc); phi=math.degrees(math.atan2(di[2],di[0]))-360; lai=math.degrees(math.asin(di[1])); vi=np.array([*Gi,phi,lai,*po])
        s_=unit(np.cross(fw,Rc@X)); fg=unit(fw+Rc@X*0.12); free=(W,fg,B.rot(fg,-s.o["palmR"])@(s_ if s_@(Rc@Y)>0 else -s_))
        off0=rise(np.array([0,0,-1.0]),s.o["clav"])
        def grasp(G,d,e,ro,pole):                                # 手握住刀柄该在哪、朝哪。小臂和刀快成一条线时，刀柄在掌心里斜过来一点（照引擎的规矩）；肩头跟着胳膊抬
            nat=Rc@np.array([-1.0,0,0]); nat=unit(nat-d*(nat@d)); eh=Rc@np.array([-0.96,0.15,0.24]); eh=unit(eh-d*(eh@d)); e=B.rot(d,math.degrees(math.atan2(np.cross(e,eh)@d,e@eh))*ro)@e; W=G-e*B.PALM; c["pole_R"]=pole; c["Rfree"]=(W,e,np.cross(d,e)); c["rw"]=0.0; keep=c["clav_R"]
            for _ in range(4):
                st=s.H.b.solve(c); E,S0=st["head"][r.i["farm_R"]],st["head"][r.i["uarm_R"]]; tl=float(np.clip(math.degrees(math.asin(np.clip(unit(G-E)@d,-1,1)))*0.65,-22,38))
                f_=unit(e*math.cos(math.radians(tl))+d*math.sin(math.radians(tl))); z_=unit(d-f_*(d@f_)); Rh=np.stack([np.cross(f_,z_),f_,z_],1); W=G-Rh@np.array([-0.020,B.PALM,0.0])
                off=rise(Rc.T@unit(E-S0),s.o["clav"])+ro*SHRUG; Sx=hc+Rc@(r.rh[r.i["shoulder_R"]]-s.b0+shoulder(r,"R",off)[1]); c["Rfree"]=(W,f_,-Rh[:,0]); c["clav_R"]=clav(r,"R",Rc,Sx,W,off)
            c["_tl"]=tl; return W,Rh,off
        lt=s.tug(D,S)
        if lt is not None:                                       # 左手抓住胸前的背带往下拽，刀在背上往上蹿；放回去反过来，扶着它滑下去
            kl,P_,fl=lt; Wf,fw_,pn=c["Lfree"]; fh=unit(Rc@np.array([.30,-.92,.25])); pn1=Rc@np.array([-1.0,-.15,0]); W1=w2(P_)-fh*B.PALM; el=kl*(1-kl)*4; W=Wf*(1-kl)+W1*kl+Rc@np.array([.06,.04,.0])*el; po_=unit(np.asarray(c["pole_L"])*(1-kl)+unit(np.array([-.35,.62,-.70]))*kl); R0,R1=[np.stack([unit(b-a*(a@b)),a,np.cross(unit(b-a*(a@b)),a)],1) for a,b in ((unit(fw_),np.asarray(pn)),(fh,pn1))]; Rl=B.slerp_m(R0,R1,kl); c["Lfree"]=(W,Rl[:,1],Rl[:,0]); c["pole_L"]=po_; c["fist"]=(c["fist"][0],c["fist"][1]*(1-fl)+fl)
            for _ in range(2): st=s.H.b.solve(c); off=rise(Rc.T@unit(st["head"][r.i["farm_L"]]-st["head"][r.i["uarm_L"]]),s.o["clav"]); Sx=hc+Rc@(r.rh[r.i["shoulder_L"]]-s.b0+shoulder(r,"L",off)[1]); c["clav_L"]=clav(r,"L",Rc,Sx,W,off)
        def frame(q): f_=unit(q[1]); p=unit(q[2]-f_*(q[2]@f_)); return np.stack([-p,f_,np.cross(-p,f_)],1)
        if D<s.grip or S>=s.rel:                                 # 刀在背上
            up=float(sm((D-s.grip+s.slip[0])/s.slip[0])) if S<s.rel else float(1-sm((S-s.rel-s.slip[1])/s.slip[2]))      # 蹿上去几成
            Rk=c["Rs"]; d,e=Rk@s.d0,Rk@s.e0; G=hc+Rk@(s.G0+s.d0*SLIDE*(1-up)-s.b0); c.update(G=G,d=d,e=e,rw=0.0)      # 背着一直照 spine，搭上那一格也是：照 chest 的话，胸口一拧刀尖就从肚子前头穿出来
            if S>=s.rel: k=1-sm((S-s.rel-3)/s.away); fi=1-.75*sm((S-s.rel)/7)+.27*sm((S-s.rel-8)/14)+(s.o["fistR"]-.52)*sm((S-s.rel-24)/22)      # 手指：松开，离了柄就半握着，别叉着五根手指
            else: k=sm((D-s.reach[0])/(s.reach[1]-s.reach[0])); fi=s.o["fistR"]+(.52-s.o["fistR"])*sm((D-8)/16)-.27*sm((D-s.grip+20)/11)+.75*sm((D-s.grip+9)/8)
            k=float(k); c["fist"]=(float(fi),c["fist"][1])
            def fore(S_,E_,W_): y=unit(W_-E_); z=np.cross(E_-S_,W_-E_); z=unit(z-y*(z@y)); return np.stack([np.cross(y,z),y,z],1)
            Wf=free[0]; u_,f_=Rc@s.dirs[0][f],Rc@s.dirs[1][f]; E0=Wf-f_*r.L["fR"]; now=fore(E0-u_*r.L["uR"],E0,Wf).T@frame(free)
            # 胳膊抬着的时候，手相对小臂怎么拧照垂着时那样，不按“垂着的手”的规矩算（小臂放平时那条会翻个儿）
            hz=float(sm(D/7)) if S<s.rel else float(1-sm((S-s.rel-s.hz[0])/s.hz[1]))
            if hz<=0 and S<s.rel: s.hang=now; c.update(Rfree=free,pole_R=po); return
            hz=max(hz,float(1-sm((math.degrees(math.acos(float(np.clip(unit(u_)@unit(f_),-1,1))))-6)/8)))      # 真人那条胳膊快伸直的时候，肘朝哪边说不准，不看它
            rel0=B.slerp_m(now,s.hang,hz); kp=float(sm((D-s.lead[0])/s.lead[1])) if S<s.rel else float(1-sm((S-s.rel-s.lead[2])/s.lead[3]))      # 肘比手先动：手还在耳边，肘已经往外抬
            pk=unit(np.array(s.KD[0][4],float)); clav0=c["clav_R"]; W1,R1,off=grasp(G,d,e,1.0,pk); J=lambda st:[st["head"][r.i[n+"R"]] for n in ("uarm_","farm_","hand_")]
            rel1=fore(*J(s.H.b.solve(c))).T@R1
            # 从耳边翻到肩后：上臂、小臂各自往要去的方向转（不让手腕走直线，那样肘会一下甩出去），最后几格才对准刀柄
            S1,E1,Wq=J(s.H.b.solve(c)); u0,f0,u1,f1=[unit(Rc.T@q) for q in (u_,f_,E1-S1,Wq-E1)]; tr=turn(u0,f0,u1,f1); s.da[f]=tr[2]; ua,fa=[Rc@q for q in onway(u0,u1,tr,s.way.get(f,tr[2]),kp,k)]; kw=float(sm((k-.75)/.25)); Sx=S1
            c["clav_R"]=c["clav_R"]*k+clav0*(1-k)
            for _ in range(3): W=(Sx+ua*r.L["uR"]+fa*r.L["fR"]+Rc@np.array(s.over)*k*(1-k)*4)*(1-kw)+W1*kw; n_=unit(W-Sx); po2=ua-n_*(ua@n_); c.update(Rfree=(W,R1[:,1],-R1[:,0]),pole_R=Rc.T@unit(po2)); Sx=J(s.H.b.solve(c))[0]
            rl=B.slerp_m(rel0,rel1,float(sm(k*1.15)))
            for _ in range(3): S_,E_,W_=J(s.H.b.solve(c)); off=rise(Rc.T@unit(E_-S_),s.o["clav"])+k*SHRUG; Sx=hc+Rc@(r.rh[r.i["shoulder_R"]]-s.b0+shoulder(r,"R",off)[1]); c["clav_R"]=clav(r,"R",Rc,Sx,W,off); Rh=fore(S_,E_,W_)@rl; c["Rfree"]=(W,Rh[:,1],-Rh[:,0])
            z=float(1-sm(D/12)) if S<s.rel else float(sm((S-s.rel-42)/14))      # 头尾那几格换回平时垂着的算法，跟站定一格不差
            if z>0: R_=B.slerp_m(frame(c["Rfree"]),frame(free),z); c.update(Rfree=(W*(1-z)+free[0]*z,R_[:,1],-R_[:,0]),pole_R=unit(np.asarray(c["pole_R"])*(1-z)+np.asarray(po)*z),clav_R=c["clav_R"]*(1-z)+clav0*z)
            return
        if D<TE: K=s.cd; v=K(D); u=sm((D-s.wrap+44)/44); v=v+(vi-K(TE))*u; ro=1-sm((D-s.grip)/26)
        elif S<TS: v=vi; ro=0.0
        else: K=s.cs; v=K(S); u=1-sm((S-TS)/40); v=v+(vi-K(TS))*u; ro=sm((S-s.rel+30)/30)
        # 刃跟着抡的方向走（刀背在后），刚握住、快插回去的时候慢慢过到平贴后背那个朝向；手跟刀是死的，不在掌心里转
        Rk=B.slerp_m(Rc,c["Rs"],float(1-sm((D-s.grip)/18)) if D<TE else float(sm((S-s.rel+18)/18)) if S>=TS else 0.0)      # 刚握住、快松手那十几格：从照 spine 慢慢换成照 chest
        d=Rk@Dc(v[3],v[4]); ph=math.radians(v[3]); e=Rk@np.array([math.sin(ph),0,-math.cos(ph)]); e=unit(e-d*(e@d)); e0=Rk@s.e0; e0=unit(e0-d*(e0@d)); an=math.degrees(math.atan2(np.cross(e,e0)@d,e@e0)); e=B.rot(d,an*ro)@e
        G=hc+Rk@(v[:3]-s.b0); base={q:np.array(c[q],float) for q in ("G","d","e","pole_R","clav_R")}; c.update(G=G,d=d,e=e,fist=(1.0,c["fist"][1])); grasp(G,d,e,ro,unit(v[5:8])); c["_an"]=an*ro
        # 快到“拿着刀站”那一头，慢慢换成平时拿刀站着的算法，头尾就跟站定一格不差
        end=float(sm((D-TE+16)/16)) if D<TE else (float(1-sm((S-TS)/16)) if S>=TS else 1.0)
        if getattr(s,"exact",False) and end>0:
            c["rw"]=end; c["clav_R"]=c["clav_R"]*(1-end)+base["clav_R"]*end; c["pole_R"]=unit(np.asarray(c["pole_R"])*(1-end)+base["pole_R"]*end); c["G"]=c["G"]*(1-end)+base["G"]*end; c["d"]=unit(c["d"]*(1-end)+base["d"]*end); c["e"]=unit(c["e"]*(1-end)+base["e"]*end)
def film(H=None,o=None,n0=100,n1=70,hold1=75,tail=75,KD=None,KS=None):
    """整条：背着刀站 n0 格 → 走 → 站 n1 格 → 慢慢拔刀 → 拿着刀站 hold1 格 → 慢慢收刀 → 再站着。"""
    H=H or Hero(); o=dict(OPT,**OPT4,**dict(dict(hz=(56,10)),**(o or {}))); cl=Clip("104_35",0.7,8.95,(0.7,1.2),H.leg); T=track(cl,H,o); nw=T["n"]
    P0=Plan(H,o,1,0,0,KD,KS); TE,TR=P0.KD[-1][0],P0.KS[-1][0]; D=n0+nw+n1; S=D+TE+hold1; N1=n1+TE+hold1+TR+tail
    T=hold(T,Sway(Clip("113_21",1.5,9.5,(1.5,9.5),H.leg,walk=False)),n0,N1); N=T["n"]; P=Plan(H,o,N,D,S,KD,KS)
    A=Reach(H,"81_01",0.2,4.2,(0.2,0.6)); Q=Reach(H,"81_18",4.2,6.2,(0.2,0.7)); t=np.arange(N)
    d_,s_=t-D,t-S; g=P.grip; sa=np.where(d_>=0,0.55+np.clip(d_/(g-4),0,1)*1.55,0.55); ss=0.55+np.clip(s_/66,0,1)*1.55; q0=lambda a:A.at(a,[0.55])[0]
    ea=bump(d_,-1,6,g+14,TE-6); es=bump(s_,0,10,TR,TR+48)       # 身子：抬手时怎么让、怎么斜，照真人；刀翻过肩以后慢慢还回来
    foot=T["feet"]["R"]["tgt"][-1]-T["feet"]["L"]["tgt"][-1]; sl=np.clip(foot[0]/foot[1],-.8,.8)
    for e,a in ((ea,sa),(es,ss)):
        w=e[:,None]; m=A.at(A.mid,a)-q0(A.mid); T["pel"][:,1]+=m[:,1]*e; T["pel"][:,0]+=m[:,1]*e*sl; h=(A.at(A.hip,a)-q0(A.hip))*w; T["Rh"]=np.array([rz(x*.8)@ry(y*.8)@rx(z*.8)@R for (x,y,z),R in zip(h,T["Rh"])]); T["tor"]+=(A.at(A.tor,a)-q0(A.tor))*w*np.array([1,.6,.8]); k=(A.at(A.head,a)-q0(A.head))*w; T["hy"]+=k[:,0]; T["hp"]+=k[:,1]*.6
    # 抡过来那一下身子的呼应（编的）：先往后坐、右肩往后带，刀过头顶往前送，再站正
    lead=lambda x,a,b,c_,d0,v:v*bump(x,a,b,c_,d0)
    T["tor"][:,0]+=lead(d_,14,g+10,g+24,g+46,-7)+lead(d_,g+30,g+56,g+62,TE+18,5)+lead(s_,30,72,TR-4,TR+34,-7); T["pel"][:,0]+=lead(d_,10,g+8,g+20,g+44,-.012)+lead(d_,g+28,g+54,g+64,TE+26,.014)+lead(s_,34,74,TR-6,TR+36,-.012)
    T["pel"][:,2]+=lead(d_,g+30,g+58,g+62,TE+22,-.008)
    # 右胳膊：垂着 → 照真人抬过肩；松手以后照真人放下来 → 垂着；中间拿着刀站
    hu,hf=[np.array([math.sin(math.radians(a_)),-.07,-math.cos(math.radians(a_))]) for a_ in (HOLDU,HOLDF)]; U,F=T["armR"]; ho=sm((d_-g)/8)*(1-sm((s_-TR+30)/20)); 
    ra=bump(d_,0,12,g+2,g+12); rb=((s_>=TR-20)*(1-sm((s_-TR-40)/24))); sb=4.9+np.clip((s_-TR-2)/56,0,1)*1.0
    for i_,(V,hv) in enumerate(((U,hu),(F,hf))):
        V=V*(1-ho[:,None])+unit(hv)*ho[:,None]; V=V*(1-ra[:,None])+A.at(A.arm["R"][i_],sa)*ra[:,None]; V=V*(1-rb[:,None])+Q.at(Q.arm["R"][i_],sb)*rb[:,None]; T["armR"][i_]=V/np.linalg.norm(V,axis=1)[:,None]
    P.dirs=T["armR"]; o["hook"]=P.hook; solve(T,H,o); P.settle(); sts,I=solve(T,H,o); return H,T,sts,I,P
