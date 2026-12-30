"""放松地站着，慢慢拔刀；拿着刀站，慢慢收回去。头尾都停在“站定”上，一格不差。
  python draw_stand.py 拔|收       出 慢拔 / 慢收
身子怎么让、手怎么抬照真人（CMU 81_01 抬手过肩、81_18 放手），刀翻过肩那一段是编的，数在 mc4.Plan 的 KD、KS。
刀平时背得低，柄不过肩，手从肩上够不着：左手拽一把胸前的背带，刀顺着自己往上蹿 slide 米，右手正好握住；收刀反过来。json 里 slide 是蹿多少，slide_at 是从第几格蹿到第几格（收刀是从第几格滑到第几格）。"""
from stance import *
from mc3 import SLIDE
from mc4 import Plan, Reach, bump, sheath_json
from finish_stand import dress
HOLD=(-8.0,9.0,27.0,10.0)                         # 拿着刀站：右胳膊怎么垂、刀指哪。跟“站定_拿刀”一个数
def clip(H,which,pre=0,post=0,amp=0.85,o_=None):
    b0=Plan(H,dict(OPT,**OPT4),1,0,0); TE,TR=b0.KD[-1][0],b0.KS[-1][0]; g=b0.grip
    TAIL=52                                                          # 放手以后手垂回去要多久
    n=int(pre+(TE+18 if which=="拔" else TR+TAIL+10)+post); T,o=build(H,{},n=n); o=dict(o,**(o_ or {})); t=np.arange(n)-pre
    D,S=(pre,10**6) if which=="拔" else (-10**6,pre)
    Tn,on=build(H,{},n=8); Tn,on=blade_hand(H,Tn,on); dn=solve(Tn,H,on)[0][0]["d"]; TH=math.degrees(math.atan2(dn[2],dn[0])); OUTB=-math.degrees(math.asin(dn[1]))      # 站着拿刀时刀到底指哪：照“站定_拿刀”算出来的（刀尖离地 5 厘米，比 -52 度浅一点）
    P=Plan(H,o,n,D,S); P.idle=(TH-360.0,-OUTB); P.ob=OUTB; d_,s_=t.astype(float),t.astype(float)
    if which=="收":                                                  # 手垂着时相对小臂怎么拧：跟拔刀那段开头一个样
        T0,o0=build(H,{},n=3); P0=Plan(H,dict(o0,**(o_ or {})),3,0,10**6); P0.idle,P0.ob=P.idle,P.ob; P0.dirs=T0["armR"]; o0["hook"]=P0.hook; o0["sheath"]=None; solve(T0,H,o0); P.hang=P0.hang
    A=Reach(H,"81_01",0.2,4.2,(0.2,0.6)); Q=Reach(H,"81_18",4.2,6.2,(0.2,0.7)); q0=lambda a:A.at(a,[0.55])[0]
    foot=T["feet"]["R"]["tgt"][-1]-T["feet"]["L"]["tgt"][-1]; sl=float(np.clip(foot[0]/foot[1],-.8,.8))
    if which=="拔": e=bump(d_,-1,8,g+14,TE+4)*amp; a=0.55+np.clip(d_/(g-4),0,1)*1.55
    else: e=bump(s_,0,12,TR,TR+48)*amp; a=0.55+np.clip(s_/66,0,1)*1.55
    w=e[:,None]; m=A.at(A.mid,a)-q0(A.mid); T["pel"][:,1]+=m[:,1]*e; T["pel"][:,0]+=m[:,1]*e*sl; h=(A.at(A.hip,a)-q0(A.hip))*w; T["Rh"]=np.array([rz(x*.8)@ry(y*.8)@rx(z*.8)@R for (x,y,z),R in zip(h,T["Rh"])]); T["tor"]+=(A.at(A.tor,a)-q0(A.tor))*w*np.array([1,.6,.8]); k=(A.at(A.head,a)-q0(A.head))*w; T["hy"]+=k[:,0]; T["hp"]+=k[:,1]*.6
    lead=lambda x,a,b,c_,d0,v:v*bump(x,a,b,c_,d0)
    if which=="拔":
        T["tor"][:,0]+=lead(d_,14,g+10,g+24,g+46,-7)+lead(d_,g+30,g+56,g+62,TE+16,5); T["pel"][:,0]+=lead(d_,10,g+8,g+20,g+44,-.012)+lead(d_,g+28,g+54,g+64,TE+16,.014); T["pel"][:,2]+=lead(d_,g+30,g+58,g+62,TE+16,-.008)
    else: T["tor"][:,0]+=lead(s_,30,72,TR-4,TR+34,-7); T["pel"][:,0]+=lead(s_,34,74,TR-6,TR+36,-.012)
    hu,hf=[np.array(v) for v in dirs(HOLD,-1)]; U,F=T["armR"]; ho=sm((d_-g)/8) if which=="拔" else 1-sm((s_-TR+30)/20)
    ra=bump(d_,0,12,g+2,g+12) if which=="拔" else 0*t; rb=0.0*t if which=="拔" else ((s_>=TR-20)*(1-sm((s_-TR-32)/26))); sb=4.9+np.clip((s_-TR-2)/56,0,1)*1.0; sa=0.55+np.clip(d_/(g-4),0,1)*1.55
    for i_,(V,hv) in enumerate(((U,hu),(F,hf))):
        V=V*(1-ho[:,None])+unit(hv)*ho[:,None]; V=V*(1-ra[:,None])+A.at(A.arm["R"][i_],sa)*ra[:,None]; V=V*(1-rb[:,None])+Q.at(Q.arm["R"][i_],sb)*rb[:,None]; T["armR"][i_]=V/np.linalg.norm(V,axis=1)[:,None]
    P.dirs=T["armR"]; o["hook"]=P.hook; o["sheath"]=None; o["th"],o["out"],o["follow"]=-52.0,3.0,0.0; solve(T,H,o); P.settle(); sts,I=solve(T,H,o)
    # 靠“拿着刀站”那一头的 18 格，右胳膊慢慢换成平时拿刀站着的算法（只差一厘米），头尾就跟站定一格不差
    To=dict(T,armR=[np.tile(unit(hu),(n,1)),np.tile(unit(hf),(n,1))]); oo=dict(o); oo.pop("hook"); nat,_=solve(To,H,oo)
    we=sm((d_-(TE-2))/16) if which=="拔" else 1-sm(s_/9); r=H.r; i=r.i; ch=["shoulder_R","uarm_R","farm_R","hand_R"]
    for a,b,w_ in zip(sts,nat,we):
        if w_<=0: continue
        w_=float(w_); Ra=a["Rw"].copy(); ha=a["head"].copy(); sw=i["sword"]; hd=i["hand_R"]
        rel=lambda q:(q["Rw"][hd].T@(q["head"][sw]-q["head"][hd]),q["Rw"][hd].T@q["Rw"][sw]); (pa,qa),(pb,qb)=rel(a),rel(b)
        for nm_ in ch:
            k=i[nm_]; p_=r.par[k]; La=a["Rw"][p_].T@a["Rw"][k]; Lb=b["Rw"][p_].T@b["Rw"][k]; oa=a["Rw"][p_].T@(a["head"][k]-a["head"][p_]); ob_=b["Rw"][p_].T@(b["head"][k]-b["head"][p_]); Ra[k]=Ra[p_]@B.slerp_m(La,Lb,w_); ha[k]=ha[p_]+Ra[p_]@(oa*(1-w_)+ob_*w_)
        Rs=Ra[hd]@B.slerp_m(qa,qb,w_); os_=ha[hd]+Ra[hd]@(pa*(1-w_)+pb*w_); dq=Rs@a["Rw"][sw].T; ha[sw]=os_
        for q in ("d","dh"): a[q]=dq@np.asarray(a[q],float)
        for q in ("G","Gh","sword_o"): a[q]=os_+dq@(np.asarray(a[q],float)-a["head"][sw])
        a["sword_R"]=dq@np.asarray(a["sword_R"],float); Ra[sw]=Rs; a["Rw"],a["head"]=Ra,ha
    return sts,P,T,n
