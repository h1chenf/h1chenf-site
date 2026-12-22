"""细长骨爪手：掌骨、指节、爪尖都单独成形，指节处鼓、指骨中段收，外面套一圈骨质腕甲。左手，右手镜像。"""
import numpy as np
from sdfkit import *
from body import *
STEEL=1; DARK=0
W0=np.array([166.0,16.5,GZ-494.0]); 
DN=unit(np.array([.20,-.10,-1.0])); FW=unit(np.array([.10,-1.0,.08])-np.dot([.10,-1.0,.08],DN)*DN); OUT=np.cross(FW,DN); OUT*=np.sign(OUT[0])   # 往下、往前(食指侧)、手背朝外
def H(a,b,c): return W0+DN*a+FW*b+OUT*c      # a 沿手往下，b 往食指侧，c 往手背
#        掌指关节(a,b,c)  三节长度  根部角(往前张)  每节向掌心弯
FG={'i':((36,13.0,1.5),(19.0,13.5,15.5),(.20),(.06,.20,.12),2.55),'m':((39,4.6,2.6),(21.0,15.0,17.5),(.05),(.00,.16,.16),2.75),'r':((37.5,-3.8,2.2),(19.5,14.0,16.5),(-.06),(.02,.22,.18),2.6),'p':((33.5,-11.6,.6),(16.0,11.5,14.0),(-.20),(.04,.26,.16),2.3)}
def fingers(f,m,rng,mat=STEEL):
    for n,(k0,ln,sp,bd,r) in FG.items():
        p=H(*k0); ang=0; d=unit(DN+FW*sp); J=[p]
        f.chain(np.array([m(H(3,k0[1]*.42,k0[2]*.4)),m(H(k0[0]*.5,k0[1]*.78,k0[2]+.4)),m(p)]),np.array([2.3,1.75,r]),k=1.0,mat=mat,tag='metacarpal')
        for i,l in enumerate(ln):
            ang+=bd[i]*1.35; dd=unit(d*np.cos(ang)-OUT*np.sin(ang)); q=J[-1]+dd*l; J.append(q)
        for i in range(3):
            a,b=J[i],J[i+1]; rr=r*(1-.13*i); dd=unit(b-a)
            if i<2:
                u=np.linspace(0,1,15); C=a+(b-a)*u[:,None]; R=rr*(.70+.34*np.exp(-(u/.16)**2)+.30*np.exp(-((1-u)/.15)**2)); f.chain(m(C),R*1.02,R*.92,side=m(FW),k=.35,mat=mat,tag='phalanx')
                f.ellipsoid(m(b+OUT*.5),(rr*1.02,rr*1.0,rr*1.05),axis=m(dd),side=m(FW),k=.35,mat=mat,n=13,tag='knuckle')
                f.chain(np.array([m(a+dd*l*0+dd*1.5+OUT*rr*.72),m((a+b)/2+OUT*rr*.62),m(b-dd*1.0+OUT*rr*.85)]),np.array([.75,.5,.8]),k=.4,mat=mat,tag='ridge')
            else:   # 爪
                C=curve([a-dd*1,a+dd*4+OUT*.5,a+dd*10+OUT*.3,b-OUT*2.2],step=.8); u=np.linspace(0,1,len(C)); f.chain(m(C),rr*1.02*(1-u)**.62+.14,rr*.86*(1-u)**.62+.14,side=m(FW),k=.35,e=1.6,mat=mat,tag='claw')
        f.ellipsoid(m(p+OUT*.6),(r*1.18,r*1.1,r*1.2),axis=m(d),side=m(FW),k=.5,mat=mat,n=13,tag='knuckle')
    # 拇指：从虎口前侧斜着垂下
    J=[H(9,7.5,-1.5),H(21,17.0,-5.5),H(37,21.0,-9.0),H(54,20.0,-10.5)]
    f.chain(m(curve(J[:2],step=1.0)),lerpk(np.linspace(0,1,len(curve(J[:2],step=1.0))),[(0,3.2),(.6,2.6),(1,2.8)]),k=1.4,mat=mat,tag='thumb')
    u=np.linspace(0,1,15); C=J[1]+(J[2]-J[1])*u[:,None]; f.chain(m(C),2.75*(.70+.34*np.exp(-(u/.16)**2)+.30*np.exp(-((1-u)/.15)**2)),k=.4,mat=mat,tag='thumb'); f.ellipsoid(m(J[2]),(2.6,2.5,2.7),axis=m(unit(J[2]-J[1])),k=.35,mat=mat,n=13,tag='knuckle')
    C=curve([J[2],J[2]*.5+J[3]*.5+FW*.8,J[3]-FW*1.0],step=.8); u=np.linspace(0,1,len(C)); f.chain(m(C),2.5*(1-u)**.6+.14,2.1*(1-u)**.6+.14,side=m(OUT),k=.35,e=1.6,mat=mat,tag='claw')
