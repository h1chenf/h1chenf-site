"""白模出图：clay.py 输出.png [视角,中心x,中心py,倍率,宽,高[,俯仰] ...] [--ref] [--fast 少打几遍影子，自己看用]"""
import sys,time; from PIL import Image; from look import *; from render import *
def clayshot(S,yaw,cx,py,k,w,h,pitch=0,ss=2,ns=16,rot=True,base=(150,144,137)):
    V,Q,N,M,P,A=S; s=Shot(V,Q,yaw=yaw,pitch=pitch,W=w,H=h,cx=cx,cz=fz(py),scale=k,ss=ss); L=[(ROT(l,yaw) if rot else l,c,i,so,ca) for l,c,i,so,ca in STUDIO]; return s.image(light(s,V,Q,N,A,srgb(base),.55,.10,L,ns=ns),bg=(226,225,223))
def ROT(l,yaw): a=np.radians(yaw); c,s=np.cos(a),np.sin(a); return np.array([l[0]*c-l[1]*s,l[0]*s+l[1]*c,l[2]])      # 灯跟着机位转
if __name__=='__main__':
    t=time.time(); fast='--fast' in sys.argv; S=scene(*((1400,24) if fast else (2000,48))); ims=[]
    for q in [x for x in sys.argv[2:] if not x.startswith('--')]:
        q=[float(v) for v in q.split(',')]; y,cx,py,k,w,h=q[:6]; w,h=int(w),int(h); im=clayshot(S,y,cx,py,k,w,h,*(q[6:7] or [0]),ns=5 if fast else 16,ss=2)
        if "--ref" in sys.argv and y in (0,90,180): ims.append(refcrop({0:'front',90:'side',180:'back'}[int(y)],cx,py,k,w,h))
        ims.append(im)
    Image.fromarray(strip(ims)).save(sys.argv[1]); print(round(time.time()-t,1),'s')
