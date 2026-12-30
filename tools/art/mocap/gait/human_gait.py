"""真人的走、跑叠成一圈（fold.py），换成 loco.py 步态要的数，写 loco_human.json。
    python human_gait.py 出.json
  pose  每一样姿势通道在一圈里怎么变：[平均, cos1, sin1, cos2, sin2, …]，相位 0 = 右脚跟碰地
  heel  踩着的那段：脚底斜度随进度怎么变    swing  半空那段：[进度, 大腿往前几度, 膝盖弯几度, 脚背绷几度, 腿往外几度]
角度照抄真人；步子多大、胯多高按主角的腿和游戏里的速度定（CFG）。"""
from fold import *
from ev2 import world
N=192
CFG=dict(
 walk=dict(takes=["07_12"],K=8,on=0.035,off=0.575,flat=-15.4,Kp=7,
   ticks=52.94,cycle=1.75,duty=0.525,land=0.514,foot_y=0.062,z=0.8682,x=0.0,pz=(-.0188,-.0092,-.0018,-.0013),
   lean=1.0,bend=0.0,amp=dict(px=1.0,py=0.9,pz=1.0,yaw=1.0,lean=0.8,list=0.5,twist=1.0,bend=0.5,side=0.5),look=(0.0,2.0),hy=0.0,hp=0.5,
   fl=(1.06,0.0),kn=1.0),
 run=dict(takes=["09_01","09_02","09_03","09_04","09_05","09_06","09_09","09_10","09_11"],K=8,on=0.066,off=0.374,flat=-19.0,Kp=7,
   ticks=36.0,cycle=2.625,duty=0.268,land=0.321,foot_y=0.035,z=0.8760,x=-0.01,pz=(-.0039,-.0173,.0039,.0025),px2=(.0130,-.0092),knee_min=(6.0,3.0),
   lean=13.0,bend=2.0,amp=dict(px=1.0,py=0.7,pz=0.8,yaw=1.0,lean=0.8,list=0.6,twist=1.0,bend=0.6,side=0.5),look=(0.0,10.0),hy=0.0,hp=0.5,
   fl=(1.12,0.0),kn=1.03))
def four(y,K):
    ph=np.arange(len(y))/len(y); return np.linalg.lstsq(basis(ph,K),np.asarray(y,float),rcond=None)[0]
def arm(u,v,Lu,Lf,sg):
    """上臂、小臂指哪（胸口坐标）→ 往前抬、往外张、屈肘、小臂往里收。和 loco.Kin.arm_angles 一样。"""
    u=u/np.linalg.norm(u); f=v/np.linalg.norm(v); fl=math.degrees(math.asin(np.clip(u[0],-1,1))); a=math.degrees(math.atan2(u[1],-u[2])); q=(rx(a)@ry(-fl)).T@f; el=math.degrees(math.acos(np.clip(-q[2],-1,1))); inw=math.degrees(math.atan2(q[1],q[0])) if el>3 else 0.0; return [fl,a*sg,el,-inw*sg]
