import os, sys, time
from foot import *
import towers, smoke
def tube(*Q):
    P=[];R=[]
    for q,r in Q:
        q=np.asarray(q,float)
        P+=list(q); R+=[r]*len(q) if np.isscalar(r) else list(r)
        P.append(q[-1]); R.append(0.0)
    return np.array(P),np.array(R,float)
def poly(pts,n):          # 过几个点的顺滑线，只留 n 段
    q,_=curve(pts,1.0,0.5); i=np.linspace(0,len(q)-1,n+1).astype(int); return q[i]
CF={ # 画面 x0,x1,y0,y1（塔脚平面上的米）、眼睛高、远近、光、光多强、水
 1:dict(x=(-48.,40.),y=(-5.5,44.),ey=2.4,ez=130.,L=(.62,.40,-.67),key=3.0,wet=0.,wy=-9.,hero=(-22.,56.),fog=.0042),
 2:dict(x=(-43.,45.),y=(-7.5,42.),ey=2.0,ez=130.,L=(.45,.30,-.84),key=2.6,wet=.92,wy=0.,hero=(-9.4,9.),fog=.0042),
 3:dict(x=(-47.,47.),y=(-5.5,47.4),ey=2.6,ez=130.,L=(.62,.40,-.67),key=2.8,wet=0.,wy=-9.,hero=(23.5,54.),fog=.0042),
 4:dict(x=(-74.,64.),y=(-6.,71.6),ey=2.4,ez=150.,L=(.55,.34,-.76),key=1.9,wet=0.,wy=-9.,hero=(-27.,64.),fog=.0036),
 5:dict(x=(-37.,47.),y=(-6.2,41.05),ey=2.2,ez=130.,L=(-.04,.19,-.98),key=7.5,wet=0.,wy=-9.,hero=(4.9,11.),fog=.0012),
 6:dict(x=(-34.,58.),y=(-6.5,45.25),ey=2.0,ez=130.,L=(.80,.44,-.40),key=2.7,wet=.9,wy=-.16,hero=(32.,54.),fog=.0042)}
def geo(n):
    if n==1:
        Q=[]
        rg=np.random.default_rng(3)
        for i in range(15):
            y=4.6+i*3.35+rg.uniform(-.5,.5); cx=-4.0+3.4*math.sin(y*.11)+y*.04; w=4.6+rg.uniform(-.7,1.3); s=rg.uniform(-.5,.9)
            for sg in ((1,-1) if i%5==2 else (1,)):
                a=np.array([cx-w,y-1.1*sg+s]); b=np.array([cx+w,y+1.3*sg-s*.3]); L=[]
                for t in np.linspace(0,1,8):
                    x,yy=a*(1-t)+b*t; u=x-yy*S1; z=math.sqrt(max(21.3**2-u*u,0)); o=.95*math.sin(math.pi*t)**.5+(.5 if sg<0 else 0)-.7*(t in(0.,1.))
                    L.append([x,yy,z+o])
                Q.append((L,.50))
        Q.append((poly([[38,70,-10],[36,40,-6],[39,16,-2],[37,3,2],[31,.6,6],[24,1.6,16]],22),.62))
        return tube(*Q)
    if n==2:
        return tube((poly([[20,60,-6],[22,34,-4],[29,14,0],[36,2.6,5],[45,.15,11],[58,.1,9],[70,.2,2]],30),.95))
    if n==3:
        Q=[]
        for i,(x,z) in enumerate(((34,16),(52,-30),(70,-70),(-33,6),(-50,-40),(-66,-80))):
            y0=float(ground(3,x,z)); Q.append((poly([[x-8,y0-3,z+3],[x-5,y0+3.4,z+1],[x,y0+5.6,z],[x+5,y0+3.4,z-1],[x+8,y0-3,z-3]],14),.62))
        return tube(*Q)
    if n==4:
        return tube(*[(p,q) for p,q in towers.wick3(84)])
    return np.array([[0,-99,0],[0,-98,0.]]),np.array([.1,0.])
