import sys; sys.dont_write_bytecode=True; sys.path.insert(0,sys.argv[1])
import numpy as np, loco as LO, loco_lib as LL
def note(c,S):
    s=c.seq; fr=getattr(s,"frames",None)
    if not fr or "转" not in c.name: return None
    r=np.asarray(getattr(s,"roots",[0]),float)
    return (c.name,len(fr),np.round(np.diff(r)*60,3),np.unwrap(np.array([np.arctan2(st["chest"][1][1,0],st["chest"][1][0,0]) for st in fr])),np.unwrap(np.array([np.arctan2(st["Rw"][S.m.r.i["hips"]][1,0],st["Rw"][S.m.r.i["hips"]][0,0]) for st in fr])),np.array([np.degrees(np.arctan2(st["Rw"][S.m.r.i["foot_R"]][1,0],st["Rw"][S.m.r.i["foot_R"]][0,0])) for st in fr]),np.array([st["c"]["pel"][2] for st in fr]))
print(LO.__file__)
L=LL.Lib(note=note); rec={c.note[0]:c.note[1:] for c in L.clips.values() if getattr(c,"note",None)}
np.save(sys.argv[2],np.array([rec],dtype=object),allow_pickle=True); print(len(rec))
