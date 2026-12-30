"""把几段动作接成一条拍片用的 .bin。 chain.py anim目录 出名 剧本
剧本用逗号隔开：run:圈数[:从哪一格起]  walk:圈数  idle:格数  turnrun:N  pivot:j  stopL|stopR  …"""
import sys,os,json; sys.dont_write_bytecode=True
A=os.path.abspath(sys.argv[1]); os.environ.setdefault("OUT","/tmp/mocap/out"); os.environ["ANIM"]=A; GAIT=os.path.join(os.path.dirname(os.path.abspath(globals().get("CHAIN",__file__))),"..","gait"); sys.path[:0]=[A,GAIT]
import numpy as np, loco as LO
import gz; GZ=vars(gz)
S=LO.Set(); m=S.m; out=[]                                          # 每段：(格, 根, 朝向)
def put(sts,roots): out.append([sts,list(roots)])
def loop(L,p0,n):
    ps=[p0+k/L.n for k in range(n)]; put([L.frame(p%1.0,0.0) for p in ps],[L.C*k/L.n for k in range(n)]); return (p0+n/L.n)%1.0
def seq(s): put(s.frames[:-1],[r for r in s.roots[:-1]]); out[-1].append(s.roots[-1])
class Film:
    def __init__(s): s.P=[]; s.face=1; s.x=0.0
    def add(s,sts,roots,end,flip=False):
        """end：走完这段根到哪；flip：这段放完朝向翻过来。"""
        s.P.append((sts,[s.x+s.face*r for r in roots],s.face)); s.x+=s.face*end; s.face*=-1 if flip else 1
    def loop(s,L,p0,n): s.add([L.frame((p0+k/L.n)%1.0,0.0) for k in range(n)],[L.C*k/L.n for k in range(n)],L.C*n/L.n); return (p0+n/L.n)%1.0
    def idle(s,I,k0,n): s.add([I.frame(((k0+k)%I.n)/I.n,0.0) for k in range(n)],[0.0]*n,0.0); return k0+n
    def seq(s,q,flip=False,upto=None):
        n=q.n if upto is None else upto; fr=[]
        for k in range(n):
            st=q.frames[k]; fr.append(shift(st,-q.roots[k]))
        s.add(fr,list(q.roots[:n]),q.roots[n],flip)
    def save(s,name,extra=None):
        os.makedirs(os.environ["OUT"],exist_ok=True); B=[];X=[];F=[]
        for j,(sts,xs,f) in enumerate(s.P): nm="_seg%d"%os.getpid(); GZ["save"](m,sts,nm,[0.0]*len(sts)); B.append(np.fromfile("%s/_seg%d.bin"%(os.environ["OUT"],os.getpid()),np.float32).reshape(-1,219)); X+=xs; F+=[f]*len(sts)
        J=json.load(open("%s/_seg%d.json"%(os.environ["OUT"],os.getpid()))); A_=np.concatenate(B); A_.tofile("%s/%s.bin"%(os.environ["OUT"],name)); X=[float(x) for x in X]; J.update(x=X,cam=X,face=F,held=[[0,0 if LO.EMPTY else 1]]); J.update(extra or {}); json.dump(J,open("%s/%s.json"%(os.environ["OUT"],name),"w")); print(name,len(X),"格")
def shift(st,dx):
    d=np.array([dx,0,0]); q=dict(st); q["head"]=st["head"]+d
    for k in ("G","Gh","sword_o"): q[k]=np.asarray(st[k])+d
    if "chest" in st: q["chest"]=(st["chest"][0]+d,st["chest"][1])
    return q
