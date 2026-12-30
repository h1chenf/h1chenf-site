"""后摆梢子相对胯在哪（往后多少、往下多少，厘米）；同一格蹬地那条腿的膝盖在哪，好比一比翘出去多少"""
import sys; sys.dont_write_bytecode=True; sys.path[:0]=[sys.argv[1]]
import numpy as np, loco as LO
def show(tag):
    S=LO.Set()
    for N in "RL":
        p=S.turn_run(N); s=S.turned_run2(N); P="L" if N=="R" else "R"; out=[]
        for t in range(0,11):
            n=s.nodes[t]; st=s.frames[t]; r=np.array([s.roots[t],0,0]); h=st["head"][S.m.r.i["hips"]]-r; k=st["head"][S.m.r.i["shin_"+P]]-r; a=st["head"][S.m.r.i["foot_"+P]]-r
            best=None
            for j in (3,5,7):
                q=n[j]
                if best is None or q[0]<best[0]: best=q
            # 腿那条线在同一高度的地方有多靠后
            pts=[h,k,a]; x=None
            for u,v in ((h,k),(k,a)):
                if min(u[2],v[2])<=best[2]<=max(u[2],v[2]): x=u[0]+(v[0]-u[0])*(best[2]-u[2])/(v[2]-u[2])
            out.append("%2.0f/%2.0f%+3.0f"%(100*(h[0]-best[0]),100*(h[2]-best[2]),100*((x if x is not None else h[0])-best[0])))
        print(tag,N," ".join(out))
print("每格：梢子在胯后几厘米/胯下几厘米，比腿那条线还多出去几厘米")
B="dict(F=0.050, B=0.006, R=0.030, L=0.030)"
for a,b in [("dict(stiff=.03,drag=.03)","dict(stiff=.055,drag=%s)"%B),("dict(stiff=.05,drag=.03)","dict(stiff=.08,drag=%s)"%B)]+[tuple(q.split("|")) for q in sys.argv[2:]]:
    LO.Set.SPUN_RUN=eval(a); LO.Set.FLOW_SPUN=eval(b); show(a+" "+b[:40])
