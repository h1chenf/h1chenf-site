"""骨冠：一圈贴着头的骨壳（参数面片：骨肋起脊、肋间挖孔、上沿参差、下沿压成 V 形眉棱），插长短骨刺；壳里是一颗暗色的颅。
极坐标 a：0 正前，+90 角色左（+X），180 正后。"""
import numpy as np
from scipy import ndimage as ndi
from sdfkit import *
from body import *
from shards import *
BONE=2
# 头壳外形：(py, 半宽, 前Y, 后Y)，上面收成矮穹顶
SHELL=[(196,29.0,-47.5,31),(182,29.8,-49.5,33),(172,30.8,-51.5,34.5),(160,31.6,-52.5,34.5),(150,31.6,-52.6,33),(143,30.6,-51.5,30.5),(138,27.0,-46.5,26),(134,20.5,-37,19),(131.3,11.5,-24,8),(130.6,.6,-10,-8.8)]
_S=np.array(SHELL,float)
def ring(py,ang,off=0.0):
    """头壳上一点；off 向外。"""
    py=np.asarray(py,float); a=np.radians(np.asarray(ang,float)); o=np.argsort(_S[:,0]); g=lambda c: np.interp(py,_S[o,0],_S[o,c]); w,yf,yb=g(1),g(2),g(3); cy=(yf+yb)/2; ry=(yb-yf)/2; B=np.broadcast(py,a).shape
    return np.stack([np.broadcast_to((w+off)*np.sin(a),B),np.broadcast_to(cy-(ry+off)*np.cos(a),B),np.broadcast_to(fz(py),B)],-1)
# 展开图：横轴 a（度），纵轴 v（0 下沿 → 1 顶心）。v 对应的 py：
VP=np.array([(0,196),(.12,182),(.24,170),(.38,160),(.52,150),(.63,143),(.73,138),(.83,134),(.92,131.6),(1,130.6)],float)
def v2py(v): return np.interp(v,VP[:,0],VP[:,1])
def py2v(p): return np.interp(-np.asarray(p,float),-VP[:,1],VP[:,0])
def dome(a,v,off):
    """展开图 → 三维；穹顶处偏移方向逐渐转成朝上。"""
    py=v2py(v); P=ring(py,a,0); e=1e-2; Pu=ring(py,a+.5,0)-ring(py,a-.5,0); vv=np.clip(v,e,1-e); Pv=ring(v2py(vv+e),a,0)-ring(v2py(vv-e),a,0); N=np.cross(Pu,Pv); n=np.linalg.norm(N,axis=-1,keepdims=True); N=np.where(n>1e-9,N/np.maximum(n,1e-9),[0,0,1.0]); return P+N*np.asarray(off)[...,None]
