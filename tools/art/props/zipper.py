#!/usr/bin/env python3
"""从存着的格子里找“拉链”：正面看过去，一排一排两三格大的小坑，近看是一串黑点。zipper.py 存档.bin …"""
import sys, numpy as np, struct
from scipy import ndimage as nd
for p in sys.argv[1:]:
    f=open(p,'rb'); head=f.read(28); ox,oy,oz,h=struct.unpack('<4f',head[:16]); nx,ny,nz=struct.unpack('<3i',head[16:])
    a=np.memmap(p,np.float32,'r',28,(nz,ny,nx))
    dep=np.full((ny,nx),np.nan,np.float32); left=np.ones((ny,nx),bool)
    for k in range(nz-1,-1,-1):                      # 从前往后，头一次碰到实的
        s=a[k]<0; new=s&left; dep[new]=k; left&=~s
        if k%80==0 and not left.any(): break
    d=np.where(np.isnan(dep),0,dep)
    pit=nd.grey_closing(d,size=(5,5))-d              # 五格以内的窄坑
    m=(pit>1.0)&~np.isnan(dep); lab,n=nd.label(m,np.ones((3,3)))
    if n==0: print(p.split('/')[-1],'没有'); continue
    area=nd.sum(m,lab,range(1,n+1)); c=np.array(nd.center_of_mass(m,lab,range(1,n+1))); small=c[(area<=14)]
    # 一排：每个小坑找十格以内的邻居，连成串，串里六个以上、排得直的才算
    from scipy.spatial import cKDTree
    import collections
    t=cKDTree(small); par=list(range(len(small)))
    def F(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    for i,j in t.query_pairs(9): par[F(i)]=F(j)
    g=collections.defaultdict(list)
    for i in range(len(small)): g[F(i)].append(i)
    out=[]
    for v in g.values():
        if len(v)<7: continue
        q=small[v]; q0=q.mean(0); u,s_,vt=np.linalg.svd(q-q0); wide=s_[1]/np.sqrt(len(v)); long_=np.ptp((q-q0)@vt[0])
        if wide<2.2 and long_>30: out.append((len(v),long_*h,ox+q0[1]*h,oy+q0[0]*h))
    out.sort(reverse=True); print(p.split('/')[-1],f'格 {h*100:.1f} 厘米，小坑 {len(small)} 个，拉链 {len(out)} 条')
    for o in out[:12]: print('    %d 个，长 %.2f 米，在 x %.2f y %.2f'%o)
