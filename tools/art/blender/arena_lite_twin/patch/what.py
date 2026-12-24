"""画面上某一点打到的是哪一件、在哪。what.py 镜头横移 x,y [x,y...]（按 1920×1080 数）"""
import sys,pickle,types,numpy as np
sys.path.insert(0,'/home/user/h1chenf-site/tools/art/blender/twin_hall'); import plan as p, shrine
from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
W='/home/user/work/twin/lite/'; sh=pickle.load(open(W+'sheets.pkl','rb')); bars=pickle.load(open(W+'条色.pkl','rb')); N=[];S=rs.EmbreeScene()
for s,_ in sh:
    for n,V,T,uv in s:
        if len(T) and n not in bars: TriangleMesh(S,V.astype(np.float32),T.astype(np.int32)); N.append(n)
for n,(V,T,C) in bars.items(): TriangleMesh(S,V.astype(np.float32),T.astype(np.int32)); N.append(n)
dx=float(sys.argv[1]); E=p.CAM+[dx,0,0]
for a in sys.argv[2:]:
    x,y=map(float,a.split(',')); u,v=x*1344/1920,y*1344/1920+6; d=p.ray(u,v) if callable(p.ray) else None; d=np.asarray(d,float).ravel()[:3]; d/=np.linalg.norm(d); r=S.run(E[None].astype(np.float32),d[None].astype(np.float32),output=True); g=int(r['geomID'][0]); t=float(r['tfar'][0]); q=E+d*t; print(a,N[g] if g>=0 else '空',round(t,1),q.round(1)); 
    for i,T in enumerate(shrine.AT): M=np.array(T); print('   门',i,(np.linalg.inv(M[:3,:3])@(q-M[:3,3])).round(1)) if g>=0 and abs(q[0])>5 and (q[0]>0)==(i==0) else 0