KX,KY=31.5*np.pi/180,95.0      # 展开图的大致尺度：每度多少单位、v=1 多少单位
def shell(rng):
    """骨壳面片。先在展开图上画骨肋（带宽度和高度），再按离骨肋远近决定鼓起、压薄还是挖穿。"""
    na,nv=760,190; A=np.linspace(-180,180,na,endpoint=False); Vv=np.linspace(0,1,nv); H=np.zeros((nv,na),np.float32); D=np.full((nv,na),99.,np.float32); sc=np.interp(Vv,[0,.6,.75,.86,.95,1],[1,1,.9,.68,.36,.1])   # 越靠顶一度越窄
    aa,vv=np.meshgrid(A,Vv)
    def rib(pts,w,h,mid=.62,jit=1.0):
        """骨肋：pts=[(a,py),...]，w 两端半宽，h 高。中段收细。"""
        p=np.array(pts,float); p=np.c_[p[:,0],py2v(p[:,1])]; p[1:-1]+=rng.normal(0,1,(len(p)-2,2))*[1.6*jit,.008*jit]; C=curve(np.c_[p[:,0]*KX,p[:,1]*KY],step=.35); u=np.linspace(0,1,len(C)); w=np.interp(u,np.linspace(0,1,len(np.atleast_1d(w))),np.atleast_1d(w)); W=w*(mid+(1-mid)*np.abs(2*u-1)**1.7)
        for k in range(0,len(C),1):
            v0=C[k,1]/KY; j=int(v0*(nv-1)); R=W[k]*2.6+3.5; dj=int(R/KY*(nv-1))+1; j0,j1=max(j-dj,0),min(j+dj+1,nv); 
            if j0>=j1: continue
            s=max(np.interp(v0,Vv,sc),.12); da=((A-C[k,0]/KX+180)%360-180)*KX*s; ii=np.flatnonzero(np.abs(da)<R)
            if len(ii)==0: continue
            d=np.sqrt(da[ii][None]**2+((Vv[j0:j1,None]-v0)*KY)**2); g=np.ix_(np.arange(j0,j1),ii); D[g]=np.minimum(D[g],d-W[k]); H[g]=np.maximum(H[g],h*(W[k]/2.0)**.45*np.clip(1-d/(W[k]*1.55),0,1)**.85)
    for s in (1,-1):
        # 眉棱：从眉心往两边抬，过太阳穴到脑后
        rib([(0,181),(s*10,176.2),(s*24,171),(s*42,167),(s*62,164.5),(s*82,163)],[2.2,2.0,1.8,2.2,3.4],2.2,mid=.95,jit=.2)
        rib([(s*82,163),(s*100,165),(s*122,168),(s*150,172),(s*180,177)],[3.4,2.2,2.0,2.8],2.0,mid=.8,jit=.5)
        # 从眉心往上散的扇形骨肋，接到各根刺的脚下
        for a,pt,w in ((7,140,1.5),(14,134,1.3),(22,137,1.5),(31,133,1.7),(41,131.5,2.0),(52,136,1.8),(64,140,1.6)): rib([(s*1.5,180),(s*a*.34,173),(s*a*.74,158),(s*a,pt)],[1.0,w],1.35,mid=.85,jit=.5)
        rib([(s*13,174),(s*16,160),(s*11,147),(s*4,137)],[1.4,1.6],1.7); rib([(s*17,160),(s*25,151),(s*24,142),(s*16,136)],[1.2,1.4],1.4)
        # 太阳穴的大骨节：放射出去的粗肋
        for q,w in (([(s*82,163),(s*70,152),(s*52,141),(s*46,133)],[2.8,2.6]),([(s*82,163),(s*92,150),(s*100,139),(s*92,133)],[2.6,2.0]),([(s*82,163),(s*104,156),(s*128,147),(s*150,139)],[3.0,2.6]),([(s*82,163),(s*70,160),(s*58,158),(s*44,150)],[2.2,1.4]),([(s*82,163),(s*96,172),(s*110,182),(s*118,194)],[2.6,1.6])): rib(q,w,2.2,mid=.72)
        # 后侧的环和格
        rib([(s*104,156),(s*112,164),(s*124,166),(s*131,158),(s*124,150),(s*112,150),(s*104,156)],[1.6,1.6],1.6,mid=.9,jit=.4)
        rib([(s*150,139),(s*158,150),(s*160,163),(s*150,172)],[2.2,1.8],1.7); rib([(s*180,150),(s*168,158),(s*160,163)],[1.8,1.6],1.5); rib([(s*180,163),(s*170,152),(s*150,139)],[1.8,1.8],1.5); rib([(s*131,158),(s*146,160),(s*160,163)],[1.4,1.6],1.3); rib([(s*122,168),(s*128,180),(s*132,194)],[1.6,1.2],1.3); rib([(s*150,172),(s*148,183),(s*156,196)],[1.8,1.3],1.5); rib([(s*180,177),(s*168,184),(s*160,196)],[2.2,1.4],1.5)
        # 冠口：刺脚之间下垂的拱
        for a0,a1,p0,p1,dip in ((0,44,131,131.5,6.5),(44,95,131.5,134,6),(95,150,134,137,5),(150,180,137,137,3)): rib([(s*a0,p0),(s*(a0*.72+a1*.28),(p0+p1)/2+dip*.8),(s*(a0+a1)/2,(p0+p1)/2+dip),(s*(a0*.28+a1*.72),(p0+p1)/2+dip*.8),(s*a1,p1)],[2.0,2.0],1.9,mid=.8,jit=.3)
        # 顶上的骨笼
        for q in ([(s*28,140),(s*48,133.6),(s*84,131.9)],[(s*66,140),(s*92,133.4),(s*140,131.8)],[(s*110,141),(s*132,134),(s*170,132)],[(s*150,139),(s*158,134.5),(s*178,131.4)],[(s*14,137),(s*22,133),(s*40,131.2)],[(s*92,136),(s*60,134.2),(s*36,133)],[(s*128,138),(s*108,135),(s*92,133.4)]): rib(q,[1.9,1.6],1.6,mid=.6)
    rib([(0,181),(0,168),(0,150),(0,134)],[2.6,2.2,2.4,3.2],2.6,mid=.95,jit=0); rib([(180,196),(180,177),(180,160),(180,140),(180,132)],[2.2,3.0,2.4,2.4,2.0],2.2,mid=.95,jit=0)
    # 壳的范围：下沿跟着眉棱，上面到顶
    brow=np.interp(np.abs(A),[0,10,24,42,62,82,100,122,150,180],[183,177.8,172.6,168.6,166.2,166,168,171,176,183]); low=py2v(brow)[None]; web=1-np.exp(-np.maximum(D,0)/1.5); 
    n2=vnoise(aa*KX/3.2,vv*KY/3.2,5)-.5; hole=D-(1.55+1.5*n2+np.where((np.abs(aa)<66)&(vv<py2v(139)),1.9,0)); 
    for s in (1,-1):
        for ha,hp,hl,hw in ((17,153.5,4.6,2.3),(27,142.5,5.2,2.0),(53,143,6.2,2.7),(11.5,136.5,3.0,1.6),(38,138.5,3.0,1.7),(44,155,3.4,1.5)): b=(vv-py2v(hp))*KY/hl; hole=np.maximum(hole,(1-np.sqrt(b*b+(((aa*s-ha-b*2.0)*KX)/(hw*np.sqrt(np.clip(1.15-b*b*.8,.05,2))))**2))*hw*.9+n2*.6)
    gone=(hole>0)|(vv<low-.004+.012*(vnoise(aa*KX/2.2,0*aa,9)-.5)); fr=fibre(aa*KX*np.maximum(sc,.15)[:,None],vv*KY,2.2,31,run=9)*.55
    t=np.clip(-hole/1.5,0,1)**.6; edge=np.clip((vv-low)*KY/1.6,0,1)**.6; out=.9+H+.5*t-fr*np.clip(1-H/2.5,.3,1); out=(out*np.minimum(t,edge)+.05); inn=-1.6*np.minimum(t,edge)-.05
    Pt=dome(aa,vv,out); Pb=dome(aa,vv,inn); N=nv*na; V=np.concatenate([Pt.reshape(-1,3),Pb.reshape(-1,3)]); j,i=np.meshgrid(np.arange(nv-1),np.arange(na),indexing='ij'); i2=(i+1)%na; g=gone; cell=g[j,i]&g[j+1,i]&g[j,i2]&g[j+1,i2]; k=lambda a,b: a*na+b; q=np.stack([k(j,i),k(j,i2),k(j+1,i2),k(j+1,i)],-1)[~cell]; Q=[q,q[:,::-1]+N]
    for di,dj,e0,e1 in ((1,0,(0,1),(1,1)),(-1,0,(1,0),(0,0)),(0,1,(1,1),(1,0)),(0,-1,(0,0),(0,1))):
        J,I=np.nonzero(cell); J2,I2=J+dj,(I+di)%na; ok=(J2>=0)&(J2<nv-1); J,I,J2,I2=J[ok],I[ok],J2[ok],I2[ok]; m=~cell[J2,I2]; J,I=J[m],I[m]; a=k(J+e0[0],(I+e0[1])%na); b=k(J+e1[0],(I+e1[1])%na); Q.append(np.stack([a,b,b+N,a+N],1))
    Q=np.vstack(Q).astype(np.int32); use=np.zeros(len(V),bool); use[Q.ravel()]=True; m=np.cumsum(use)-1; V=V[use]; Q=m[Q].astype(np.int32); U=np.zeros((len(V),3)); U[:,2]=1; return V,Q,U
