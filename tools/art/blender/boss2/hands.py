"""细长骨爪手：手背斜朝外前方，四指张开、爪尖长，拇指贴身子一侧垂下。关节位置直接在正视图和侧视图上描（两张图对不上的地方取中）。左手，右手镜像。"""
import numpy as np
from sdfkit import *
from body import *
STEEL=1; DARK=0
#   (X, Y, py, 半径)：腕根、掌指关节、第一节、第二节、爪尖
FJ={'i':[(163.5,11.5,498,2.6),(174.5,-4.5,531,3.0),(177.8,-9.0,548,2.7),(177.6,-10.4,558,2.45),(168.0,-9.0,577,.16)],
    'm':[(167.0,14.5,497,2.7),(179.0,4.5,534,3.2),(183.6,1.0,552,2.9),(184.4,-.6,563,2.6),(179.0,.6,584,.16)],
    'r':[(170.5,18.0,497,2.6),(184.0,13.5,532,3.05),(188.4,11.6,549.5,2.75),(190.4,10.6,560,2.45),(188.0,11.6,582,.16)],
    'p':[(173.0,21.5,498,2.3),(188.4,21.5,528,2.7),(193.4,22.6,543.5,2.45),(196.6,23.2,553,2.2),(200.0,22.0,574,.16)]}
TH=[(161.0,8.0,499,4.2),(158.4,2.6,517,3.9),(160.2,-1.0,533,3.3),(161.4,-1.6,553.5,.16)]
P3=lambda r: np.array([r[0],r[1],fz(r[2])],float)
AC=unit(P3(FJ['i'][1])-P3(FJ['p'][1])); DN=unit(np.array([181.5,8.8,fz(531)])-np.array([167.5,16.5,fz(496)])); AC=unit(AC-(AC@DN)*DN); OUT=np.cross(AC,DN); OUT*=np.sign(OUT[0])      # 横过手背（朝食指）、顺手往下、手背朝外
def bones(n):
    """一根手指的四段关节点和半径。"""
    R=np.array(FJ[n],float); return np.array([P3(r) for r in R]),R[:,3]
def nrm(d): v=OUT-d*(OUT@d); return unit(v)
def finger(f,m,J,r,mat,claw=3):
    """一条连续的链从掌根走到爪尖：骨节只微微鼓、带棱，不做成一颗颗圆球。"""
    for i in range(1,claw):
        a,b=J[i],J[i+1]; u=np.linspace(0,1,17); l=np.linalg.norm(b-a); d=(b-a)/l; C=a+(b-a)*u[:,None]+nrm(d)*(np.sin(u*np.pi)*.5)[:,None]; w=(r[i]*(1-u)+r[i+1]*u)*(.90+.10*np.exp(-(u*l/3.2)**2)+.12*np.exp(-((1-u)*l/3.2)**2)); f.chain(m(C),w,w*.94,side=m(AC),k=.9,e=1.3,mat=mat,tag='phalanx')
    a,b=J[claw],J[claw+1]; d=unit(b-a); p=unit(J[claw]-J[claw-1]); l=np.linalg.norm(b-a); C=curve(np.array([a-p*1.0,a+p*l*.22+nrm(p)*.7,a*.45+b*.55+nrm(d)*1.5,b]),step=.7); u=np.linspace(0,1,len(C)); w=r[claw]*1.04*(1-u**1.35)**.95+.12; f.chain(m(C),w*.86,w,side=m(AC),k=.6,e=1.35,mat=mat,tag='claw')
def palm(f,m,k=2.4):
    """掌：从腕口扁扁地铺到指根。护腕描线时也拿它当底。"""
    X=lambda x,y,p: np.array([x,y,fz(p)],float); C=curve(np.array([X(165.5,17,490),X(168.6,15.6,500),X(173.4,12.6,514),X(179.0,9.4,526),X(181.6,8.4,532)]),step=1.0); u=np.linspace(0,1,len(C)); f.chain(m(C-OUT*.9),lerpk(u,[(0,9.6),(.2,10.6),(.55,13.6),(.85,15.2),(1,14.6)]),lerpk(u,[(0,9.4),(.2,7.6),(.55,5.0),(.85,3.2),(1,2.2)]),side=m(AC),k=k,e=2.2,mat=DARK,tag='palm')
    f.ellipsoid(m(X(163.4,7.6,511)),(5.0,4.6,13),axis=m(unit(X(159,2,520)-X(164,11,500))),side=m(AC),k=2.6,mat=DARK,tag='thenar')
