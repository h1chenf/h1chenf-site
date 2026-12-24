"""垂蜡檐羽：身体底形（躯干、头颈、腿、高跟靴、手臂）。尺寸从三视图量出来。"""
import numpy as np
from scipy import ndimage as ndi
from sdfkit import *
CXF, CXB, CYS, GZ = 508.5, 517.5, 450.0, 953.0      # 正视图中线、背视图中线、侧视图零点、地面行
def fz(py): return GZ-np.asarray(py,float)
def fx(px): return np.asarray(px,float)-CXF
def sy(px): return np.asarray(px,float)-CYS
def bx(px): return CXB-np.asarray(px,float)
# (py, 半宽, 前Y, 后Y)
TORSO=[(476,14,-17,17),(469,38,-35,29),(460,62,-46.5,37),(455,71,-48.5,38.5),(435,67.5,-48,36),(414,58,-46.5,30.5),(395,48.5,-45.5,25),(378,40,-45,22),(360,42,-45.5,23.5),(340,47,-46.5,27),(320,53.5,-47.5,31),(300,59,-48,34),(280,62.5,-47,36),(264,61,-43.5,36.5),(250,54,-38,36.5),(239,45,-33,36),(228,38.5,-29.5,35.5),(214,34.5,-28,35),(200,32,-28,34.5),(190,30.5,-31,33),(181,28,-34,29),(172,25,-36,23),(160,22,-37,17),(148,18,-34,11),(139,12,-26,3),(133,6,-18,-6)]
# (py, 中心X, 半宽, 前Y, 后Y) 左腿
LEG=[(424,31,14,-26,20),(436,35,27,-41,31),(450,38.5,34,-47,36.5),(463,40,36,-49,38),(480,41.5,36.5,-49.5,37.5),(500,43,35.8,-47,34.5),(530,46.6,32.4,-42,31),(565,50,28.6,-36.5,27.5),(595,51.8,25.2,-31.0,23.5),(622,54.6,23.2,-27.5,22),(645,57,23.6,-26.0,22.5),(668,59.5,22.6,-21.0,28.5),(690,61,22,-16.5,36),(710,62.5,23.4,-12.5,41.5),(733,63.3,23.2,-10.5,43.5),(757,67,18.8,-7.5,38.5),(790,71,13.4,-4.5,30),(825,73.4,10.8,-5,27),(850,74.6,11.2,-8,27.5),(866,74.6,12,-10,30)]
# (py, X, Y, 横半径, 前后半径) 左臂
ARM=[(258,64,30,9,9),(268,71,31.5,14,14),(282,78.5,33.5,18.5,18.5),(300,84.5,35,19.3,19.3),(340,95,38.5,17.8,17.3),(362,103,40,18.6,18.6),(380,110.5,40.5,19.4,20),(394,116,39.5,18.6,19.4),(412,122,36.5,16.6,17.2),(440,136.5,29,12,13),(464,152,21.5,8.9,11.2),(480,160,18,8.4,11),(493,166,16.5,9.2,11.6)]
ANK=(74.6,10.0); FOOTYAW=24.0
def foot(pts):
    """靴子局部坐标（前向距离 f、横向 s、高 z）→ 世界（左脚）。前向 = -Y 朝外转 24 度。"""
    P=np.asarray(pts,float); a=np.radians(FOOTYAW); f,s,z=P[:,0],P[:,1],P[:,2]
    return np.stack([ANK[0]+f*np.sin(a)+s*np.cos(a), ANK[1]-f*np.cos(a)+s*np.sin(a), z],1)
def sf(px): return -(np.asarray(px,float)-CYS-ANK[1])/np.cos(np.radians(FOOTYAW))  # 侧视图 x → 靴子前向距离
def mirror(P): P=np.array(P,float); P[...,0]*=-1; return P
def loft(f,rows,k=0,e=2.0,mat=0,step=2.2,flip=False,tag=None,sm=6.0):
    """rows: (z,x,y,rx,ry) → 一条竖向扫掠链。"""
    R=np.array(rows,float); C=curve(np.c_[R[:,1],R[:,2],R[:,0],R[:,3],R[:,4]],step=step)
    if sm: C=ndi.gaussian_filter1d(C,sm/step,axis=0,mode='nearest')
    P=C[:,:3].copy()
    if flip: P[:,0]*=-1
    return f.chain(P,C[:,3],C[:,4],side=(1,0,0),k=k,e=e,mat=mat,tag=tag,vert=True)
