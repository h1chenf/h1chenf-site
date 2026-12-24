"""上底色：给整只每个顶点算 底色、粗糙度、高光、蜡透。骨、蜡、铁、黑甲、布五种，再按凹凸（磨亮的棱、积灰的沟）和位置（离冠、肩越远骨色越往铁灰走）变化。
颜色照三视图量的；进游戏怎么画另说，这里只管固有色。 用法：paint.py 输出.png 视角,中心x,中心py,倍率,宽,高 … [--ref] [--fast]"""
import sys, time, numpy as np
from sdfkit import *
from body import *
from shards import noise3
import look, render
TONE=.75
L_=lambda c: np.asarray(render.srgb(c),np.float32)
def ramp(x,a,b): return np.clip((x-a)/(b-a),0,1).astype(np.float32)
def mix(a,b,k): k=np.asarray(k,np.float32); return a+(b-a)*(k[:,None] if k.ndim else k)
def curv(V,Q,N,its=(2,14)):
    """几个尺度的凹凸：正=沟，负=棱；按边长归一。"""
    E=np.linalg.norm(V[Q[::50,0]]-V[Q[::50,1]],axis=1).mean(); S=V.copy(); o=[]; d=0
    for n in its: S=smoothc(S,Q,n-d); d=n; o.append((((S-V)*N).sum(1)/E).astype(np.float32))
    return o
def fields(S):
    """慢的部分（凹凸、噪声）算一次存起来，只调颜色时直接读。"""
    import os, hashlib
    V,Q,N,M,P,A=S; key=hashlib.md5((str([(p,a,b) for p,a,b in P])+str(V[::997].sum())+'f3').encode()).hexdigest()[:12]; fn=look.W+f'cache/fd_{key}.npz'
    if os.path.exists(fn): return dict(np.load(fn))
    from concurrent.futures import ThreadPoolExecutor
    z=V[:,2]; x,y=V[:,0],V[:,1]; ax=np.abs(x); dx,dy,dz=ax-62,y-30,z-(GZ-232.); r=np.sqrt(dx*dx+dy*dy+dz*dz)+1e-3
    J=dict(rad=(np.stack([dx/r*13,dy/r*13,dz/r*13+r/70],1),5),ver=(np.stack([x/2.6,y/2.6,z/34],1),6),big=(V/17,7),fine=(V/1.3,8),stp=(np.stack([x/1.5,y/2.5,z/90],1),9),weave=(np.stack([(x+y)/.9,z/5,(x-y)/.9],1),12),mid=(V/5.5,13))
    with ThreadPoolExecutor(4) as ex: fc=ex.submit(curv,V,Q,N); F={k:f.result().astype(np.float32) for k,f in [(k,ex.submit(noise3,*v)) for k,v in J.items()]}; F['c1'],F['c2']=fc.result()
    np.savez(fn,**F); return F