def stow_of(nm,f):
    """第 f 格刀背着时，sword 骨头相对 chest 的位置和朝向（引擎坐标），跟别的动作 json 里那一项一个写法。"""
    import importlib; D_=os.path.join(HERE,"..","reskin"); sys.path.insert(0,D_); K=importlib.import_module("换模型"); src=K.Skel.load(os.path.join(D_,"骨架_母本.json")); n=len(src.names)
    L=np.fromfile(OUT+"/%s.bin"%nm,np.float32).reshape(-1,n*7+2)[f,:n*7].reshape(1,n,7).astype(float); W,G=src.fk(L[...,:3],K.mat(L[...,3:])); c,w=src.i["chest"],src.i["sword"]; q=G[0,c].T
    return src.names,dict(bone="chest",at=[round(float(v),5) for v in q@(W[0,w]-W[0,c])],quat=[round(float(v),6) for v in K.quat((q@G[0,w])[None])[0]])
def same(a,b):
    d=np.abs(a["head"]-b["head"]).max(); return round(float(d)*1000,2)
if __name__=="__main__":
    H=Hero(); r=H.r; w=sys.argv[1]; sts,P,T,n=clip(H,w); nm="慢拔" if w=="拔" else "慢收"
    save(H,sts,nm,{},root=np.zeros(n)); held=[[0,0],[int(P.grip),1]] if w=="拔" else [[0,1],[int(P.rel),0]]; J=json.load(open(OUT+"/%s.json"%nm)); bones,stow=stow_of(nm,0 if w=="拔" else -1); J.update(held=held,contact=dict(R=[[0,n-1]],L=[[0,n-1]]),x=[0.0]*n,cam=[0.0]*n,sheath=sheath_json(H),fps=60,bones=bones,stow=stow,slide=SLIDE,slide_at=([int(P.grip-P.slip[0]),int(P.grip)] if w=="拔" else [int(P.rel+P.slip[1]),int(P.rel+P.slip[1]+P.slip[2])]),grip_l=[],loop=False,step=0.0,source="CMU mocap 81_01 81_18 137_28 (mocap.cs.cmu.edu)"); json.dump(J,open(OUT+"/%s.json"%nm,"w"),ensure_ascii=False)
    T0,o0=build(H,{},n=4); a,_=solve(T0,H,o0); T1,o1=blade_hand(H,T0,o0); b,_=solve(T1,H,o1); h0,h1=(a,b) if w=="拔" else (b,a); i=r.i; names=r.names
    for lab,x,y in (("头",sts[0],h0[0]),("尾",sts[-1],h1[0])): q=np.linalg.norm(np.asarray(x["head"])-np.asarray(y["head"]),axis=1)*1000; j=np.argsort(-q)[:4]; print(nm,n,"格",lab,"离站定最多(毫米)",[(names[k],round(float(q[k]),1)) for k in j if not names[k].startswith("skirt")])
