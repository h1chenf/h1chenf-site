"""放松站着：真人（CMU 137_28“普通人等人”、40_10“等车”）的站法，照主角的腿摆。
  python stance.py 出名 [改哪个数=多少 …]      一格静止，两份：背着刀空着手 / 拿着刀"""
import sys,os; sys.dont_write_bytecode=True
os.environ.setdefault("OUT","/tmp/mocap/out"); os.environ.setdefault("RAW","/tmp/mocap/raw")
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mc3 import *
import mc4
from mc4 import OPT4
S0=dict(pelx=-0.030, pely=0.018, ext=0.992,                          # 胯在哪；受力那条腿（左）伸多直
        yaw=5.0, lean=1.0, list=3.0,                                  # 胯：右边往前转、前倾、右边松下去
        trunk=-0.3, twist=-6.0, side=-3.5, bend=None,                 # 躯干这条线前倾多少（bend 自己解）；肩往回拧、往回歪
        look=4.5, turn=0.0,
        ballR=(0.225,-0.125), ballL=(-0.030,0.085), yawR=-10.0, yawL=26.0, heelR=0.0, heelL=0.0,
        armR=(-5.0,6.0,25.0,6.0), armL=(6.0,7.0,21.0,10.0),           # 往前抬、往外张、屈肘、小臂往里收
        clav=0.0, fistR=0.62, fistL=0.62, palmR=35.0, palmL=35.0)
def dirs(a,sg):
    Q=rx(a[1]*sg)@ry(-a[0]); return -(Q@Z),-(Q@rz(-a[3]*sg)@ry(-a[2])@Z)
def build(H,s,n=4,sway=None):
    """→ mc3.solve 要的 T 和参数。sway(n) 给每一格在站姿上再加多少（通道名 → (n,k)）。"""
    r,i=H.r,H.r.i; s=dict(S0,**s); d=sway(n) if sway else {}; g=lambda k,m:d.get(k,np.zeros((n,m)))
    rot=np.array([s["yaw"],s["lean"],s["list"]])+g("rot",3); Rh=np.array([rz(a)@ry(b)@rx(c) for a,b,c in rot]); tor=np.zeros((n,3)); tor[:]=[s["twist"],0,s["side"]]; dt=g("tor",3)     # 顺序：拧、弯、侧
    pel=np.zeros((n,3)); pel[:]=[s["pelx"],s["pely"],0.89]; pel[:,:2]+=g("pel",3)[:,:2]
    T=dict(n=n,pel=pel,Rh=Rh,tor=tor,feet={},hy=np.full(n,s["turn"])+g("look",2)[:,0],hp=np.full(n,s["look"])+g("look",2)[:,1])
    Rm=rz(s["yaw"])@ry(s["lean"])@rx(s["list"]); b=0.0                 # 腰弯多少：让躯干那条线正好前倾 trunk 度
    for _ in range(12):
        Rs,Rc=chest(Rm,(s["twist"],b,s["side"])); v=Rm@(r.rh[i["spine"]]-r.rh[i["hips"]])+Rs@(r.rh[i["chest"]]-r.rh[i["spine"]])+Rc@(r.rh[i["neck"]]-r.rh[i["chest"]]); b+=(s["trunk"]-math.degrees(math.atan2(v[0],v[2])))*1.2
    if s["bend"] is not None: b=s["bend"]
    T["bend0"]=b; tor[:,1]=b; tor+=dt
    for sd in "RL":
        at,yw,p=np.array([*s["ball"+sd],0.0]),s["yaw"+sd],-s["heel"+sd]; T["feet"][sd]=dict(seg=[dict(a=0,b=n-1,a0=0,at=at[:2],yaw=yw)],tgt=np.tile(at,(n,1)),P=np.full(n,p),Yw=np.full(n,yw),gnd=np.ones(n,bool),path=np.zeros((n,3)))
        a=np.array(s["arm"+sd])+g("arm"+sd,4); q=[dirs(x,SG[sd]) for x in a]; T["arm"+sd]=[np.array([x[0] for x in q]),np.array([x[1] for x in q])]
        T["knee"+sd]=np.tile(rz(yw)@np.array([1.0,0,-1.0]),(n,1))
    # 胯多高：左腿伸到 ext
    ge=H.geom["L"]; L=r.L["tL"]+r.L["sL"]
    for f in range(n):
        A=T["feet"]["L"]["tgt"][f]+rz(s["yawL"])@ge["ank"]; h=pel[f]+Rh[f]@(r.rh[i["thigh_L"]]-r.rh[i["hips"]]); hz=np.hypot(*(h-A)[:2]); pel[f,2]+=A[2]+math.sqrt((s["ext"]*L)**2-hz**2)-h[2]
    o=dict(OPT,**OPT4); o.update(toe_out=0.0,clav=s["clav"],fistR=s["fistR"],fistL=s["fistL"],palmR=s["palmR"],palmL=s["palmL"],look=1.0,lookyaw=1.0,chin=0.0,neck=0.0,standup=0.0,soft0=0.9975,straight0=0.9988,sheath="back")
    return T,o
def tell(H,T,sts,s=None):
    r,i=H.r,H.r.i; st=sts[0]; hd=st["head"]; q={}
    for sd in "RL":
        a,k,h=hd[i["foot_"+sd]],hd[i["shin_"+sd]],hd[i["thigh_"+sd]]; q["膝"+sd]=round(math.degrees(math.acos(np.clip(unit(k-h)@unit(a-k),-1,1))),1)
        S,E,W=hd[i["uarm_"+sd]],hd[i["farm_"+sd]],hd[i["hand_"+sd]]; q["肘"+sd]=round(math.degrees(math.acos(np.clip(unit(E-S)@unit(W-E),-1,1))),1); q["手比髋"+sd]=[round(float(x)*100,1) for x in (W-h)[[0,2]]]
    q["脚前后cm"]=round(float((hd[i["foot_R"]]-hd[i["foot_L"]])[0])*100,1); q["胯高"]=round(float(st["c"]["pel"][2]),3); n,h=hd[i["neck"]],hd[i["hips"]]; q["躯干"]=round(math.degrees(math.atan2(n[0]-h[0],n[2]-h[2])),1); q["胸前倾"]=round(math.degrees(math.atan2(*(st["Rw"][i["chest"]]@Z)[[0,2]])),1); q["头比脖根前cm"]=round(float((hd[i["head"]]-n)[0])*100,1)
    m=(hd[i["foot_L"]][0]+.055,hd[i["foot_R"]][0]+.055); c=.55*(h[0]*.4+n[0]*.6)+.45*h[0]; q["右脚吃几成"]=round((c-m[0])/(m[1]-m[0]),2); q["bend"]=round(T["bend0"],1); return q
def blade_hand(H,T,o,th=-52.0,arm=(-8.0,9.0,27.0,10.0),out=3.0):
    """拿着刀：身子不动，只换右胳膊和刀。"""
    T=dict(T); q=dirs(arm,-1); n=T["n"]; T["armR"]=[np.tile(q[0],(n,1)),np.tile(q[1],(n,1))]; return T,dict(o,sheath=None,th=th,out=out,follow=0.0)
if __name__=="__main__":
    H=Hero(); nm=sys.argv[1]; kv={}
    for a in sys.argv[2:]: k,v=a.split("="); v=[float(x) for x in v.split(",")]; kv[k]=v[0] if len(v)==1 else tuple(v)
    T,o=build(H,kv); sts,I=solve(T,H,o); save(H,sts,nm,dict(held=[[0,0]]),root=np.zeros(T["n"])); print(nm,tell(H,T,sts))