PROP={'lance':(.80,.70,(1,1,1)),'wing':(.74,.82,(.99,1,1.03)),'hook':(.70,.68,(.95,1.0,1.09))}      # 道具：骨蜡的压亮系数，铁的压亮系数，骨蜡偏色
def paint(S):
    V,Q,N,M,P,A=S; n=len(V); F=fields(S); z=V[:,2]; py=GZ-z; x,y=V[:,0],V[:,1]; ax=np.abs(x); c1,c2=F['c1'],F['c2']; big,fine,mid,ver=F['big'],F['fine'],F['mid'],F['ver']
    part=np.zeros(n,np.int8); names=[p[0] for p in P]
    for i,(p,a,b) in enumerate(P): part[a:b]=i
    is_=lambda *k: np.isin(part,[names.index(q) for q in k if q in names])
    wing,arm,body=is_('wing_L','wing_R'),is_('arm_L','arm_R'),is_('body')
    st=np.where(wing,F['rad'],ver)
    cav=np.clip(1-A,0,1)**1.15; groove=np.clip(c1*1.5,0,1)*.6+np.clip(c2*.55,0,1)*.6; edge=np.clip(-c1*1.7,0,1)*.55+np.clip(-c2*.55,0,1)*.65
    C=np.zeros((n,3),np.float32); R=np.zeros(n,np.float32); K=np.zeros(n,np.float32); W=np.zeros(n,np.float32)
    # 骨：离冠、肩越远越灰
    w=np.ones(n,np.float32); bk=np.interp(py,[200,250,330,370,400,470,560,640,700,860,950],[.95,.80,.50,.42,.55,.44,.34,.40,.26,.20,.22]); sp=ramp(y,8,22)*(1-ramp(ax,8,30))*(1-ramp(py,372,396)); w=np.where(body,np.maximum(bk,sp*.92),w); w=np.where(arm,np.interp(py,[270,360,430,482,496,530,585],[.15,.26,.28,.46,.16,.12,.10]),w).astype(np.float32); w=np.clip(w+(big-.5)*.22,0,1)
    bone=mix(L_((94,91,88)),L_((221,213,203)),w); bone=mix(bone,bone*np.array([.70,.65,.58],np.float32),ramp(st,.50,.86)*(.42+.3*(1-w))); bone=mix(bone,L_((244,240,234)),np.clip(edge*.62*(.25+.75*w),0,1)); dirt=mix(L_((92,80,67)),L_((42,39,37)),1-w); bone=mix(bone,dirt,np.clip(groove*.72+cav*.85,0,.95)); bone=bone*(.93+.14*fine)[:,None]*np.where(arm,1-.42*ramp(py,488,500),1).astype(np.float32)[:,None]
    # 蜡：竖条，沟里发暖发褐，越往下越旧
    wax=mix(L_((226,216,204)),L_((194,178,162)),ramp(F['stp'],.42,.9)*.7); wax=mix(wax,wax*np.array([.84,.79,.72],np.float32),ramp(py,420,700)); wax=mix(wax,L_((247,243,236)),np.clip(edge*.8,0,.8)); wax=mix(wax,L_((120,101,84)),np.clip(groove*.85+cav*.70,0,.92))
    tr=is_('trap')      # 地上的蜡刺：一整滩新化开的蜡，奶白，根里和缝里是灰黑的烟灰
    if tr.any():
        zz=z-(GZ-840); q=np.sqrt(((V[:,0]-10)/235)**2+((V[:,1]-40)/190)**2); ash=np.clip(cav*.95+groove*.45,0,1)*(1-ramp(zz,90,240)*.7)*.75+(1-ramp(q,.45,1.15))*(1-ramp(zz,30,75))*np.clip(fine*1.1-.05,0,1)*.85; w1=mix(mix(L_((194,189,174)),L_((221,216,202)),big*.6+edge*.4),L_((238,234,222)),ramp(zz,150,420)*.6+edge*.3); wax=np.where(tr[:,None],mix(mix(w1,L_((150,142,124)),np.clip(cav*.8,0,.5)),L_((66,65,66)),np.clip(ash,0,.90)),wax).astype(np.float32)
    # 铁片和黑甲：棱上磨亮，面上有一块块不匀的灰
    steel=mix(L_((36,35,37)),L_((66,63,61)),ramp(big,.25,.8)*.6+ramp(mid,.55,1)*.4); steel=mix(steel,L_((150,144,136)),np.clip(edge*.70,0,.75)); steel=mix(steel,L_((15,15,17)),np.clip(groove*.7+cav*.85,0,.95))
    dark=mix(L_((25,25,28)),L_((40,40,43)),ramp(big,.2,.85)*.7+ramp(st,.55,.95)*.3); dark=mix(dark,L_((92,90,89)),np.clip(edge*.60,0,.6)); dark=mix(dark,L_((10,10,12)),np.clip(groove*.7+cav*.85,0,.95))
    hem=np.interp(py,[300,780,950],[0,.12,.55]); run=ver*.6+F['stp']*.4; cloth=mix(L_((33,33,35)),L_((58,58,61)),ramp(big,.2,.9)*.15+ramp(run,.35,.75)*.35+F['weave']*.25+edge*.5); cloth=mix(cloth,L_((72,69,66)),np.clip(hem*ramp(run,.42,.78)+edge*.35,0,.6)); cloth=mix(cloth,L_((8,8,10)),np.clip(groove*.35+cav*.6,0,.9))
    hole=np.broadcast_to(L_((13,12,13)),(n,3))
    for k,(c,ro,sp_,wr) in {0:(dark,.62,.10,0),1:(steel,.50,.13,0),2:(bone,.58,.10,.25),3:(dark,.7,.1,0),4:(hole,.9,.02,0),5:(wax,.44,.16,.40),6:(cloth,.88,.03,.10)}.items(): m=M[:,k]; C+=c*m[:,None]; R+=ro*m; K+=sp_*m; W+=wr*m
    if M.shape[1]>7:      # 图上那一处有多亮，就把固有色往那边拉一半：骨缝更深、磨亮的地方更亮
        T=M[:,7]; k=T>1e-4; Y=C@np.array([.2126,.7152,.0722],np.float32); tg=np.clip(np.where(T<=.04045,T/12.92,((np.maximum(T,0)+.055)/1.055)**2.4),.004,.9); mt=np.interp(T,[.14,.24,.40,.62],[2.1,1.55,1.0,.62]); gn=1.15*(M[:,2]+M[:,5]+M[:,6])+mt*(M[:,0]+M[:,1]+M[:,3])+1.15*M[:,4]; pg=np.ones(n,np.float32)
        for k_,(gb,gi,_) in PROP.items(): m_=is_(k_); pg[m_]=(gb*(1-M[:,0]-M[:,1]-M[:,3])+gi*(M[:,0]+M[:,1]+M[:,3]))[m_]      # 单件道具各自再提一点亮
        gn=gn*pg; q=np.where(k,np.clip(tg/np.maximum(Y*np.maximum(gn,.6),.004),.10,3.2+7*(M[:,0]+M[:,1]+M[:,3]))**TONE,1);      # 铁和黑甲自己还会反光，目标要压低
        C=C*q[:,None]; soft=np.clip(M[:,2]+M[:,5],0,1)*k; C=mix(C,L_((104,84,66))*.62,np.clip((.60-T)/.34,0,1)*.62*soft)      # 骨和蜡的暗处偏褐
        for k_,(_,_,tint) in PROP.items(): m_=is_(k_); C[m_]*=1+(np.array(tint,np.float32)-1)*soft[m_][:,None]      # 道具上的蜡和骨刃比身上的更白
    K=K*(1-.85*np.clip(cav+groove*.5,0,1)); R=np.clip(R+(fine-.5)*.14+(mid-.5)*.12+groove*.15-edge*.05,.22,.95); K=np.where((M[:,2]>.5)&(w<.6),K+.12*(1-w),K)
    return C,R.astype(np.float32),K.astype(np.float32),W
