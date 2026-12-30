"""把 loco 里的一段（循环或过渡）存成拍片用的 .bin。 gz.py WALK|RUN 出名 几圈"""
import sys,os; sys.dont_write_bytecode=True
HERE=os.path.dirname(os.path.abspath(__file__)); REPO=os.environ.get("REPO",os.path.abspath(os.path.join(HERE,"..","..","..",".."))); ANIM=os.environ.get("ANIM",os.path.join(REPO,"tools/art/blender/anim")); OUT_=os.environ.setdefault("OUT","/tmp/mocap/out"); RAW=os.environ.get("RAW","/tmp/mocap/raw")
sys.path[:0]=[ANIM,os.path.join(HERE,"..","engine")]
import numpy as np, json, importlib, loco as LO
sys.path.insert(0,os.path.join(HERE,"..","sling")); BK=importlib.import_module("背刀")
_R={}
def stowed(m,sts,left=0.40,drop=0.09):
    """空手那一套：刀背在背上，位置跟胸口、朝向照 spine，数在 ../sling/背刀.py。转到正背对（正对）镜头的时候画面左右一翻，斜背的刀会从一边一下跳到另一边：转到那儿让它顺着脊梁竖起来，过了再斜回去。"""
    r=m.r; i=r.i; M,dd,ee=[np.asarray(v,float) for v in BK.BACK]; ax=lambda d,e:(lambda d:(lambda e:np.stack([d,e,np.cross(d,e)],1))(LO.unit(e-d*(e@d))))(LO.unit(d)); F0,F1=ax(dd,ee),ax(np.array([LO.unit(dd)[0]-left,0,LO.unit(dd)[2]]),np.array([0,1.0,0]))
    for st in sts: hc,Rc=st["chest"]; Rs=np.asarray(st["Rw"][i["spine"]],float); w=float(LO.smooth((abs(Rs[0,1])-0.30)/0.30)); F=Rs@BK.K.slerp(F0,F1,np.float64(w)); d,e=F[:,0],F[:,1]; g=hc+Rc@(M*(1-w)+np.array([M[0],0,M[2]-drop])*w-r.rh[i["chest"]]); g=g-d*float(np.clip(-(g+d*BK.BLADE)[2]/max(-d[2],0.2),0,0.05)); G=g-d*r.blade_from; st["head"][i["sword"]]=G; st["Rw"][i["sword"]]=F@r.sB0.T; st["G"],st["d"],st["sword_o"],st["sword_R"]=G,d,G,st["Rw"][i["sword"]]
def save(m,sts,name,roots,held=None,loop=False,extra=None):
    """sts 是身子在世界里的样子，roots 每一格根在哪 x（米）。"""
    if LO.EMPTY: stowed(m,sts)
    b=json.load(open(os.path.join(HERE,"..","data","站定_背刀.json"),encoding="utf-8")); extra=dict({q:b[q] for q in ("fps","bones","stow")+(("sheath",) if LO.EMPTY else ())},**(extra or {}))
    BJ=importlib.import_module("主角骨架"); LS=importlib.import_module("理顺"); r=_R.setdefault("r",BJ.Rig(REPO))
    z={q:np.array([np.asarray(st[q],float) for st in sts]) for q in ("head","Rw","G","Gh","d","dh","sword_o","sword_R")}; z["fist"]=np.array([np.broadcast_to(np.asarray(st["c"]["fist"],float),2) for st in sts]); z["names"]=np.array(m.r.names)
    x=np.asarray(roots,float); Hh,Q=r.world(z); LS.calm(r,Hh,Q); P=Hh-np.stack([x,0*x,0*x],1)[:,None]; P[:,0],Q[:,0]=0.0,np.eye(3); L=r.local(P,Q); n=len(sts); A=np.concatenate([L.reshape(n,-1),z["fist"]],1).astype(np.float32); out=os.environ["OUT"]; A.tofile("%s/%s.bin"%(out,name))
    json.dump(dict(x=[round(float(v-x[0]),5) for v in x],held=held or [[0,1]],loop=loop,**(extra or {})),open("%s/%s.json"%(out,name),"w")); np.savez_compressed("%s/%s.npz"%(out,name),x=x,**z); print(name,A.shape,"走了 %.2f 米"%(x[-1]-x[0]))
if __name__=="__main__":
    m=LO.Man(); L=LO.Loop(LO.Gait(m,**getattr(LO,sys.argv[1]))); c=int(sys.argv[3]) if len(sys.argv)>3 else 2; n=L.n*c; S=[]
    for j in range(n+1): x=L.C*j/L.n; st=L.g.frame(j/L.n,x); LO.orient(m,st,L.cloth(j/L.n),LO.X*x); S.append(st)
    print("布接头",round(L.seam*100,3)); save(m,S,sys.argv[2],[L.C*j/L.n for j in range(n+1)],[[0,0 if LO.EMPTY else 1]])
