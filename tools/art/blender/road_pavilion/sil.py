# sil.py 出图.jpg 名=a.glb …：把模型按游戏镜头投成黑影子，几个并一张，只看形
import sys, json, struct, math
import numpy as np
from PIL import Image, ImageDraw
def tris(path):
    b=open(path,'rb').read(); jl=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+jl]); o=20+jl+8; B=b[o:]
    CT={5120:'b',5121:'B',5122:'<h',5123:'<H',5125:'<I',5126:'<f'}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
    def acc(i):
        a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; dt=np.dtype(CT[a['componentType']]); n=NC[a['type']]; st=v.get('byteStride',0) or dt.itemsize*n; off=v.get('byteOffset',0)+a.get('byteOffset',0)
        if st==dt.itemsize*n: return np.frombuffer(B,dt,a['count']*n,off).reshape(-1,n)
        raw=np.frombuffer(B,np.uint8,st*(a['count']-1)+dt.itemsize*n,off); return np.array([np.frombuffer(raw[k*st:k*st+dt.itemsize*n].tobytes(),dt) for k in range(a['count'])])
    out=[]
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        t=np.array(nd.get('translation',[0,0,0]),float)
        for pr in j['meshes'][nd['mesh']]['primitives']:
            V=acc(pr['attributes']['POSITION']).astype(float)+t; I=acc(pr['indices']).reshape(-1,3); out.append(V[I])
    return np.concatenate(out)
W,H=960,540; CX,EY,DZ=0.24,4.98,39.7; f=(H/2)/math.tan(math.radians(10)); tilt=0.055
def proj(P):
    x=P[...,0]-CX; y=P[...,1]-EY; z=DZ-P[...,2]; c,s=math.cos(tilt),math.sin(tilt); y2=y*c+z*s; z2=z*c-y*s
    return np.stack([W/2+f*x/z2, H/2-f*y2/z2+0.0],-1), z2
def draw(path,label):
    im=Image.new('L',(W,H),142); d=ImageDraw.Draw(im); g,_=proj(np.array([[0,0,0.0]])); gy=g[0,1]
    d.rectangle((0,gy,W,H),fill=70)
    T=tris(path); p,z=proj(T); zz=z.mean(1); o=np.argsort(-zz)
    for i in o:
        s=int(np.clip(8+(zz[i]-41.2)*14,6,95)); d.polygon([tuple(q) for q in p[i]],fill=s)
    h,_=proj(np.array([[-0.95-0.2,1.75,0],[-0.95+0.2,0,0.0]])); d.rectangle((h[0,0],h[0,1],h[1,0],h[1,1]),fill=0)
    d.text((8,8),label,fill=255); return im
if __name__=='__main__':
    items=[a.split('=',1) for a in sys.argv[2:]]; n=len(items); cols=2; rows=(n+1)//2
    o=Image.new('L',(W*cols+8,(H+8)*rows),255)
    for k,(l,p) in enumerate(items): o.paste(draw(p,l),((k%cols)*(W+8),(k//cols)*(H+8)))
    o.save(sys.argv[1],quality=90)