def spikes(rng):
    B=Bag(); j=lambda a=1.0: rng.uniform(-a,a)
    def sp(base,tip,w,t,n,bend=(0,0,0),root=None,sl=2,fr=.14,edge=(1,0,0)):
        """骨刺：扁棱形，根部张开贴在壳上，边上带劈出来的小刺。"""
        a,b=np.array(base,float),np.array(tip,float); bd=np.array(bend,float); r=a-unit(b-a)*4 if root is None else np.array(root,float); P=[r,a,a*.66+b*.34+bd*.8,a*.33+b*.67+bd*.7,b]; W=np.array([1.5,1.15,.62,.32,.03])*w; T_=np.array([1.0,1.0,.75,.45,.05])*t
        V,Q,U,I=feather(P,n,W,W,T_,T_*.7,rng,step=.6,res=.42,fray=(11,fr),lam=(3.0,1.5,.8),amp=(.55,.34,.18),lower=edge,curl=.05,ridge=.7); B.add(V,Q,U); C=I['C']; m=len(C)
        for k in range(sl):
            i=int(rng.uniform(.22,.5)*m); sd=1 if k%2 else -1; e=C[i]+I['S'][i]*sd*I['wr'][i]*.7; B.add(*drop(e,I['T'][i]+I['S'][i]*sd*rng.uniform(.18,.42),np.linalg.norm(b-a)*rng.uniform(.14,.30),w*rng.uniform(.18,.28),rng,S=I['S'][i],flat=.8))
        return I
    sp((0,-54,fz(134)),(-1.4,-58,fz(60)),4.6,3.6,(0,-1,.1),bend=(0,1.2,0),root=(0,-51.5,fz(158)),sl=0,fr=.08)
    for s in (1,-1):   # 中刺两侧贴着的矮片
        sp((s*5.0,-52.5,fz(134)),(s*7.6+j(.6),-54.5,fz(104+j(4))),2.6,2.2,(s*.3,-1,.1),bend=(s*.8,0,0),root=(s*3.5,-51.5,fz(150)),sl=1); sp((s*9.5,-50.5,fz(136)),(s*12.4+j(.8),-51,fz(118+j(3))),2.0,1.7,(s*.4,-1,.1),bend=(s*.7,0,0),root=(s*8,-50.5,fz(148)),sl=1)
        sp((s*24.5,-35,fz(134)),(s*34+j(),-26,fz(74+j(3))),5.2,3.6,(s*.75,-.66,.1),bend=(s*-2.0,-1,0),root=(s*22.5,-38.5,fz(156)),sl=2,edge=(s*.66,.75,0))       # 前侧大刺
        sp((s*17,-42,fz(136)),(s*20.5+j(),-41,fz(112+j(4))),2.6,2.0,(s*.5,-.85,.1),bend=(s*-.6,0,0),root=(s*15.5,-44,fz(150)),sl=1,edge=(s*.85,.5,0))
        sp((s*31.5,-8,fz(141)),(s*44+j(),-4,fz(118+j(2))),2.6,2.1,(s*.4,-.9,.2),bend=(s*3.2,0,-3.4),root=(s*29.5,-9,fz(152)),sl=1,edge=(0,0,-1))              # 侧上小刺
        sp((s*31.5,-4,fz(160)),(s*54.5+j(),0,fz(151+j(1.5))),2.9,2.2,(0,-.9,.45),bend=(s*2.0,0,-2.6),root=(s*28,-6,fz(166)),sl=1,edge=(0,0,-1))                 # 横刺
        sp((s*21,-12,fz(135)),(s*23+j(),-3,fz(97+j(3))),3.2,2.4,(s*.9,-.3,.2),bend=(s*.5,-2.2,0),root=(s*22,-14,fz(144)),sl=1,edge=(0,1,0))
        sp((s*22,7,fz(136)),(s*25+j(),13,fz(110+j(3))),2.4,1.9,(s*.9,-.2,.2),bend=(s*1.0,-1,0),root=(s*24,5,fz(146)),sl=1,edge=(0,1,0))
        sp((s*15,20,fz(141)),(s*18+j(),50,fz(120+j(3))),3.8,2.8,(s*.7,-.3,.7),bend=(0,-1,-4.5),root=(s*17,12,fz(148)),sl=2,edge=(0,.4,-.9))
        sp((s*8,26,fz(152)),(s*11+j(),49,fz(139+j(3))),2.4,1.8,(s*.6,-.2,.8),bend=(0,0,-3),root=(s*9,22,fz(158)),sl=0,edge=(0,.4,-.9)); sp((s*9,30,fz(165)),(s*12+j(),48,fz(157+j(2))),2.4,1.8,(s*.6,-.2,.8),bend=(0,0,-2.6),root=(s*10,26,fz(170)),sl=1,edge=(0,.3,-.95))
        sp((s*25,17,fz(152)),(s*38+j(),31,fz(142+j(2))),2.2,1.7,(s*.2,-.5,.85),bend=(s*1,1,-2.6),root=(s*23,13,fz(158)),sl=0,edge=(0,0,-1))
    for i in range(46):   # 冠口和骨肋上的小荆刺
        a=rng.uniform(-180,180); p=rng.choice([132.5,135,139,146,155,163]); 
        if abs(a)<40 and p>141: continue
        v=py2v(p); o=dome(np.array(a),np.array(v),1.0); n=unit(dome(np.array(a),np.array(v),3.0)-o); d=unit(n*rng.uniform(.35,.9)+np.array([0,0,rng.uniform(.4,1.3)])+rng.normal(0,.25,3)); B.add(*drop(o,d,rng.uniform(4,11),rng.uniform(.7,1.25),rng,flat=.75))
    return B