def hand(f,s,rng):
    m=(lambda P: P) if s>0 else mirror
    f.ellipsoid(m(H(18,1.0,-.6)),(12.2,4.6,21),axis=m(DN),side=m(FW),k=2.2,mat=DARK,tag='palm')
    f.ellipsoid(m(H(5,0,0)),(9.4,6.8,12),axis=m(DN),side=m(FW),k=3,mat=DARK,tag='wrist')
    f.ellipsoid(m(H(14,9.5,-3.0)),(5.2,4.4,13),axis=m(unit(DN+FW*.45-OUT*.2)),side=m(FW),k=2.5,mat=DARK,tag='thenar')
    fingers(f,m,rng)
    # 掌背骨膜
    for a,b in (((37,13,2),(39,4.6,3)),((39,4.6,3),(37.5,-3.8,2.6)),((37.5,-3.8,2.6),(33.5,-11.6,1)),((20,8,4),(24,0,4.6)),((24,0,4.6),(18,-6,4))):
        C=curve([m(H(*a)),m((H(*a)+H(*b))/2-DN*2.2),m(H(*b))],step=1.0); u=np.linspace(0,1,len(C)); f.chain(C,1.35*(.5+.5*(2*u-1)**2),k=1.2,mat=STEEL,tag='webbing')
    # 腕甲：两道扭在一起的骨环 + 朝手背伸出的盾尖
    t=np.linspace(0,2*np.pi,49)
    for a0,amp,r,ph,rx,ry in ((-4.5,1.6,2.3,0.4,13.6,10.4),(1.8,2.2,1.9,2.2,13.2,9.8)):
        C=np.array([H(a0+amp*np.sin(2*x+ph),rx*np.cos(x),ry*np.sin(x)) for x in t]); f.chain(m(C),r*(1+.18*np.sin(3*t+ph)),k=1.0,mat=2,tag='cuff')
    C=curve([H(-7,1,9.4),H(2,1,8.6),H(11,.6,5.8),H(20,0,4.3)],step=1.0); u=np.linspace(0,1,len(C)); f.chain(m(C),lerpk(u,[(0,5.0),(.35,7.0),(.7,3.8),(1,.4)]),lerpk(u,[(0,1.8),(.5,1.6),(1,.3)]),side=m(FW),k=.9,e=1.5,mat=2,tag='shield')
    for b,c,l,db in ((13.8,2,7,.5),(-13.6,1,8,-.5),(6,10.4,5,.2),(-7,10,6,-.2)):
        a=H(-5,b,c); d=unit(-DN*.9+FW*db+OUT*.25); C=curve([a-d*2,a,a+d*l],step=.8); u=np.linspace(0,1,len(C)); f.chain(m(C),1.5*(1-u)**.8+.15,k=1.2,mat=2,tag='spur')
if __name__=='__main__':
    import time; from PIL import Image; t=time.time(); rng=np.random.default_rng(5); f=Field(); arm_base(f,False,0); f.mark(); hand(f,1,rng); V,Q=f.mesh(.35,lo=(130,-30,fz(605)),hi=(215,50,fz(455))); print(len(V),time.time()-t); N=normals(V,Q); A=ao(V,Q,N,64,1000,bias=.25)
    ims=[]
    for y in (0,45,90,180,-90):
        a=np.radians(y); cx=np.array([176,12,0])@np.array([np.cos(a),np.sin(a),0]); s=Shot(V,Q,yaw=y,W=380,H=640,cx=cx,cz=fz(530),scale=4.4); ims.append(s.image(clay(s,N,A)))
    Image.fromarray(strip(ims)).save('/home/user/work/b2/hand.png'); print(time.time()-t)
