#!/usr/bin/env python3
"""不开引擎，快看一件烘好的：glance.py 套名 中心x,y,z 视野 出图.png [--yaw 朝右转多少度] [--pitch] [--size 宽x高] [--mode 0 打光/1 固有色/2 法线朝光/3 只看模型/4 湿/5 遮蔽] [--sun 数] [--amb 数]
yaw 0 = 正面看过去；yaw 70 = 绕到右边去看朝右的面。一两秒一张，看料子、看接缝用，不算交的图。"""
import sys, json, struct, argparse, ctypes as C, numpy as np, os
from PIL import Image
import cpu
q=argparse.ArgumentParser(); q.add_argument('name'); q.add_argument('at'); q.add_argument('view',type=float); q.add_argument('out'); q.add_argument('--yaw',type=float,default=0); q.add_argument('--pitch',type=float,default=3.2); q.add_argument('--size',default='1200x900'); q.add_argument('--mode',default='0'); q.add_argument('--sun',type=float,default=9.0); q.add_argument('--amb',type=float,default=0.9); q.add_argument('--kit',default=os.environ.get('TAPER_PROPS','/tmp/taper-props')+'/kit'); a=q.parse_args([' '+x if x[:1]=='-' and x[1:2].isdigit() else x for x in sys.argv[1:]])
here=os.path.dirname(os.path.abspath(__file__)); so=os.environ.get('TAPER_PROPS','/tmp/taper-props')+'/glance.so'
if not os.path.exists(so) or os.path.getmtime(so)<os.path.getmtime(here+'/glance.cpp'): os.system(f'g++ -std=c++20 -O3 -march=native -fopenmp -shared -fPIC -o {so} {here}/glance.cpp')
raw=open(f'{a.kit}/models/{a.name}.glb','rb').read(); jl=struct.unpack('<I',raw[12:16])[0]; j=json.loads(raw[20:20+jl]); B=raw[28+jl:]
def acc(i):
    s=j['accessors'][i]; v=j['bufferViews'][s['bufferView']]; n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[s['type']]; dt={5126:np.float32,5123:np.uint16,5125:np.uint32,5121:np.uint8,5122:np.int16,5120:np.int8}[s['componentType']]
    o=v.get('byteOffset',0)+s.get('byteOffset',0); st=v.get('byteStride',0); w=np.dtype(dt).itemsize*n; k=s['count']
    x=np.frombuffer(B,np.uint8,(st or w)*(k-1)+w,o); x=np.lib.stride_tricks.as_strided(x,(k,w),(st or w,1)).copy().view(dt).reshape(k,n).astype(np.float32)
    if s.get('normalized'): x=np.maximum(x/{np.int8:127,np.int16:32767,np.uint8:255,np.uint16:65535}[dt],-1)
    return x
V=[];N=[];T=[];U=[];F=[];b=0
for nd in j['nodes']:
    if 'mesh' not in nd: continue
    for p in j['meshes'][nd['mesh']]['primitives']:
        m=j['materials'][p['material']]['name'] if 'material' in p else ''
        A=p['attributes']; v=acc(A['POSITION'])+np.float32(nd.get('translation',[0,0,0])); k=len(v)
        if 'TEXCOORD_0' not in A: continue
        V.append(v); N.append(acc(A['NORMAL'])); T.append(acc(A['TANGENT']) if 'TANGENT' in A else np.tile(np.float32([1,0,0,1]),(k,1))); U.append(acc(A['TEXCOORD_0'])); F.append(acc(p['indices']).reshape(-1,3).astype(np.int32)+b); b+=k
V,N,T,U,F=[np.ascontiguousarray(np.concatenate(x)) for x in (V,N,T,U,F)]
tx=[np.ascontiguousarray(np.asarray(Image.open(f'{a.kit}/tex/{a.name}_{k}').convert('RGB'))) for k in ('alb.jpg','nor.png','arm.jpg')]; th,tw=tx[0].shape[:2]
tx=[t if t.shape[:2]==(th,tw) else np.ascontiguousarray(np.asarray(Image.fromarray(t).resize((tw,th)))) for t in tx]
W,H=map(int,a.size.split('x')); at=np.float32(list(map(float,a.at.split(',')))); half=np.tan(np.radians(10)); D=a.view/2/half; y,p=np.radians(a.yaw),np.radians(a.pitch)
back=np.float32([np.sin(y)*np.cos(p),np.sin(p),np.cos(y)*np.cos(p)]); fwd=-back; right=np.float32([np.cos(y),0,-np.sin(y)]); up=np.cross(right,fwd).astype(np.float32); eye=(at+back*D).astype(np.float32)
L=C.CDLL(so); fp=np.ctypeslib.ndpointer(np.float32,flags='C'); ip=np.ctypeslib.ndpointer(np.int32,flags='C'); up_=np.ctypeslib.ndpointer(np.uint8,flags='C')
L.look.argtypes=[C.c_int,fp,fp,fp,fp,C.c_int,ip,up_,up_,up_,C.c_int,C.c_int,fp,fp,fp,fp,C.c_float,C.c_int,C.c_int,fp,C.c_float,C.c_float,C.c_int,fp]
outs=[]
for m in map(int,a.mode.split(',')):
    o=np.zeros((H,W),np.float32); L.look(len(V),V,N,T,U,len(F),F,*tx,tw,th,eye,right.astype(np.float32),up,fwd.astype(np.float32),half,W,H,np.float32([0.45,0.55,-0.70]),a.sun,a.amb,m,o)
    bg=o<0; g=np.power(np.clip(o,0,1),1/2.2) if m in (0,1,3) else np.clip(o,0,1); g[bg]=0.62; outs.append((g*255).astype(np.uint8))
Image.fromarray(np.concatenate(outs,1)).save(a.out); print(a.out,len(F),'三角',tw)
