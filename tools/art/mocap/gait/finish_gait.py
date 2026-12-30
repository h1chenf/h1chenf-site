"""gz.py 各放三圈，取当中那圈（两头的袖子要匀，头一圈尾一圈接不上）→ 整理成约好的格式。  finish_gait.py 存到哪"""
import os
HERE=os.path.dirname(os.path.abspath(__file__)); REPO=os.environ.get("REPO",os.path.abspath(os.path.join(HERE,"..","..","..",".."))); ANIM=os.environ.get("ANIM",os.path.join(REPO,"tools/art/blender/anim")); OUT_=os.environ.setdefault("OUT","/tmp/mocap/out"); RAW=os.environ.get("RAW","/tmp/mocap/raw")
import sys,json,os; sys.dont_write_bytecode=True; sys.path.insert(0,ANIM)
import numpy as np, loco as LO
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); S=OUT_+"/"; SRC=dict(w="CMU mocap 07_12 (mocap.cs.cmu.edu)",r="CMU mocap 09_01-06 09_09-11 (mocap.cs.cmu.edu)")
def spans(on):
    o=[]; 
    for k,v in enumerate(on):
        if v and (not o or o[-1][1]!=k-1): o.append([k,k])
        elif v: o[-1][1]=k
    return o
for a,b,g,held in (("w3e","走_背刀",LO.WALK,0),("w3","走_拿刀",LO.WALK,1),("r3e","跑_背刀",LO.RUN,0),("r3","跑_拿刀",LO.RUN,1)):
    n=int(round(g["ticks"])); d=np.fromfile(S+a+".bin",np.float32).reshape(-1,219); e=np.abs(d[n]-d[2*n]).max(); assert e<2e-3,e; d[n:2*n].tofile("%s/%s.bin"%(OUT,b)); J=json.load(open(S+a+".json")); C=g["cycle"]; ph=np.arange(n)/n
    x=[round(C*k/n,5) for k in range(n)]; con={sd:spans(((ph-(0 if sd=="R" else .5))%1.0)<=g["duty"]) for sd in "RL"}
    J.update(x=x,cam=x,held=[[0,held]],contact=con,grip_l=[],loop=True,step=C,speed=round(C/g["ticks"]*60,3),source=SRC[a[0]]); json.dump(J,open("%s/%s.json"%(OUT,b),"w"),ensure_ascii=False); print(b,n,"格 接头差",round(float(e),6),J["speed"],"米/秒",con,sorted(J))