def hand(f,s,rng):
    m=(lambda P: P) if s>0 else mirror; palm(f,m)
    for n in FJ:
        J,r=bones(n); a,b=J[0],J[1]; C=curve(np.array([a+OUT*2.6,a*.5+b*.5+OUT*2.2,b+OUT*.2]),step=1.0); u=np.linspace(0,1,len(C)); f.chain(m(C),lerpk(u,[(0,r[0]*.8),(.5,r[1]*.62),(.86,r[1]*.86),(1,r[1]*1.0)]),k=1.5,e=1.4,side=m(AC),mat=STEEL,tag='metacarpal')
        f.ellipsoid(m(b+OUT*.4),(r[1]*1.02,r[1]*1.02,r[1]*1.7),axis=m(DN),side=m(AC),k=1.6,mat=STEEL,n=13,tag='knuckle'); finger(f,m,J,r,STEEL)
    T=np.array([P3(t) for t in TH]); r=np.array([t[3] for t in TH]); C=curve(T[:3],step=1.0); u=np.linspace(0,1,len(C)); f.chain(m(C),lerpk(u,[(0,4.4),(.45,3.5),(.58,3.9),(.8,3.0),(1,3.3)]),lerpk(u,[(0,4.0),(.45,3.2),(.58,3.6),(.8,2.8),(1,3.0)]),side=m(unit(AC*.3+np.array([1,0,0]))),k=1.4,e=1.6,mat=STEEL,tag='thumb')
    a,b=T[2],T[3]; C=curve(np.array([a+[0,0,1.0],a*.72+b*.28+[-.4,-.8,0],a*.35+b*.65+[-.3,-.9,0],b]),step=.7); u=np.linspace(0,1,len(C)); w=3.35*(1-u**1.5)**.9+.12; f.chain(m(C),w,w*.86,side=m(np.array([1.,0,0])),k=.7,e=1.4,mat=STEEL,tag='claw')
    # 指根之间的骨膜，中间往上凹
    K=[bones(n)[0] for n in 'imrp']
    for p,q in zip(K[:-1],K[1:]):
        for t,o,w in ((.02,.2,1.5),(-.42,1.2,.9)): a,b=p[1]+(p[1]-p[0])*t+OUT*o,q[1]+(q[1]-q[0])*t+OUT*o; C=curve([m(a),m((a+b)/2-DN*2.4),m(b)],step=1.0); u=np.linspace(0,1,len(C)); f.chain(C,w*(.55+.45*(2*u-1)**2),k=1.3,mat=STEEL,tag='webbing')
def sheaths(s,rng):
    """手背和指节上的骨片：掌背每根掌骨压一片长的、之间塞一片窄的；每节指骨一片，前一片的尖压住后一节的关节。"""
    from shards import feather, Bag
    G=Bag(); m=(lambda P: np.asarray(P,float)) if s>0 else mirror; k=dict(step=.6,res=.32,lam=(1.7,.85,.45),amp=(.40,.24,.12),fray=(6,.20),under=.5)
    def put(P,N,w,t,curl,rd=.55): V,Q,U,_=feather(m(P),m(N),w,w,t,np.array(t)*.5,rng,curl=curl,lower=m(AC),ridge=rd,**k); G.add(V,Q,U)
    B={n:bones(n) for n in FJ}
    for n,(J,r) in B.items():
        a,b=J[0],J[1]; h=rng.uniform(-.03,.03); c=r[1]; put([a*(.86+h)+b*(.14-h)+OUT*4.4,a*.5+b*.5+OUT*3.6,a*.12+b*.88+OUT*c*1.0,b+DN*1.0+OUT*c*.95,b+unit(J[2]-b)*6.0+nrm(unit(J[2]-b))*c*.62],OUT,[.5,c*.92,c*1.22,c*1.16,.2],[.4,1.2,1.3,1.1,.2],.34)
        for i in (1,2):
            a,b=J[i],J[i+1]; ra,rb=r[i],r[i+1]; d=unit(b-a); no=nrm(d); l=np.linalg.norm(b-a); put([a+d*l*.20+no*ra*.72,a+d*l*.55+no*ra*.70,b-d*1.2+no*rb*.90,b+unit(J[i+2]-b)*l*.26+nrm(unit(J[i+2]-b))*rb*.62],no,[ra*.5,ra*.98,rb*1.18,.2],[.4,.8,1.05,.2],.42)
        a,b=J[3],J[4]; d=unit(b-a); no=nrm(d); q=r[3]; put([a+d*3.0+no*q*.86,a*.62+b*.38+no*(q*.62+1.0),a*.30+b*.70+no*1.3],no,[q*.6,q*.56,.15],[.5,.6,.1],.3)
    for p,q in zip('imr','mrp'):      # 掌骨缝里的窄片
        a=(B[p][0][0]+B[q][0][0])/2; b=(B[p][0][1]+B[q][0][1])/2; t0,t1=rng.uniform(.16,.34),rng.uniform(.78,.9); put([a*(1-t0)+b*t0+OUT*3.8,(a+b)/2+OUT*2.6,a*(1-t1)+b*t1+OUT*1.2],OUT,[.3,1.35,.2],[.3,.8,.2],.2)
    T=np.array([P3(t) for t in TH]); no=unit(np.array([-.25,-1.0,.1])*.8+OUT*.45)
    put([T[0]*.8+T[1]*.2+no*3.2,T[0]*.4+T[1]*.6+no*3.0,T[1]+no*3.0,T[1]*.66+T[2]*.34+no*2.2],no,[1.0,3.1,3.6,.3],[.5,1.2,1.2,.2],.35); put([T[1]*.72+T[2]*.28+no*2.4,T[1]*.35+T[2]*.65+no*2.3,T[2]+no*2.7,T[2]*.70+T[3]*.30+no*1.9],no,[1.5,2.7,3.2,.3],[.5,.9,1.1,.2],.4)
    return G
if __name__=='__main__':
    import time; from PIL import Image; t=time.time(); rng=np.random.default_rng(5); f=Field(); arm_base(f,False,0); f.mark(); hand(f,1,rng); V,Q=f.mesh(.35,lo=(130,-30,fz(605)),hi=(215,50,fz(455))); v,q,_=sheaths(1,rng).get(); Q=np.vstack([Q,q+len(V)]); V=np.vstack([V,v]); print(len(V),time.time()-t); N=normals(V,Q); A=ao(V,Q,N,64,1000,bias=.25)
    ims=[]
    for y in (0,45,90,180,-90):
        a=np.radians(y); cx=np.array([176,12,0])@np.array([np.cos(a),np.sin(a),0]); s=Shot(V,Q,yaw=y,W=400,H=700,cx=cx,cz=fz(540),scale=6); ims.append(s.image(clay(s,N,A)))
    Image.fromarray(strip(ims)).save('/home/user/work/b2/hand.png'); print(time.time()-t)
