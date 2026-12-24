"""手：掌背朝外、四指自然垂着往里收一点，拇指贴身前垂下；腕口两道斜箍。关节在正、侧、后三张图上描（两张图对不上的地方取中），
筋纹和明暗由 build.arms 从图上取。左手，右手镜像。绑骨时每根手指是单独的一串，可以直接弯。"""
import numpy as np
from scipy import ndimage as ndi
from sdfkit import *
from body import *
BONE=2; STEEL=1; DARK=0; DX,DP=-4.0,3.0      # 正视图上的手比后视图靠外、靠上，取中
#   (X, Y, py, 半径)：掌根、掌指关节、第一节、第二节、指尖
FJ={'i':[(170.0,5.0,500,4.6),(187.0,-7.5,531,4.7),(195.4,-12.0,550,4.0),(198.6,-13.2,563.5,3.4),(200.6,-13.0,580,.5)],
    'm':[(171.5,10.0,499,4.7),(189.0,-.5,530,4.9),(195.0,-4.2,551,4.15),(193.8,-4.4,567,3.5),(188.4,-2.6,585,.5)],
    'r':[(172.0,15.0,499,4.7),(189.0,8.6,531.5,4.7),(193.0,6.8,551,4.0),(190.2,7.4,566,3.4),(183.6,9.6,581.5,.5)],
    'p':[(171.0,20.0,500,4.3),(186.4,17.6,534,4.2),(188.6,19.2,550,3.5),(185.2,20.2,562.5,3.0),(177.4,20.8,575,.45)]}
TH=[(165.0,3.0,501,5.6),(165.8,-4.4,518,5.0),(166.4,-7.8,534,4.6),(166.0,-8.6,553,1.4)]
P3=lambda r: np.array([r[0]+DX,r[1],fz(r[2]+DP)],float)
AC=unit(P3(FJ['i'][1])-P3(FJ['p'][1])); DN=unit(P3(FJ['m'][1])-np.array([169.0+DX,13.0,fz(499+DP)])); AC=unit(AC-(AC@DN)*DN); OUT=np.cross(AC,DN); OUT*=np.sign(OUT[0])      # 横过手背（朝食指）、顺手往下、手背朝外
def bones(n):
    """一根手指的五个关节点和半径。"""
    R=np.array(FJ[n] if n!='t' else TH,float); return np.array([P3(r) for r in R]),R[:,3]
def nrm(d): v=OUT-d*(OUT@d); return unit(v)
def finger(f,m,J,r,k0=1.6):
    """掌骨到指尖一条连续的链：节节之间收一点、关节处鼓一点，最后一节收成尖。"""
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(J,axis=0),axis=1))]; C=curve(J,step=.7); d=np.linalg.norm(C[:,None]-J[None],axis=2); i=[int(np.argmin(d[:,j])) for j in range(len(J))]; t=np.interp(np.arange(len(C)),i,s)
    w=np.interp(t,s[:-1],r[:-1]); a=np.zeros(len(C))
    for j in range(1,len(J)-1): a+=np.exp(-((t-s[j])/(r[j]*.95))**2)
    w=w*(.93+.08*np.minimum(a,1)); u=np.clip((t-s[-2])/(s[-1]-s[-2]),0,1); w=np.where(t>s[-2],r[-2]*1.02*(1-u**1.9)**.72*(1-.22*u)+.25*u,w); f.chain(m(C),w*.96,w*.92,side=m(AC),k=k0,e=2.0,mat=DARK,tag='finger')
    for j in range(1,len(J)-1):      # 关节背上顶出来的骨头
        d=unit(J[j+1]-J[j-1]); f.ellipsoid(m(J[j]+nrm(d)*r[j]*.42),(r[j]*.62,r[j]*.62,r[j]*(1.15 if j==1 else .95)),axis=m(d),side=m(AC),k=2.2,mat=DARK,n=11,tag='knuckle')
def palm(f,m,k=2.4):
    """掌：四根掌骨并排，中间填平。护腕描线时也拿它当底。"""
    X=lambda x,y,p: P3((x,y,p)); C=curve(np.array([X(167.5,15,488),X(169.4,13.5,500),X(177,9.5,514),X(184,6.2,526),X(187.4,5.0,532)]),step=1.0); u=np.linspace(0,1,len(C)); f.chain(m(C-OUT*.8),lerpk(u,[(0,11.0),(.25,11.8),(.6,14.2),(.88,15.6),(1,14.8)]),lerpk(u,[(0,8.8),(.25,7.6),(.6,5.6),(.88,4.2),(1,3.0)]),side=m(AC),k=k,e=2.3,mat=DARK,tag='palm')
    f.ellipsoid(m(X(166.5,1.5,511)),(5.6,5.2,14),axis=m(unit(X(166.0,-4,522)-X(167,7,500))),side=m(AC),k=4,mat=DARK,tag='thenar'); f.ellipsoid(m(X(174.5,19.5,514)),(4.6,4.4,13),axis=m(DN),side=m(AC),k=3.5,mat=DARK,tag='hypo')
def cuff(f,m):
    """腕口两道箍：上面一道是小臂骨甲的边，外侧偏前拖下来一个尖舌；下面一道细一些，斜着绕过去。"""
    c=np.array([170.8+DX,15.0]); a=np.radians(np.linspace(-180,180,73)); g=lambda K: ndi.gaussian_filter1d(np.interp(np.degrees(a),*zip(*K))[:-1],1.7,mode='wrap')[np.r_[0:72,0]]
    for lo,rx,ry,hz,th,mat,fl in ((g([(-180,494),(-135,492.5),(-90,493),(-62,499),(-38,507),(-16,500.5),(0,498),(45,494.5),(90,494),(135,494),(180,494)]),11.2,14.6,g([(-180,4.4),(-90,4.6),(-38,7.4),(0,5.4),(90,4.6),(180,4.4)]),1.6,BONE,1.0),(g([(-180,500),(-90,501),(-38,511),(0,507.5),(90,503),(180,500)]),10.2,13.4,2.3*np.ones(73),1.5,STEEL,.6)):
        P=np.stack([c[0]+(rx+fl)*np.cos(a),c[1]+(ry+fl)*np.sin(a),fz(lo+1.0-hz)],1); f.chain(m(P),hz,np.full(73,th),side=(0,0,1),k=1.0,e=1.7,mat=mat,tag='cuff')
        Q=P.copy(); Q[:,2]-=hz*.86; Q[:,:2]=c+(Q[:,:2]-c)*1.05; f.chain(m(Q),np.full(73,1.05),k=.8,mat=mat,tag='cuff')
def hand(f,s,rng=None):
    m=(lambda P: P) if s>0 else mirror; palm(f,m); cuff(f,m)
    for n in FJ: finger(f,m,*bones(n))
    finger(f,m,*bones('t'),k0=2.4)
if __name__=='__main__':
    import time; from PIL import Image; t=time.time(); f=Field(); arm_base(f,False,0); f.mark(); hand(f,1); V,Q=f.mesh(.35,lo=(130,-30,fz(605)),hi=(215,50,fz(455))); print(len(V),time.time()-t); N=normals(V,Q); A=ao(V,Q,N,64,1000,bias=.25)
    ims=[]
    for y in (0,45,90,180,-90):
        a=np.radians(y); cx=np.array([176,8,0])@np.array([np.cos(a),np.sin(a),0]); s=Shot(V,Q,yaw=y,W=400,H=700,cx=cx,cz=fz(540),scale=6); ims.append(s.image(clay(s,N,A)))
    Image.fromarray(strip(ims)).save('/home/user/work/b2/hand.png'); print(time.time()-t)