def base(arms=True, boots=True, mat=0):
    f=Field()
    loft(f,[(fz(p),0,(a+b)/2,w,(b-a)/2) for p,w,a,b in TORSO],k=0,e=2.25,mat=mat,tag='torso')
    for sg in (1,-1):
        fl=sg<0
        loft(f,[(fz(p),x,(a+b)/2,w,(b-a)/2) for p,x,w,a,b in LEG],k=10,e=2.15,mat=mat,flip=fl,tag='leg')
        m=(lambda P: mirror(P)) if fl else (lambda P: np.array(P,float))
        # 臀、胸廓、斜方、三角肌底座
        f.ellipsoid(m([33,21,fz(452)]),(32,17,36),axis=m([.12,.1,1]),k=14,mat=mat,tag='glute')
        f.ellipsoid(m([27,-18,fz(278)]),(31,17,50),axis=m([.20,.05,1]),k=20,mat=mat,tag='chest')
        f.ellipsoid(m([32,20,fz(282)]),(27,15,36),axis=m([-.15,.1,1]),k=10,mat=mat,tag='scap')
        P=curve([m([10,20,fz(222)]),m([36,20,fz(240)]),m([60,24,fz(254)]),m([74,29,fz(262)])],step=2.5); f.chain(P,lerpk(np.linspace(0,1,len(P)),[(0,13),(.5,14),(1,17)]),k=9,mat=mat,tag='trap')
        # 小腿肚、大腿前束
        f.ellipsoid(m([62,28,fz(722)]),(19,14,40),axis=m([.05,-.06,1]),k=8,mat=mat,tag='calf')
        f.ellipsoid(m([50,-22,fz(545)]),(19,15,62),axis=m([-.03,-.12,1]),k=8,mat=mat,tag='quad')
        # 膝：正中一道往前顶出来的棱（正视图给左右、侧视图给前后），上下收进腿里；外侧窄、内侧宽
        K=np.array([(449.6,584,419.4),(447.4,596,417.4),(444.8,608,415.6),(442,620,413.8),(439.6,632,411.8),(438.6,643,410.4),(438.6,652,412),(439.4,664,416.4),(439.2,678,421.4),(437.8,694,427.4),(436.8,708,432.8),(436,722,438)]); u=np.linspace(0,1,len(K)); h=lerpk(u,[(0,2),(.2,6.5),(.45,13),(.62,12),(1,3)]); f.shard(m(np.stack([CXF-K[:,0],K[:,2]-CYS+h,fz(K[:,1])],1)),(0,-1,0),m([1.,0,0]),lerpk(u,[(0,2),(.45,9),(.62,8.5),(1,2.5)]),lerpk(u,[(0,2),(.45,13.5),(.6,14),(1,2.5)]),h,h*.6,k=3.2,e=1.14,mat=mat,tag='knee')
        if arms: arm_base(f,fl,mat)
        if boots: boot_base(f,fl,mat)
    return f
def arm_base(f,fl=False,mat=0,k=5):
    R=np.array([(x,y,fz(p),rx,ry) for p,x,y,rx,ry in ARM]); C=ndi.gaussian_filter1d(curve(R,step=2.0),2.5,axis=0,mode='nearest'); P=C[:,:3]; P=mirror(P) if fl else P
    f.chain(P,C[:,3],C[:,4],side=(1,0,0),k=k,e=2.0,mat=mat,tag='arm')
    m=(lambda P: mirror(P)) if fl else (lambda P: np.array(P,float))
    f.ellipsoid(m([125,42,fz(412)]),(10,10,30),axis=m([-.42,.12,1]),k=6,mat=mat,tag='fore')
