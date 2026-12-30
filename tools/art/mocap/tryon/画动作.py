"""把一段还没进游戏的动作（.bin，一格 31 根骨头 × 7 + 两只拳头）套在模型上画出来，机位钉在根上，看得出脚滑不滑。
    python 画动作.py 模型.glb 动作.bin 出.png 格,格,格 [--色] [--后面] [--每行 8] [--中 0.0] [--宽 1.5] [--灯 前,高]
--后面 再画一排从背后看的；--中 画面正中是根前面几米；--灯 在那儿点一个小圆点（点灯那段看手够没够到）。"""
import importlib,os,sys; sys.dont_write_bytecode=True
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); SKIN=next(d for d in (os.path.join(HERE,"..",q) for q in ("reskin","换模型")) if os.path.isdir(d)); sys.path[:0]=[HERE,SKIN]; Q=importlib.import_module("量一遍"); H=importlib.import_module("画几格"); K=importlib.import_module("换模型")
BONES="root hips spine chest neck head shoulder_R uarm_R farm_R hand_R sword shoulder_L uarm_L farm_L hand_L thigh_R shin_R foot_R thigh_L shin_L foot_L skirt_F1 skirt_F2 skirt_B1 skirt_B2 skirt_R1 skirt_R2 skirt_L1 skirt_L2 toe_R toe_L".split()
def world(D):
    """每根骨头相对上一根的 → 在世界里的位置和朝向，[格, 31, 7]。"""
    S=K.Skel.load(os.path.join(SKIN,"骨架_母本.json")); assert list(S.names)==BONES; L=D[:,:217].reshape(-1,31,7).astype(float); W,G=S.fk(L[...,:3],K.mat(L[...,3:])); return np.concatenate([W,np.array([K.quat(g) for g in G])],2)
def frame(B,L,fist,tint,behind,px=190,w=1.5,high=2.0,mid=0.0,lamp=None,ss=3):
    o=[BONES.index(b) for b in B.m["joints"]]; v,M=B.pose(L[o],fist); P=px*ss; W,Hh=int(w*P),int((high+0.12)*P); I=Image.new("RGB",(W,Hh),(134,142,150)); D=ImageDraw.Draw(I); g=Hh-int(0.12*P); D.rectangle((0,g,W,Hh),fill=(92,98,106))
    h=v[:,0]-mid if not behind else v[:,2]; a=np.stack([h*P+W*0.5,g-v[:,1]*P],1); F=B.m["F"]; dep=(v[:,2] if not behind else -v[:,0])[F].mean(1)
    for k in np.argsort(dep): D.polygon([tuple(a[j]) for j in F[k]],fill=H.TINT[Q.GROUPS[B.part[k]]] if tint else (10,10,12))
    if lamp and not behind: x,y=(lamp[0]-mid)*P+W*0.5,g-lamp[1]*P; D.ellipse((x-7,y-7,x+7,y+7),fill=(255,190,60))
    return I.resize((W//ss,Hh//ss),Image.LANCZOS),v
def main(a):
    get=lambda k,d:a[a.index(k)+1] if k in a else d
    B=Q.Body(a[0]); D=np.fromfile(a[1],np.float32).reshape(-1,219); D=D[[int(x) for x in a[3].split(",")]]; L=world(D); fs=[int(x) for x in a[3].split(",")]; per=int(get("--每行",8)); lamp=[float(x) for x in get("--灯","").split(",")] if "--灯" in a else None; ims=[]
    for j,f in enumerate(fs):
        k=[frame(B,L[j],D[j,217:219],"--色" in a,b,w=float(get("--宽",1.5)),high=float(get("--高",1.95)),mid=float(get("--中",0.0)),lamp=lamp)[0] for b in ((False,True) if "--后面" in a else (False,))]; ims.append((f,k))
    w,h=ims[0][1][0].size; m=len(ims[0][1]); rows=(len(ims)+per-1)//per; C=Image.new("RGB",(w*per,(h*m+6)*rows),(24,26,28)); T=ImageDraw.Draw(C); ft=ImageFont.truetype(H.FONT,18) if H.FONT else None
    for i,(f,k) in enumerate(ims):
        x,y=i%per*w,i//per*(h*m+6)
        for j,p in enumerate(k): C.paste(p,(x,y+j*h))
        T.text((x+6,y+4),str(f),font=ft,fill=(30,34,40))
    C.save(a[2]); print(a[2],C.size)
if __name__=="__main__": main(sys.argv[1:])
