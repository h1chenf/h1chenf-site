"""踩着地、膝盖绷到最直（≤6.5 度）连着好几格的段。 lock.py anim目录"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,sys.argv[1])
import numpy as np, loco as LO, loco_lib as LL
def note(c,S):
    s=c.seq; out=[]
    if not isinstance(s,LO.Seq): return None
    for sd in "RL":
        if not s.foot[sd].segs: continue
        run=0; best=(0,0); ov=0
        for t in range(s.n+1):
            g=s.foot[sd].at(float(t)); lock=g["on"] and g["ang"][2]<=6.5
            run=run+1 if lock else 0
            if run>best[0]: best=(run,t)
            if lock: ov=max(ov,g["over"]*100)
        if best[0]>=4: out.append((c.name,sd,best[0],best[1],round(ov,1),s.n))
    return out
L=LL.Lib(note=note); R=[r for c in L.clips.values() if getattr(c,"note",None) for r in c.note]
R.sort(key=lambda r:-r[2]); print(len(R)); print("\n".join("%-12s %s 连着 %d 格（到第 %d 格，全长 %d），最多差 %.1f 厘米"%(a,b,c,d,f,e) for a,b,c,d,e,f in R))