def boot_base(f,fl=False,mat=0):
    m=(lambda P: mirror(P)) if fl else (lambda P: P)
    # 鞋身：脚踝 → 脚背 → 尖头
    rows=[(sf(462.5),1.5,96,14.2,20),(sf(461.8),2.5,80,16.0,25.5),(sf(458.5),2.5,61,16.2,26.5),(sf(449.5),2.0,42,15.6,22.5),(sf(434),1.0,23,15.0,15),(sf(415),0,11,12.4,9),(sf(395),0,5.6,7.6,5.2),(sf(380),0,2.8,3.6,2.5),(sf(370),0,1.5,1.0,.9)]
    R=np.array(rows,float); C=curve(R,step=2.0); P=m(foot(C[:,:3])); a=np.radians(FOOTYAW); sd=np.array([np.cos(a),np.sin(a),0]); sd=mirror(sd) if fl else sd
    f.chain(P,C[:,3],C[:,4],side=sd,k=4,e=2.3,mat=mat,tag='boot')
    # 后跟座 + 细跟
    H=curve(np.array([(sf(475),1.5,68,12.5,11),(sf(480.5),1.5,61,13.2,14.2),(sf(480.2),1.0,53,9.6,11.6),(sf(479),0,44,5.8,9.2),(sf(477.6),0,33,4.0,7.4),(sf(478),0,20,3.6,5.3),(sf(478.6),0,12,3.5,4.5),(sf(479.2),0,3.6,3.9,4.4),(sf(479.2),0,-6,3.9,4.4)]),step=1.2); f.chain(m(foot(H[:,:3])),H[:,3],H[:,4],side=sd,k=3.5,e=2.3,mat=mat,tag='heel',vert=True)
    T=curve(np.array([(sf(445),0,10,10.5,10),(sf(434),0,9,11.6,9.4),(sf(418),0,6.5,10.8,6.8),(sf(402),0,4.2,8.2,4.4),(sf(388),0,2.6,5.0,2.8),(sf(376),0,1.4,1.4,1.4)],float),step=1.6); f.chain(m(foot(T[:,:3])),T[:,3],T[:,4],side=sd,k=4,e=3.0,mat=mat,tag='sole')
    f.sub_floor=True
def overlay_ref(V,Q,view,ref,name,box=None,k=1):
    """把模型轮廓画在参考图上（红线），对形用。"""
    from PIL import Image
    im=np.asarray(Image.open(ref+f'ref/{view}.png').convert('RGB')).astype(np.uint8); cx={'front':512-CXF,'side':512-CYS,'back':512-CXB}[view]
    s=Shot(V,Q,yaw={'front':0,'side':90,'back':180}[view],W=1024,H=1024,cx=cx,cz=GZ-512,scale=1.0,ss=3); m=s.hit
    e=np.zeros_like(m); e[1:-1,1:-1]=m[1:-1,1:-1]&~(m[:-2,1:-1]&m[2:,1:-1]&m[1:-1,:-2]&m[1:-1,2:]); big=np.asarray(Image.fromarray(im).resize((3072,3072),Image.LANCZOS)).copy(); big[e]=(255,40,40)
    r=Image.fromarray(big)
    if box: r=r.crop([int(b*3) for b in box])
    if k!=1: r=r.resize((int(r.width*k),int(r.height*k)),Image.LANCZOS)
    r.save(ref+name); return m
if __name__=='__main__':
    import time,sys; t=time.time(); f=base(); V,Q=f.mesh(1.4); print(len(V),time.time()-t); W='/home/user/work/b2/'
    from PIL import Image
    a=[]
    for v in ('front','side','back'): overlay_ref(V,Q,v,W,f'cmp_{v}.png',box=(270,60,760,965) if v!='side' else (350,60,680,965),k=.36)
    ims=[Image.open(W+f'cmp_{v}.png') for v in ('front','side','back')]; Image.fromarray(strip([np.asarray(i) for i in ims])).save(W+'cmp.png')
    N=normals(V,Q); A=ao(V,Q,N,48,800); ims=[(lambda s:s.image(clay(s,N,A)))(Shot(V,Q,yaw=y,W=420,H=900,cz=445)) for y in (0,38,90,180)]; Image.fromarray(strip(ims)).save(W+'base.png'); print(time.time()-t)