def build(name,o,log=True):
    T=[Take(n) for n in o["takes"]]; P0=[]
    for t in T:
        a,b=strikes(t,"R"),strikes(t,"L"); d=np.concatenate([np.diff(a),np.diff(b)]); Tc=float(np.median(d)) if len(d) else 2*abs(a[0]-b[0]); P0.append([a[0] if len(a) else b[0]-Tc/2,Tc])
    F=Fold(T,o["K"],P0); nm,w=world(F); ph=np.arange(N)/N; Y=F.at(ph+o["on"]); c=lambda k:Y[:,IX[k]]; A=o["amp"]; dev=lambda k:(c(k)-c(k).mean())*A.get(k,1.0)
    P={}; s=o["cycle"]/(np.mean([F.lin[i,1,0] for i in range(len(T))])*np.mean([p[1] for p in F.P]))
    P["pel"]=np.stack([o["x"]+dev("px"),dev("py"),o["z"]+dev("pz")],1); P["rot"]=np.stack([dev("yaw"),o["lean"]+dev("lean"),dev("list")],1)
    if "pz" in o:                                                    # 胯一圈里怎么起伏：照“踩着那条腿真人伸到几成，主角也伸到几成”解出来的（tune.py）
        a2,b2,a4,b4=o["pz"]; P["pel"][:,2]=o["z"]+a2*np.cos(4*np.pi*ph)+b2*np.sin(4*np.pi*ph)+a4*np.cos(8*np.pi*ph)+b4*np.sin(8*np.pi*ph)
    if "px2" in o: a2,b2=o["px2"]; P["pel"][:,0]=o["x"]+a2*np.cos(4*np.pi*ph)+b2*np.sin(4*np.pi*ph)
    P["tor"]=np.stack([o["bend"]+dev("bend"),dev("side"),dev("twist")],1)            # 顺序同 loco：弯、侧、拧
    P["look"]=np.stack([dev("hyaw")*o["hy"]+o["look"][0],o["look"][1]+dev("hpitch")*o["hp"]],1); P["neck"]=np.zeros((N,1))
    for sd in "RL":
        U=np.stack([c("u"+q+sd) for q in "xyz"],1); V=np.stack([c("v"+q+sd) for q in "xyz"],1); P["arm"+sd]=np.array([arm(u,v,.2776,.2553,SG[sd]) for u,v in zip(U,V)]); P["arm"+sd][:,3]=np.degrees(np.unwrap(np.radians(P["arm"+sd][:,3])))
    out=dict(src=o["takes"],K=o["Kp"],pose={k:np.round(four(v,o["Kp"]).T,5).tolist() for k,v in P.items()}); out.update({k:o[k] for k in ("ticks","cycle","duty","land","foot_y")})
    # 脚：踩着时脚底斜度；半空时大腿、膝盖、脚背
    f=lambda p:F.at(np.asarray(p)); du=o["off"]-o["on"]; us=np.array([0,.06,.12,.18,.25,.40,.55,.65,.74,.82,.89,.95,1.0]); y=f(o["on"]+us*du); pt=y[:,IX["fpR"]]-o["flat"]; pt=np.where(np.abs(pt)<1.0,0.0,pt); out["heel"]=[[round(float(u),3),round(float(p),2)] for u,p in zip(us,pt)]; g=lambda u:float((f(o["on"]+(u+.004)*du)-f(o["on"]+(u-.004)*du))[0,IX["fpR"]]/.008); out["heel_v"]=[round(g(0),1),round(g(1),1)]
    ss=np.linspace(0,1,13); y=f(o["off"]+ss*(1-du)); k=np.stack([y[:,IX["k"+q+"R"]] for q in "xyz"],1); an=np.stack([y[:,IX["a"+q+"R"]] for q in "xyz"],1); sh=an-k; fl=np.degrees(np.arctan2(k[:,0],-k[:,2])); sf=np.degrees(np.arctan2(sh[:,0],-sh[:,2])); kn=fl-sf
    if "knee_min" in o: a_,w_=o["knee_min"]; kn=a_+w_*np.log1p(np.exp((kn-a_)/w_))      # 真人离地时腿几乎全直；主角的腿不能绷死，最直留几度
    ab=-np.degrees(np.arctan2(an[:,1],-an[:,2])); pt=y[:,IX["fpR"]]-o["flat"]; pf=fl-kn-pt
    out["swing"]=[[round(float(a),3),*(round(float(q),2) for q in (l,n,p,b))] for a,l,n,p,b in zip(ss,fl,kn,pf,ab)]
    if log:
        print("==",name,"真人 速 %.2f 一圈 %.0f 格；主角步子是真人（按腿长）的 %.2f 倍"%(np.mean([F.lin[i,1,0]/F.takes[i].k for i in range(len(T))]),np.mean([p[1] for p in F.P])*60,s)); print("踩着的脚底斜度",out["heel"]); print("半空 大腿 膝 绷脚 外张"); [print("  ",q) for q in out["swing"]]
        for k_,v in P.items(): print("  %-5s"%k_,"平均",v.mean(0).round(3),"幅",np.ptp(v,axis=0).round(3),"谐波剩",np.abs(basis(ph,o["Kp"])@four(v,o["Kp"])-v).max(0).round(3))
    out["_human"]=dict(fold=F); return out
if __name__=="__main__":
    D={k:build(k,o) for k,o in CFG.items()}
    for v in D.values(): v.pop("_human")
    json.dump(D,open(sys.argv[1],"w"),ensure_ascii=False,separators=(",",":")); print(sys.argv[1],os.path.getsize(sys.argv[1]))
