"""哪几块要换。(件, 材质, 在备好的高面里并进了哪一件, 哪一块（世界坐标）, 离新面多远就删旧的（None 不删）, 离旧面多远就补新的（None 不补）, 接口往外多接几圈)"""
import sys, numpy as np
sys.path.insert(0,'/home/user/h1chenf-site/tools/art/blender/twin_hall')
import plan as p, shrine
from kit import A
CAPS=np.array([p.world(A(6.05,-.45,34.2)),p.world(A(7.5,.5,30.8)),p.world(A(-4.9,.1,33.2))]).reshape(-1,3); CAPS=np.r_[CAPS,CAPS*[-1,1,1]]
def caps(g): return np.any([(np.hypot(*(g[:,:2]-q[:2]).T)<1.75)&(g[:,2]>q[2]-6)&(g[:,2]<q[2]+4.8) for q in CAPS],0)
MORE=np.array([p.world(A(-1.6,-.1,39.4)),p.world(A(2.6,0,46.5))]).reshape(-1,3); MORE=np.r_[MORE,MORE*[-1,1,1]]
def more(g): return np.any([(np.hypot(*(g[:,:2]-q[:2]).T)<1.8)&(g[:,2]>q[2]-7.5)&(g[:,2]<q[2]+5) for q in MORE],0)
def pool(g):
    r=np.zeros(len(g),bool)
    for T in shrine.AT: I=np.linalg.inv(np.array(T)); L=g@I[:3,:3].T+I[:3,3]; r|=(L[:,0]>.2)&(L[:,0]<7.6)&(L[:,1]>-14.6)&(L[:,1]<-7.2)&(L[:,2]>2.0)&(L[:,2]<6.6)
    return r
def veil(g): x=np.abs(g[:,0]); return ((x>23)&(g[:,2]>25))|((x>19)&(g[:,2]>8)&(g[:,2]<25))
def lone(g): x=np.abs(g[:,0]); return (x>12)&(x<19.95)&(g[:,1]>30)&(g[:,2]>4)&(g[:,2]<14)
def world_tris(q):
    V2,F2,o=[],[],0
    for m,x in q.meshes:
        V,Q,T,_=m.arrays(); F=np.vstack([T,Q[:,[0,1,2]],Q[:,[0,2,3]]]) if len(Q) else T
        for X in q.at or [np.eye(4)]: X=np.array(X); V2.append(V@X[:3,:3].T+X[:3,3]); F2.append(F+o); o+=len(V)
    return np.vstack(V2),np.vstack(F2)
REG=[('蜡_塔','蜡','高_1',caps,.07,None,0),('蜡_塔','蜡','高_1',more,.004,.004,2),('蜡_外','蜡','高_7',pool,.004,.004,4),('蜡帘','帘','高_1',veil,None,.05,3),('蜡帘','帘','高_1',lone,.004,.004,2)]