SOFT=[(render.ldir(-22,50),(1.0,.985,.965),2.35,13,True),(render.ldir(40,24),(.86,.92,1.0),.55,0,False),(render.ldir(150,36),(.95,.97,1.0),1.05,9,True),(render.ldir(-146,30),(1.0,.97,.93),.70,0,False)]
def env(r):
    """假环境：头顶一块大柔光，左右两条灯带，地面微亮。给铁和黑甲出反光。"""
    up=r[:,2]; s=np.clip((up-.15)/.75,0,1)**1.5*1.05; return s+.55*np.exp(-((r[:,0]+.78)/.20)**2)*np.exp(-((up-.1)/.5)**2)+.42*np.exp(-((r[:,0]-.82)/.16)**2)*np.exp(-((up-.05)/.5)**2)+.10*np.clip(-up,0,1)
def shot(S,PT,yaw,cx,py,k,w,h,pitch=0,ss=2,ns=16,bg=(226,225,223),lights=SOFT,expo=1.0):
    from clay import ROT
    V,Q,N,M,P,A=S; C,R,K,W=PT; s=Shot(V,Q,yaw=yaw,pitch=pitch,W=w,H=h,cx=cx,cz=fz(py),scale=k,ss=ss); L=[(ROT(l,yaw),c,i,so,ca) for l,c,i,so,ca in lights]
    return s.image(render.light(s,V,Q,N,A,s.attr(C),s.attr(R),s.attr(K),L,ns=ns,amb=((.40,.41,.44),(.17,.165,.16)),expo=expo,wrap=s.attr(W),env=env),bg=bg)
if __name__=='__main__':
    from PIL import Image
    t=time.time(); fast='--fast' in sys.argv; S=look.scene(*((1400,24) if fast else (2000,48))); PT=paint(S); print('上色',round(time.time()-t,1)); ims=[]
    for q in [a for a in sys.argv[2:] if not a.startswith('--')]:
        q=[float(v) for v in q.split(',')]; y_,cx,p,k,w,h=q[:6]; w,h=int(w),int(h); im=shot(S,PT,y_,cx,p,k,w,h,*(q[6:7] or [0]),ns=5 if fast else 16)
        if '--ref' in sys.argv and y_ in (0,90,180): ims.append(look.refcrop({0:'front',90:'side',180:'back'}[int(y_)],cx,p,k,w,h))
        ims.append(im)
    Image.fromarray(strip(ims)).save(sys.argv[1]); print(round(time.time()-t,1),'s')
