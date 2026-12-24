"""长枪、飞羽、檐钩、地上的蜡刺。
前三件照单物图做：先抠出外形，按每一处自己的宽窄鼓成有厚度的形（圆杆是圆的、刃是屋脊的），再把图里梳出来的沟脊压上去，暗缝往里沉。蜡刺照图用隐式曲面堆。
用法：props.py [lance wing hook trap]，结果存成和身体零件一样的 npz，给 pack.py 烘贴图。  props.py 看 输出.png 出图"""
import sys, os, time, numpy as np
from scipy import ndimage as ndi
from PIL import Image
from sdfkit import *
from body import GZ
from comb import comb, strand, REF
OUT='/home/user/work/b2/props/'; os.makedirs(OUT,exist_ok=True); S=4
st=lambda x,a,b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def cut(name):
    """从浅灰底上抠出物件（底色一致，物件要么更暗、要么偏暖）。返回 (带符号的到边距离 px, 偏暖程度)。"""
    a=np.asarray(Image.open(REF+name+'.png').convert('RGB')).astype(np.float32); sd=np.concatenate([a[:,:60].reshape(-1,3),a[:,-60:].reshape(-1,3)]); bg=np.median(sd,0); g=np.array([.299,.587,.114]); L=a@g; lb=bg@g; w=(a[...,0]-a[...,2])-(bg[0]-bg[2]); e=np.sqrt(((lb-L).clip(0)/6)**2+(w/4)**2); m=ndi.binary_opening(e>1)|(e>2.2)
    lab,k=ndi.label(m); m=np.isin(lab,1+np.flatnonzero(ndi.sum(m,lab,range(1,k+1))>400)); h=~m; lab,k=ndi.label(h); sz=ndi.sum(h,lab,range(1,k+1)); br=ndi.mean(L,lab,range(1,k+1)); m|=np.isin(lab,1+np.flatnonzero((sz<60)|((sz<3000)&(np.abs(br-lb)>9))))      # 环中间的洞要留，骨面上碰巧和底色一样亮的小块要补
    s=np.clip(e-1,-1,1)*.5; d=ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m); d=np.where(np.abs(d)<=1.5,d*.6+s*.5,d-np.sign(d)*.5); return ndi.gaussian_filter(d,.6).astype(np.float32),w
def thick(d,cap):
    """每一处的“半宽”：能放进去的最大圆的半径。刺细就薄，杆粗就厚。"""
    R=np.zeros_like(d)
    for r in np.r_[.6,1,1.6,2.4,3.4,4.6,6,8,10,12.5,15,18,22,27,33,40,48]:
        if r>cap: break
        c=d>=r
        if not c.any(): break
        R=np.where(ndi.distance_transform_edt(~c)<=r+.6,r,R)
    return ndi.gaussian_filter(np.maximum(R,.5),1.2)
