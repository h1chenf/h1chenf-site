import json,numpy as np
import os
O=os.environ.get("OUT","/tmp/mocap/out")+"/"
def dress(nm,held,n=None,loop=False,source="CMU mocap 137_28 113_21 (mocap.cs.cmu.edu)"):
    """补上 json 里约好的那几样；n = 只留前几格。"""
    b=json.load(open(O+"loop_stand.json")); d=np.fromfile(O+nm+".bin",dtype=np.float32).reshape(-1,219); d=d[:n] if n else d; d.tofile(O+nm+".bin"); k=len(d)
    q={q_:b[q_] for q_ in ("sheath","fps","bones","stow")}; q.update(x=[0.0]*k,cam=[0.0]*k,held=held,contact=dict(R=[[0,k-1]],L=[[0,k-1]]),grip_l=[],loop=loop,step=0.0,source=source); json.dump(q,open(O+nm+".json","w"),ensure_ascii=False)