def skull():
    """壳里的暗颅：比骨壳缩进去几个单位，孔里看进去是黑的；脸是一块凹进去的暗面。"""
    f=Field(); f.ellipsoid((0,-9.5,fz(170)),(26,37,29.5),k=0,mat=4,n=61,tag='skull'); rows=[(fz(p),0,(a+b)/2,w-3.6,(b-a)/2-4.4) for p,w,a,b in SHELL[:2]]; loft(f,rows,k=8,e=2.0,mat=4,step=1.5,sm=2.0,tag='skull'); return f
if __name__=='__main__':
    import time; from PIL import Image; t=time.time(); rng=np.random.default_rng(11); Vs=[];Qs=[];o=0; B=spikes(rng); v,q,u=B.get(); V,Q,U=shell(rng); f=skull(); a,b=f.mesh(.9); print(len(V),len(v),len(a),round(time.time()-t,1))
    for x,y in ((V,Q),(v,q),(a,b)): Vs.append(x); Qs.append(y+o); o+=len(x)
    V=np.vstack(Vs).astype(np.float32); Q=np.vstack(Qs); N=normals(V,Q); A=ao(V,Q,N,64,1000,bias=.35); W='/home/user/work/b2/'
    ims=[(lambda s:s.image(clay(s,N,A)))(Shot(V,Q,yaw=y,W=520,H=620,cz=fz(125),scale=4.4)) for y in (0,38,90,180)]; Image.fromarray(strip(ims)).save(W+'crown.png'); print(round(time.time()-t,1))