def carve(name,box,prof,mat,step=.5,amp=1.0,cap=48,gap=.42,sink=5.0,seed=3):
    """prof(px,py,d,R)→底形厚度；mat(明暗,偏暖,缝,py)→材质权 (n,7)。"""
    x0,y0,x1,y1=box; d,w=cut(name); d,w=d[y0:y1,x0:x1],w[y0:y1,x0:x1]; R=thick(d,cap); L,_=comb(name,box,S,it=2,run=1.6,sharp=.6); fb=strand(name,box,S); up=lambda a: ndi.zoom(a,S,order=1,mode='nearest',grid_mode=True); D=up(d)
    # 边外的底色别带进来
    c=(D>1.0); _,(iy,ix)=ndi.distance_transform_edt(~c,return_indices=True); L=L[iy,ix]; a1,a2,a3=[ndi.gaussian_filter(L,q*S) for q in (.25,1.2,4.2)]; g=st(gap-a1,-.02,.16)*st(D,1.2,3.0) if gap else np.zeros_like(L); di=ndi.distance_transform_edt(g<.4)/S; near=np.exp(-(di/3.0)**2) if gap else 0
    H=(.95*np.tanh((a1-a2)/.07)+1.25*np.tanh((a2-a3)/.13)*(1-.5*near)+.22*fb)*st(D,.4,3.0)*np.clip(up(R)/5,.25,1)*amp
    nx,nz=int((x1-x0)/step),int((y1-y0)/step); X,Z=np.meshgrid((np.arange(nx)+.5)*step,(np.arange(nz)+.5)*step); at=lambda M,k: ndi.map_coordinates(M,[Z*k-.5,X*k-.5],order=1,mode='nearest'); dd,rr=at(d,1),at(R,1); b=prof(X+x0,Z+y0,np.maximum(dd,0),rr); G=at(g,S); h=np.where(dd>0,np.maximum(b+at(H,S)*(1-G)-np.minimum(sink,b*.55)*G,.12+.3*np.minimum(dd,1)),dd); h=ndi.gaussian_filter(h,.5)
    from skimage.measure import marching_cubes
    ym=float(h.max())+2*step; ny=int(np.ceil(ym/step)); ys=(np.arange(-ny,ny+1))*step; F=(h[:,:,None]-np.abs(ys)[None,None,:]).astype(np.float32); v,f,_,_=marching_cubes(F,0.0); del F
    V=np.stack([(v[:,1]+.5)*step+x0-512,ys[0]+v[:,2]*step,GZ-((v[:,0]+.5)*step+y0)],1).astype(np.float32); Q=np.c_[f,f[:,2]].astype(np.int32); N=normals(V,Q)
    if (N[:,1]*np.sign(V[:,1])).mean()<0: Q=Q[:,[0,2,1,1]];
    V=smoothc(V,Q,2,.4); px,py=V[:,0]+512-x0,GZ-V[:,2]-y0; at2=lambda M,k: ndi.map_coordinates(M,[py*k-.5,px*k-.5],order=1,mode='nearest').astype(np.float32); T=at2(a1,S); M=mat(T,at2(ndi.gaussian_filter(w,.7),1),at2(g,S),py+y0); return save(name,V,Q,M,T)
def save(n,V,Q,M,L):
    N=normals(V,Q); np.savez(OUT+n+'.npz',V=V.astype(np.float32),Q=Q.astype(np.int32),N=N.astype(np.float32),M=M.astype(np.float16),L=L.astype(np.float32)); print(n,len(V),'点',flush=True)
def one(*c):
    M=np.zeros((len(c[0][1]),7),np.float32)
    for k,w in c: M[:,k]=w
    return M
rnd=lambda d,R,a=1.0,p=2.0: R*a*np.maximum(1-(1-np.clip(d/R,0,1))**p,0)**(1/p)      # p=2 圆，p=1 屋脊
def lance():
    """尾环 + 铁柄 + 蜡骨护手和中空的长刃。骨架里面透出黑铁芯。"""
    def prof(px,py,d,R):
        bone=st(py,280,300); tip=st(py,700,820); a=1.0*(1-bone)+bone*(.86-.12*tip); c=np.where(py<283,16,np.interp(py,[283,340,380,560,700,790,1003],[14,17,18.5,17,14,11,6])); return rnd(d,np.minimum(R,c),a,2.0-.55*tip)
    def mat(T,w,g,py):
        b=st(py,281,288)*st(T,.40,.56); b=np.maximum(b,st(py,281,288)*st(w,6,12)*st(T,.3,.4)); s=1-b; return one((2,b),(1,s*(py<283)),(0,s*(py>=283)))
    carve('lance',(436,4,588,1012),prof,mat,step=.5,amp=1.0,cap=24,gap=.40,sink=6.5)
def wing():
    """震碎的骨翼：前半是带脊的薄刃，后半是缠着骨刺的柄。"""
    def prof(px,py,d,R):
        k=st(py,470,600); return rnd(d,np.maximum(R,1),.20,1.0)*(1-k)+rnd(d,np.minimum(R,15),.85,1.8)*k
    carve('wing',(414,14,596,966),prof,lambda T,w,g,py: one((2,np.ones(len(T)))),step=.6,amp=1.0,cap=48,gap=.60,sink=3.0)
def hook():
    """悬绳、滑轮、铁环和锚钩，上面挂着蜡。"""
    def prof(px,py,d,R):
        a=np.interp(py,[0,255,262,330,360,470,490,600,690,740,990],[1,1,1,.9,.8,.8,1,1,.75,.52,.62]); return rnd(d,np.maximum(R,.6),a,np.interp(py,[640,760],[2.0,1.25]))
    def mat(T,w,g,py): x=st(w,5,10)*st(T,.42,.60); return one((5,x),(1,1-x))
    carve('hook',(372,0,656,1000),prof,mat,step=.7,amp=1.15,cap=48,gap=.10,sink=9.0)