def go(n,W,H,save=None):
    c=CF[n]; (x0,x1),(y0,y1)=c['x'],c['y']; ey,ez=c['ey'],c['ez']
    L=np.array(c['L']); L/=np.linalg.norm(L)
    G,R=geo(n); bb=np.array([G[:,0].min()-2,G[:,0].max()+2,0,G[:,1].max()])
    bw,bh=W,H
    # 天：贴地亮，往上沉；光从右后来
    s=1/3.; bg=sky(bw,bh,x0*s*9+n*400,x1*s*9+n*400,y0*9,y1*9,ey*9,2.3+n*.7,None)
    Y=np.linspace(y1,y0,bh,endpoint=False)[:,None]; X=np.linspace(x0,x1,bw,endpoint=False)[None]
    bg=bg*(.70+.55*np.exp(-((Y-ey)/22.)**2)); gx={5:3.0}.get(n,(x0+x1)/2+26)
    bg=bg+.16*np.exp(-((X-gx)/38.)**2-((Y-ey-10)/26.)**2)
    m=field(bw,bh,x0,x1,y0,y1,26.,5.,1.2+n,3.,4,.5)
    if n==5:
        bg=bg*.50
    fc=cv2.GaussianBlur(bg.astype(np.float32),(0,0),bw*.02)
    def lay(b,seed,h0,h1,w0,w1,v,foot,rise):
        r=ridge(bw,x0*6,x1*6,seed,10,h0,h1,w0,w1,0.)/6+ey-1.
        a=np.clip((r[None]-Y)*bh/(y1-y0)+.5,0,1); k=a*smooth(foot,foot+rise,Y+(m-.5)*rise*1.2); return b*(1-k)+b*v*k
    bg=lay(bg,50+n,60,190,20,46,.80,ey-1,11.); bg=lay(bg,70+n,30,100,20,50,.62,ey-2,7.)
    f=np.exp(-((Y-ey)/3.4)**2)*(.35+.8*m); bg=(bg*(1-np.clip(f,0,.9))+.66*np.clip(f,0,.9)).astype(np.float32)
    fc=np.maximum(fc,.62*np.clip(np.exp(-((Y-ey)/5.)**2),0,1)*(.5 if n==5 else 1)).astype(np.float32); fc=np.where(Y<ey,np.maximum(fc,.60*(.5 if n==5 else 1)),fc).astype(np.float32)
    bg=np.where(Y<ey,np.maximum(bg,.5*(.5 if n==5 else 1)),bg).astype(np.float32)
    if n==5: bg=np.where((X>-2)&(X<13),1.5,bg).astype(np.float32)
    t=time.time(); im,dep,mm=render(n,W,H,(x0+x1)/2,ey,ez,x0,x1,y0,y1,bg,fc,G,R,bb,L,c['key'],c['wet'],c['wy'],c['fog'])
    print(n,'render',round(time.time()-t,1))
    md=cv2.medianBlur(im,5); sp=(im>md*1.45+.03)&(mm!=3)     # 孤零零的亮点抹掉
    if n==5: sp&=(Y>1.0)
    im=np.where(sp,md,im).astype(np.float32)
    if n==4:      # 烟：从芯子头上冒出一细缕，慢慢匀开，里头两三道更浓的丝
        q=smooth(43.,92.,Y); t_=np.clip((Y-44.)/22.,0,3); c0=2.6+t_*(.55*np.sin(Y*.150+.6)+.30*np.sin(Y*.41+1.)); w_=.55+2.9*q
        nz=field(W,H,x0,x1,y0,y1,1.5,26.,4.,2.,3,.6); e=(X-c0)/w_; a=np.clip(1-e*e,0,1)**.55*(.42+.50*nz)
        for k_,s_ in ((-.62,.20),(.10,.13),(.68,.17)): a=a+.50*np.exp(-((e-k_*np.cos(Y*.055+k_*3))/s_)**2)*(np.abs(e)<1.05)
        a=np.clip(a,0,.92)*smooth(43.5,54.,Y); a=cv2.GaussianBlur(a.astype(np.float32),(0,0),1.6)*(dep>1e8)
        im=im*(1-a)+.60*a
    if n==5:      # 门缝里的光漫出来一圈
        hot=np.clip(im-.9,0,1); im=im+.55*cv2.GaussianBlur(hot,(0,0),W*.012)+.50*cv2.GaussianBlur(hot,(0,0),W*.045)+.25*cv2.GaussianBlur(hot,(0,0),W*.12)
    # 人
    hx,hz_=c['hero']; k=ez/(ez-hz_); gy=ground(n,hx,hz_); 
    if n==5: gy=max(gy,c['wy'])
    ph=H/(y1-y0); cx=(x0+x1)/2; fx=(cx+(hx-cx)*k-x0)*ph; fy=(y1-(ey+(gy-ey)*k))*ph; hh=1.86*k*ph
    M=cv2.imread('hero_mask.png',0); S=4; M=cv2.resize(M,(max(2,int(M.shape[1]*hh*S/M.shape[0])),int(hh*S)),interpolation=cv2.INTER_AREA)
    if c.get('flip') or n in(6,): M=M[:,::-1]
    lay_=np.zeros((H*S,W*S),np.uint8) if W<1000 else None
    can=np.zeros((int(hh)+6,int(hh*1.2)+8),np.float32); big=np.zeros((can.shape[0]*S,can.shape[1]*S),np.uint8); big[2*S:2*S+M.shape[0],2*S:2*S+M.shape[1]]=M[:big.shape[0]-2*S,:big.shape[1]-2*S]
    can=cv2.resize(big,(can.shape[1],can.shape[0]),interpolation=cv2.INTER_AREA)/255.
    X0=int(fx-can.shape[1]*.33); Y0=int(fy-hh-2+1)
    def put(can,Y0,op):
        a0=max(0,Y0); b0=max(0,X0); q=can[a0-Y0:,b0-X0:]; q=q[:H-a0,:W-b0]; r=im[a0:a0+q.shape[0],b0:b0+q.shape[1]]; r[:]=r*(1-q*op)+.006*q*op
    if n==5:
        sq=cv2.resize(can[::-1],(can.shape[1],max(3,int(can.shape[0]*.62))),interpolation=cv2.INTER_AREA); put(sq*.9,int(fy)-2,.92)
    if c['wet']>0 and n==6: put(can[::-1]*.7,int(fy)-1,.8)
    put(can,Y0,1.)
    np.save(f'out/foot{n}.npy',im)
    o=np.clip(im,0,None); o=o/(1+.14*o); o=o*(.62+.62*smooth(.02,.55,o)); g=np.random.default_rng(n).normal(0,1,(H,W)).astype(np.float32); g=cv2.GaussianBlur(g,(0,0),.7)*.022
    o=np.clip(o,0,1)**(1/1.75); o=np.clip(o+g*(.4+o),0,1); r=((X-(x0+x1)/2)/(x1-x0))**2*4+((Y-(y0+y1)/2)/(y1-y0))**2*4; o=o*(1-.16*r)
    return (o*255).clip(0,255).astype(np.uint8)
if __name__=='__main__':
    os.makedirs('out', exist_ok=True)
    ids=[int(c) for c in sys.argv[1]]; W=int(sys.argv[2]); H=W*9//16; out=[]
    for n in ids:
        o=go(n,W,H); cv2.imwrite(f'out/foot{n}.png',o); out.append(o)
    if len(out)>1:
        k=2; rows=[np.hstack(out[i:i+k]) for i in range(0,len(out)-len(out)%k,k)]; cv2.imwrite('out/foots.png',np.vstack(rows))
