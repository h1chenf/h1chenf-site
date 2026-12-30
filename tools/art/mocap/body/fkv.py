"""BVH 一次算完所有格（向量化）。load(path) -> names, P(n,J,3) 米, R(n,J,3,3)；Y 朝上。"""
import numpy as np
from bvh import BVH
U=0.0254/0.45     # CMU 的单位换成米
def rot(ax,deg):
    a=np.radians(deg); c,s=np.cos(a),np.sin(a); z=0*a; o=z+1
    m={'X':[o,z,z,z,c,-s,z,s,c],'Y':[c,z,s,z,o,z,-s,z,c],'Z':[c,-s,z,s,c,z,z,z,o]}[ax]
    return np.stack(m,-1).reshape(-1,3,3)
def load(path):
    b=BVH(path); n=b.n; J=len(b.names); P=np.zeros((n,J,3)); R=np.zeros((n,J,3,3)); c=0
    for k in range(J):
        L=np.tile(np.eye(3),(n,1,1)); pos=np.tile(b.offset[k],(n,1)).astype(float)
        for cn in b.chan[k]:
            v=b.data[:,c]; c+=1
            if cn.endswith('position'):
                j='XYZ'.index(cn[0]); pos[:,j]=v if b.parent[k]<0 else pos[:,j]+v
            else: L=L@rot(cn[0],v)
        p=b.parent[k]
        if p<0: P[:,k],R[:,k]=pos,L
        else: P[:,k]=P[:,p]+np.einsum('nij,nj->ni',R[:,p],pos); R[:,k]=R[:,p]@L
    return b,P*U,R