RIM=[(-399,128),(-392,60),(-387,-11),(-347,-81),(-362,-150),(-352,-235),(-312,-318),(-222,-396),(-92,-352),(33,-404),(108,-332),(238,-276),(310,-165),(296,-81),(362,10),(406,45),(388,128),(348,240),(248,350),(88,392),(-40,380),(-112,398),(-262,352),(-352,240)]      # 滩的外沿，从图上反推成俯视（图是 21 度俯拍，往里为正）
SPIKES=[(-6,140,490,52,(8,10)),(-118,45,396,48,(-72,18)),(66,132,363,37,(-6,4)),(140,42,297,40,(48,6)),(46,24,277,30,(10,-4)),(-80,-38,195,35,(-18,4)),(6,0,183,24,(2,2)),(100,-48,135,31,(-12,4)),(198,18,82,14,(-4,4)),(-186,62,182,27,(-24,8)),(88,140,283,14,(4,2)),(-70,122,196,17,(-4,6)),(122,104,187,17,(6,6)),(40,-4,213,15,(8,0)),(64,-10,160,13,(2,-2)),(-36,-26,96,19,(-6,0)),(178,66,130,15,(5,6)),(-152,-6,92,14,(-9,-6)),(-22,-74,64,15,(-4,-6)),(148,-26,86,13,(6,-6)),(-150,96,230,16,(-26,6))]      # (x, y, 尖高, 根半径, 尖往哪边歪)
def trap(seed=5,h=1.7):
    """地上溅起来的一丛蜡刺：底下一滩往外淌的蜡，厚边一瓣一瓣；刺从里面拔起来，上半光、下半挂满淌下来的蜡筋，筋到根上岔开、中间是空的，缝里卡着碎石。"""
    from scipy.interpolate import RectBivariateSpline
    from shards import noise3
    from skimage.measure import marching_cubes
    from skimage.draw import polygon
    rng=np.random.default_rng(seed); f=Field(); lo=np.array([-440.,-440.,0.]); nx=int(880/h)+1; xs=lo[0]+np.arange(nx)*h
    C=curve(np.array([(x,y,0) for x,y in RIM],float),step=3.0,closed=True)[:,:2]; m=np.zeros((nx,nx),bool); rr,cc=polygon((C[:,0]-lo[0])/h,(C[:,1]-lo[1])/h,m.shape); m[rr,cc]=True; d=ndi.gaussian_filter((ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))*h,2.0)
    X,Y=np.meshgrid(xs,xs,indexing='ij'); bump=lambda x,y,a,b,k: k*np.exp(-(((X-x)/a)**2+((Y-y)/b)**2)); P2=np.stack([X.ravel(),Y.ravel(),0*X.ravel()],1); ns=lambda s,k: noise3(P2/s,k).reshape(X.shape)-.5
    pile=bump(10,60,175,135,1.0); G=22*np.sqrt(np.clip(1-(1-np.clip(d/30,0,1))**2,0,1))-3.5*st(d,24,80)+44*pile+bump(-85,-45,60,46,14)+bump(100,-52,54,42,13)+(ns(46,1)*9+ns(17,2)*7)*np.clip(pile*1.6,0,1)+ns(70,5)*3*st(d,10,60); G=np.where(d>0,G,-np.abs(d)*1.2-.5).astype(np.float32); hz=RectBivariateSpline(xs,xs,G,kx=1,ky=1).ev
    for x,y,top,r,(lx,ly) in SPIKES:
        g0=float(hz(x,y)); H=top-g0; big=np.clip(H/200,.35,1.3); u=np.linspace(0,1,18); ax=lambda q: np.stack([x+lx*q**1.35,y+ly*q**1.35,g0-10+(H+10)*q],-1); w=r*np.interp(u,[0,.12,.26,.42,.58,.78,.92,1],[.50,.58,.62,.58,.46,.25,.10,.03]); f.chain(ax(u)+np.stack([2.2*np.sin(u*6+x),2.2*np.sin(u*5+y),0*u],1)*big,w,w*rng.uniform(.84,1),k=5,e=1.9,mat=5)
        n=int(5+r/4.6); ts=2*np.pi*(np.arange(n)+rng.uniform(-.4,.4,n))/n
        for t in ts:      # 从半腰贴着刺淌下来的蜡筋：上头和刺长在一起，到根上岔开、往外摊
            u0=np.clip(.12+rng.beta(2.0,1.8)*.62,.14,.74); q=np.linspace(0,1,12); z=u0*(1-q)**1.1; c=ax(np.maximum(z,0)); sw=t+rng.uniform(-.45,.45)*q+.14*np.sin(q*rng.uniform(4,8)+t); fl=r*rng.uniform(.42,1.0)*np.clip((q-.45)/.55,0,1)**1.7; rr=np.interp(z,u,w)*(.92+.22*q)+fl; P=c+np.stack([np.cos(sw)*rr,np.sin(sw)*rr,0*q],1); P[:,2]=np.maximum(P[:,2],hz(P[:,0],P[:,1])-1+5*(1-q)); b=rng.choice([.09,.12,.16,.21])*rng.uniform(.85,1.2)*r+1.3; f.chain(P,b*np.array([.12,.55,.85,1,.95,1.05,1,1.08,1.0,.95,.9,.4]),b*.9,k=4,e=1.9,mat=5)
        for i in range(int(2+H/34)):      # 半腰上支出来的小刺和蜡滴：贴着刺往外、往上翘
            u0=rng.uniform(.2,.8); t=rng.uniform(0,6.28); o=np.array([np.cos(t),np.sin(t),0]); rr=np.interp(u0,u,w); l=rng.uniform(.2,.5)*r*(1-u0*.55)+3; p0=ax(np.array(u0))+o*rr*.55; f.chain(np.stack([p0,p0+o*l*.55+[0,0,l*.35],p0+o*l*.85+[0,0,l*1.35]]),np.array([.34,.24,.04])*l+[1.4,.6,.2],k=4,e=1.9,mat=5)
    for i in range(26):      # 根边上没长起来的小疙瘩
        t=rng.uniform(0,6.28); q=rng.uniform(.35,1.05); x,y=10+np.cos(t)*200*q,20+np.sin(t)*140*q; s=rng.uniform(5,12); f.ellipsoid((x,y,float(hz(x,y))-1),(s*rng.uniform(.8,1.3),s,s*rng.uniform(.5,1.2)),k=7,mat=5)
    ST=[]
    for _ in range(170):      # 碎石：卡在刺根之间，外圈零星几块
        x,y,_h,r,_l=SPIKES[rng.integers(12)]; t=rng.uniform(0,6.28); q=r*rng.uniform(.9,1.9)+4; c=(x+np.cos(t)*q,y+np.sin(t)*q); s=rng.choice([4,6,8.5,12]); pn=unit(rng.normal(0,1,(11,3))); ST.append((np.array([c[0],c[1],float(hz(*c))+rng.uniform(-1,4)]),s,pn,s*rng.uniform(.5,1.0,11)))      # 有棱有面的炭石：一把乱刀切出来的凸块
    zt=525; nz=int(zt/h)+1; zs=np.arange(nz)*h; F=np.full((nx,nx,nz),30,np.float32); gx,gy=np.gradient(G,h); sl=np.sqrt(1+np.minimum(gx**2+gy**2,9)).astype(np.float32); kz=int(110/h); F[:,:,:kz]=np.clip((zs[None,None,:kz]-G[:,:,None])/sl[:,:,None],-30,30)
    tops=[(x,y,t,r) for x,y,t,r,_ in SPIKES]; B=16; lab=np.zeros((nx//B+1,nx//B+1),np.float32)
    for x,y,t,r,(lx,ly) in SPIKES:      # 只在刺附近算
        for q in np.linspace(0,1,12): i,j=[int((v-lo[0])/h/B) for v in (x+lx*q**1.35,y+ly*q**1.35)]; e=int((r*2.4+20)/h/B)+1; s_=lab[max(i-e,0):i+e+1,max(j-e,0):j+e+1]; np.maximum(s_,t+20,out=s_)
    for i,j in np.argwhere(lab>0):
        a=slice(i*B,min((i+1)*B,nx)); c=slice(j*B,min((j+1)*B,nx)); k=min(int(lab[i,j]/h)+1,nz); p=np.stack(np.meshgrid(xs[a],xs[c],zs[:k],indexing='ij'),-1).reshape(-1,3).astype(np.float32); sh=F[a,c,:k].shape; e=np.clip(f.eval(p,30.).reshape(sh),-30,30); g=F[a,c,:k]; K=11; t=np.clip(.5+.5*(g-e)/K,0,1); r_=g*(1-t)+e*t-K*t*(1-t); F[a,c,:k]=r_
    for c,s,pn,pd in ST:
        i0=np.maximum(((c-lo-s*1.8)/h).astype(int),0); i1=np.minimum(((c-lo+s*1.8)/h).astype(int)+2,[nx,nx,nz]); a=tuple(slice(p,q) for p,q in zip(i0,i1)); g=np.stack(np.meshgrid(xs[a[0]],xs[a[1]],zs[a[2]],indexing='ij'),-1)-c; F[a]=np.minimum(F[a],(g@pn.T-pd).max(-1))
    F[0]=F[-1]=30; F[:,0]=F[:,-1]=30; F[:,:,0]=np.maximum(F[:,:,0],.4); F[:,:,-1]=30; v,t,_,_=marching_cubes(F,0.0); del F; V=(v*h+[lo[0],lo[1],0]).astype(np.float32); Q=np.c_[t,t[:,2]].astype(np.int32); N=normals(V,Q)
    if (N[:,2]*(V[:,2]>60)).sum()<0: Q=Q[:,[0,2,1,1]]
    V=smoothc(V,Q,2,.4); sto=np.zeros(len(V),bool); near=np.flatnonzero(V[:,2]<120); W_=V[near]
    for c,s,pn,pd in ST: i=np.flatnonzero((np.abs(W_-c)<s*1.7).all(1)); sto[near[i[((W_[i]-c)@pn.T-pd).max(1)<.7]]]=True
    M=one((5,np.ones(len(V)))); M[sto]=0; M[sto,1]=1; N=normals(V,Q); V=V+N*(((noise3(np.stack([V[:,0]/7,V[:,1]/7,V[:,2]/34],1),3)-.5)*3.2+(noise3(V/15,4)-.5)*2.6)*st(V[:,2],26,60)*M[:,5])[:,None]; V[:,2]+=GZ-840; save('trap',V.astype(np.float32),Q,M,np.full(len(V),-1,np.float32))
ALL=dict(lance=lance,wing=wing,hook=hook,trap=trap)
def scene(name,dirs=48,res=1300):
    """和 look.scene 一样的一套：点、面、法线、材质、分段、遮挡。"""
    z=np.load(OUT+name+'.npz'); V,Q,N=z['V'],z['Q'],z['N']; M=np.c_[z['M'].astype(np.float32),z['L']]; return V,Q,N,M,[(name,0,len(V))],ao(V,Q,N,dirs,res,bias=.6)
if __name__=='__main__':
    if sys.argv[1]=='看':
        import paint, look; ims=[]
        for n,ys,cx,py,k,w,h in (('lance',(0,60),0,508,.9,190,940),('lance',(0,90),0,400,3.0,330,940),('wing',(0,60),-6,490,.95,210,940),('hook',(0,50),2,500,.92,300,940)):
            sc=scene(n); PT=paint.paint(sc); im=np.pad(np.asarray(Image.open(REF+n+'.png').convert('RGB')),((200,200),(200,200),(0,0)),mode='edge'); im=Image.fromarray(im).resize((w,h),Image.LANCZOS,box=(712+cx-w/2/k,200+py-h/2/k,712+cx+w/2/k,200+py+h/2/k)); ims.append(np.asarray(im)); ims+=[paint.shot(sc,PT,y,cx if y==0 else 0,py,k,w,h,ns=6) for y in ys]
        sc=scene('trap'); PT=paint.paint(sc); t=[paint.shot(sc,PT,0,0,690,.78,700,470,pitch=p,ns=6) for p in (22,2)]; ims.append(np.vstack(t)); Image.fromarray(strip(ims)).save(sys.argv[2])
    else:
        for n in sys.argv[1:]: t=time.time(); ALL[n](); print(n,round(time.time()-t,1),'s',flush=True)
