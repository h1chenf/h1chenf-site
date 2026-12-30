"""拍片用：现在这个模型额头前垂着一小绺头发，换到试的身子上跟脸之间透光，像戴了副眼镜。拿脸和那绺头发的外包壳堵上，跟着 head 骨头走。plug.py 模型.glb 出.json"""
import sys, json, struct, numpy as np
sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__))); import importlib; T=importlib.import_module("换模型")
from scipy.spatial import ConvexHull
b=open(sys.argv[1],"rb").read(); n=struct.unpack("<I",b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[28+n:]
def acc(i):
    a=J["accessors"][i]; v=J["bufferViews"][a["bufferView"]]; c={"SCALAR":1,"VEC3":3}[a["type"]]; t={5121:np.uint8,5123:np.uint16,5125:np.uint32,5126:np.float32}[a["componentType"]]; return np.frombuffer(B,t,c*a["count"],v.get("byteOffset",0)+a.get("byteOffset",0)).reshape(-1,c)
S=T.Skel.load(sys.argv[1]); h=S.names.index("head"); P=[acc(p["attributes"]["POSITION"]).astype(float) for m in J["meshes"] if m["name"]=="m_body" for p in m["primitives"]]; f=np.concatenate(P[:2]); top=f[:,1].max(); u=np.ptp(f[:,1]); f=f[(f[:,1]>top-u*0.62)&(f[:,0]>0.55*f[:,0].max())]
f=f*np.array([1,1,1]); c=f.mean(0); f=c+(f-c)*np.array([0.99,0.98,0.95]); H=ConvexHull(f); V=(f-S.p[h])@S.r[h]/S.scale; tri=[]
for s,e in zip(H.simplices,H.equations):
    a,b_,d=V[s]; no=S.r[h].T@e[:3]; tri+= [s if np.cross(b_-a,d-a)@no<0 else s[::-1]]
json.dump(dict(v=np.round(V,5).ravel().tolist(),t=np.array(tri).ravel().tolist()),open(sys.argv[2],"w")); print(sys.argv[2],len(tri),"片",f.min(0).round(3),f.max(0).round(3))
