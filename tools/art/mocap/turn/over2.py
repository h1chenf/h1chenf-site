"""走转、站转每一格：over2.py anim目录 [走的相位…]"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,sys.argv[1])
import numpy as np, loco as LO
S=LO.Set()
def show(nm,q):
    print(nm,"%d 格"%q.n)
    for t in range(q.n+1):
        a={sd:q.foot[sd].at(float(t)) for sd in "RL"}; P=q.pose(float(t)); x=q.root(float(t))
        print("%2d 胯高 %.3f 朝 %4.0f |"%(t,P["pel"][2],q.yaw(float(t)))," | ".join("%s%s 差%3.1f 膝%4.0f 腿%4.0f 脚斜%4.0f 朝%5.0f 脚在根前 %5.2f 高 %.3f"%(sd,"踩" if a[sd]["on"] else "  ",a[sd]["over"]*100,a[sd]["ang"][2],a[sd]["ang"][0],a[sd]["ang"][3],a[sd]["yaw"],a[sd]["ball"][0]-x,S.m.sole(sd,a[sd]["ank"],a[sd]["foot"])) for sd in "RL"))
W=sys.argv[2:] or ["站","走0.02","走0.36","走左","走右"]
for w in W:
    if w=="站": show("站前",S.turn_idle()); show("站后",S.turned_idle())
    elif w=="走左": show("后走左",S.turned_walk(1))
    elif w=="走右": show("后走右",S.turned_walk(-1))
    elif w=="跑左": show("后跑左",S.turned_run(1))
    elif w=="跑右": show("后跑右",S.turned_run(-1))
    elif w in ("跑接走R","跑接走L"): show(w,S.turned_run_walk(w[-1]))
    elif w in ("跑接站R","跑接站L"): show(w,S.turned_run_stop(w[-1]))
    else: show(w,S.turn_walk(float(w[1:])))
