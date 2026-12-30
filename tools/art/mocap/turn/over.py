"""跑转接跑每一格：两腿够不够得着、膝、胯高、脚掌离地。 over.py anim目录"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,sys.argv[1])
import numpy as np, loco as LO
S=LO.Set()
for N in "RL":
    for nm,q in (("拧"+N,S.turn_run(N)),("接跑"+N,S.turned_run2(N))):
        print(nm); 
        for t in range(q.n+1):
            a={sd:q.foot[sd].at(float(t)) for sd in "RL"}; P=q.pose(float(t)); print("%2d 胯高 %.3f 前倾 %5.1f 朝 %4.0f |"%(t,P["pel"][2],P["rot"][1],q.yaw(float(t)))," | ".join("%s%s 差%4.1fcm 膝%4.0f 大腿%4.0f 脚斜%4.0f 朝%4.0f"%(sd,"踩" if a[sd]["on"] else "  ",a[sd]["over"]*100,a[sd]["ang"][2],a[sd]["ang"][0],a[sd]["ang"][3],a[sd]["yaw"]) for sd in "RL"))
