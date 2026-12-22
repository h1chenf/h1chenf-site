"""身上的主要甲件和骨筋：胯骨架、大腿护圈、膝甲、小腿叠甲、踝圈、腰侧叠带、脊骨刃、骶骨饰、胸骨脊和肋。坐标都从三视图量，投到底形表面。"""
import numpy as np
from sdfkit import *
from body import *
from strands import lift, lay, lines, REG, mx, bone_or_steel
STEEL,BONE=1,2
def on(b,view,pts,off,s=1):
    """视图像素点列 → 表面外 off 处的 3D 点。front 用图左半（角色右侧），s=+1 时翻到左侧；side 默认左侧，s=-1 镜像。
    落在剪影外的点：先找最近的剪影内点，再往外补回差的距离（甲件翘出身体的部分就是这么来的）。"""
    P=np.asarray(pts,float); off=np.broadcast_to(off,(len(P),)); Q=P.copy()
    if view=='front' and s>0: Q[:,0]=2*CXF-Q[:,0]
    fl=(view=='side' and s<0); X,N,fc=lift(b,view,Q,flip=fl); bad=np.isnan(X[:,0])
    if bad.any():
        c={'front':(CXF+(58 if s>0 else -58)) if P[:,1].mean()>500 else CXF,'back':CXB,'side':CYS+(10 if P[:,1].mean()>660 else -4)}[view]
        for i in np.flatnonzero(bad):
            d=np.sign(c-Q[i,0]); q=np.repeat(Q[i:i+1],60,0); q[:,0]+=d*np.linspace(.4,24,60); Xi,Ni,_=lift(b,view,q,flip=fl); ok=np.flatnonzero(~np.isnan(Xi[:,0]))
            if len(ok): j=min(ok[0]+2,59); j=j if not np.isnan(Xi[j,0]) else ok[0]; sh=abs(q[j,0]-Q[i,0]); X[i]=Xi[j]+unit(Ni[j])*sh*.9; N[i]=Ni[j]
        ok=~np.isnan(X[:,0]); i=np.arange(len(X)); X=np.stack([np.interp(i,i[ok],X[ok,k]) for k in range(3)],1); N=np.stack([np.interp(i,i[ok],N[ok,k]) for k in range(3)],1)
    N=unit(np.stack([np.convolve(np.pad(N[:,k],4,mode='edge'),np.ones(9)/9,'valid') for k in range(3)],1)); return X+N*off[:,None],N
def band(f,b,view,pts,rx,ry=None,off=1.0,s=1,k=1.0,e=1.45,mat=STEEL,tilt=0.0,step=1.5):
    C=curve(np.asarray(pts,float),step=1.5); u=arclen(np.c_[C,np.zeros(len(C))]); u=u/u[-1]; off=np.interp(u,np.linspace(0,1,len(off)),off) if np.ndim(off) else off; X,N=on(b,view,C,off,s); X=np.stack([np.convolve(np.pad(X[:,i],3,mode='edge'),np.ones(7)/7,'valid') for i in range(3)],1); T=tangents(X); S=unit(np.cross(T,N)); S=S*np.cos(tilt)+N*np.sin(tilt)
    val=lambda r: np.interp(u,np.linspace(0,1,len(r)),r) if np.ndim(r) else np.full(len(u),r); R=val(rx); Ry=val(ry) if ry is not None else R
    if e<2.2: f.shard(X,N,S,R,R,Ry*1.12,Ry*.8,k=k,e=min(e,1.45),mat=mat,rnd=.22,tag='armor')
    else: f.chain(X,R,Ry,side=S,k=k,e=e,mat=mat,tag='armor')
    return X
def armor(f,b,rng):
    for s in (1,-1):
        B=lambda view,pts,rx,**kw: band(f,b,view,pts,rx,s=s,**kw)
        # 胯：两根主骨 + 交叉骨
        B('front',[(457,387),(454,400),(450,414),(445,427),(440,440),(436,452),(432,468)],[1.2,2.2,2.3,2.0,2.0,1.8,1.0],off=1.2)
        B('front',[(457,387),(462,400),(468,414),(474,428),(479,441),(482,456)],[1.4,2.7,2.7,2.4,1.9,.9],off=1.4)
        B('front',[(460,393),(466,405),(473,417),(480,428)],[.8,1.5,1.5,.8],off=1.0)
        # 大腿护圈：离开大腿一点的厚骨边
        B('front',[(470,460),(463,449),(456,445),(448,448),(440,456),(434,465),(431,478),(430,494),(429.5,512),(429.5,532),(431,556)],[1.0,2.6,3.2,3.1,3.0,2.7,2.3,1.8,1.4,1.0,.3],off=1.9,k=1.2,e=1.7)
        B('front',[(470,460),(474,468),(478,480),(480,494)],[1.4,1.6,1.2,.3],off=1.0)
        # 大腿正面骨条
        B('front',[(460.5,449),(458,462),(456,478),(456.5,491),(457,504),(456,518),(454,535),(451,555),(448.5,575),(447,594)],[1.0,1.4,1.8,2.7,3.9,3.6,2.8,2.0,1.5,1.4],ry=[1.0,1.2,1.4,1.8,2.2,2.0,1.7,1.4,1.2,1.2],off=.7,e=1.5)
        # 膝甲：上片前突成锋，压住下面的长尖片；中间一条脊
        B('front',[(445,641),(443,655),(441,675),(439,693),(437.5,713)],[13.5,14.0,10.5,5.6,.4],ry=[6.5,7.2,6.0,3.8,.5],off=[.0,.4,.6,.6,.4],e=1.05,k=.5)
        B('front',[(447.5,590),(446.5,604),(445.5,620),(444.6,635),(444,646),(443.8,651)],[.8,4.0,8.6,12.4,13.4,12.6],ry=[.8,3.6,7.2,10.0,10.4,8.8],off=[.6,.8,1.2,1.8,1.8,1.6],e=1.02,k=.45)
        for q in ((-1,0),(1,0)): B('front',[(444.5+q[0]*12.6,646),(444.8+q[0]*8.4,634),(445.6+q[0]*4.6,618),(446.6,602)],[1.1,1.0,.9,.4],off=[1.4,3.2,3.6,3.0],k=.6)
        B('front',[(427,676),(423.5,660),(423,646),(426,630),(431,611)],[.6,2.2,3.0,2.2,.3],off=[.4,1.2,2.2,2.6,3.2],e=1.6,k=1.0)
        B('front',[(471,676),(474,660),(474,646),(470,632),(463,616)],[.5,1.8,2.4,1.8,.3],off=[.4,1.0,1.8,2.2,2.8],e=1.6,k=1.0)
        B('front',[(423,650),(431,655),(438,664),(441,676)],[1.6,1.3,1.2,.5],off=1.0); B('front',[(474,650),(466,657),(456,668),(449,682)],[1.6,1.4,1.2,.5],off=1.0)
        # 胫骨脊和几条长筋
        B('front',[(437.5,706),(435.5,730),(434,760),(432.5,790),(431,820),(428,848)],[1.6,1.7,1.5,1.3,1.4,2.0],off=.8,e=1.6)
        for p in ([(428,688),(426,715),(427,750),(429,790),(427,830),(420,856)],[(446,692),(446,720),(442,756),(438,795),(437,835),(438,856)],[(460,690),(456,715),(449,750),(443,785),(441,825)],[(468,712),(462,738),(453,770),(446,805)]):
            B('front',p,[.5,1.5,1.5,1.2,1.1,.5],off=.3,k=1.1)
        # 小腿侧面叠甲
        v=1 if s>0 else 3; sp=48.0*s
        for poly,h,g in (([(452,668),(470,666),(488,694),(486,708),(458,690)],2.0,(0,-.03)),([(456,694),(487,711),(478,738),(457,716)],1.7,(0,-.03)),([(487,712),(495,732),(488,752),(470,732)],1.5,(0,-.02)),([(432,664),(449,672),(456,694),(446,704),(430,684)],1.3,(0,-.02))):
            f.plate(v,[(sy(a),fz(c)) for a,c in poly],h=h,grad=g,hmin=.3,hmax=3.2,split=sp,bevel=.7,k=.4,mat=STEEL)
        # 踝圈 + 靴面盾 + 靴脊
        ang=np.linspace(0,2*np.pi,61); a0=np.radians(FOOTYAW)
        for p0,wv,ph,r,o in ((859,4.6,0,2.0,1.6),(871,3.4,.5,1.5,1.2)):
            pz=p0-wv*np.cos(2*(ang+ph*.0))+1.0*np.sin(3*ang+ph); d=np.stack([np.sin(ang+a0),-np.cos(ang+a0),0*ang],1); O=np.stack([np.full(61,ANK[0]),np.full(61,ANK[1]+(0 if p0<865 else 1.5)),fz(pz)],1); O2=O+d*40; t=b.trace(O2 if s>0 else mirror(O2),-d if s>0 else mirror(-d),60); X=(O2 if s>0 else mirror(O2))+(-d if s>0 else mirror(-d))*(np.where(t>0,t,25)-o)[:,None]; f.chain(X,r*(1+.25*np.cos(2*ang)),k=1.0,mat=STEEL,tag='armor')
            for q in (15,46):
                dd=unit((d[q] if s>0 else mirror(d[q]))+np.array([0,0,.55])); C=curve([X[q]-dd*2,X[q],X[q]+dd*6.5+[0,0,1]],step=.8); w=np.linspace(0,1,len(C)); f.chain(C,1.7*(1-w)**.8+.15,k=1.0,mat=STEEL,tag='armor')
        fm=(lambda P: P) if s>0 else mirror
        def boot_line(pts,rx,ry=None,off=.8,k=.9,e=1.6):
            """靴面上的线：pts=(前向 f, 横向 s, 高 z 起始)，从上方/前方投到靴面。"""
            C=curve(np.array(pts,float),step=1.4); O=fm(foot(C)); D=fm(foot(np.c_[C[:,0]-6,C[:,1]*0.0,C[:,2]-10])-foot(C)); D=unit(D); t=b.trace(O-D*30,D,60); X=O-D*30+D*(np.where(t>0,t,30))[:,None]; N=b.grad(X); X=X+N*off; T=tangents(X); u=np.linspace(0,1,len(X)); val=lambda r: np.interp(u,np.linspace(0,1,len(r)),r); f.chain(X,val(rx),val(ry or rx),side=np.cross(T,N),k=k,e=e,mat=STEEL,tag='armor')
        boot_line([(12,0,99),(19,0,84),(27,0,66),(37,0,46)],[1.0,6.4,5.6,1.4],[1,3.0,2.6,1.2],off=.8,e=1.2)
        boot_line([(35,0,50),(48,0,32),(64,0,19),(82,0,9),(97,0,4)],[1.5,1.7,1.6,1.3,.5],off=.5)
        for q in (1,-1):
            boot_line([(24,2*q,70),(28,8*q,54),(40,11*q,36),(56,11*q,20),(74,7*q,9)],[1.2,1.4,1.3,1.1,.4],off=.3)
            boot_line([(8,8*q,92),(8,12*q,74),(18,13*q,54),(28,13*q,40)],[1.2,1.3,1.1,.4],off=.3)
            boot_line([(48,1*q,32),(46,8*q,28),(38,13*q,24)],[1.2,1.1,.4],off=.3)
        # 腰侧叠带：四道下沿翘起的宽带
        for pts,w in (([(405,417),(411,404),(421,394),(436,388.5),(451,389),(466,395),(476,404)],5.2),([(404,430),(411,417),(422,408),(437,403),(453,405),(468,410),(478,418)],5.2),([(407,442),(416,431),(428,424),(443,420),(458,423),(470,429)],5.0),([(414,452),(424,443),(438,438),(452,441),(464,449)],4.6)):
            B('side',pts,[1.0]+[w]*5+[1.2],ry=[.6,1.7,1.9,1.9,1.9,1.7,.6],off=.9,e=2.4,k=.5,tilt=-.20*s)
        B('side',[(406,438),(414,447),(424,455),(436,463),(450,474),(462,486)],[1.4,2.6,2.8,2.5,2.0,.6],off=1.4,e=1.6)
        # 肩胛骨叶、骶骨饰
        X=lambda pts: [(CXB-x*s,p) for x,p in pts]
        for pts,r in (([(41,250),(29,261),(17,275),(13,300),(8,325),(2,354)],[1.0,1.9,2.2,1.9,1.6,.6]),([(38,268),(30,284),(24,300),(20,318)],[.6,1.3,1.2,.3]),([(17,275),(9,268),(2,262)],[1.6,1.2,1.4]),([(13,300),(7,292),(1,284)],[1.4,1.0,1.4]),([(1,254),(9,246),(18,233)],[2.2,1.8,.2]),([(1,257),(10,253),(21,248)],[2.2,1.8,.2]),
            ([(34,414),(24,426),(12,441),(0,454)],[1.2,1.7,2.0,2.4])):
            band(f,b,'back',X(pts),r,off=1.0,k=1.4,mat=BONE if pts[0][1]<330 else STEEL)
        # 胸肋：从胸骨脊往外上走（面纱挡住的地方也做实）
        for i in range(7):
            p=300+17*i; w=62-abs(p-300)*.20; band(f,b,'front',[(CXF+s*2,p+16),(CXF+s*12,p+11),(CXF+s*26,p),(CXF+s*(w*.72),p-13),(CXF+s*(w*.86),p-24)],[1.8,1.7,1.5,1.2,.3],off=.4,k=1.2,s=-1)
        B('front',[(500,430),(492,424),(484,414),(478,402),(474,392)],[1.6,1.8,1.6,1.2,.4],off=.6); B('front',[(506,462),(496,456),(487,446),(481,436)],[1.6,1.8,1.6,.5],off=.6)
    # 中线：脊骨刃、骶尖、胸骨脊
    band(f,b,'back',[(CXB,p) for p in (204,222,240,262,285,310,340,374)],[1.6,3.4,5.0,5.6,4.6,3.8,2.7,.3],ry=[1.6,3.4,5.0,5.2,4.4,3.8,2.7,.3],off=[.4,.8,1.4,1.6,1.6,1.4,1.0,.3],e=1.2,k=1.2,mat=BONE)
    band(f,b,'back',[(CXB,p) for p in (380,392,402)],[.4,1.8,2.2],off=.6,e=1.4,mat=BONE); band(f,b,'back',[(CXB,p) for p in (432,446,462,480,500)],[1.2,2.6,3.2,2.2,.3],off=.8,e=1.3)
    band(f,b,'front',[(CXF,p) for p in (252,270,300,340,380,420,446,474)],[.8,2.6,3.8,3.2,2.8,2.4,3.0,.4],off=.6,e=1.25,k=1.4)
def strands_body(f,b,rng,parts,minlen=15,rmin=.9):
    """描线稿里够长够强的线做成真筋络。"""
    from concurrent.futures import ThreadPoolExecutor
    def bb(ps): a=np.array(sum(ps,[])); return tuple(int(v) for v in (a[:,0].min()-2,a[:,1].min()-2,a[:,0].max()+3,a[:,1].max()+3))
    jobs=[]
    for v,R in REG.items():
        for n,p in R.items():
            if n not in parts: continue
            jobs.append((v,[[list(q) for q in p]]))
            if v=='front': jobs.append((v,[[list(q) for q in mx(p)]]))
            if v=='back' and n!='torso': jobs.append((v,[[list(q) for q in mx(p,2*CXB)]]))
    with ThreadPoolExecutor(4) as ex: R=list(ex.map(lambda j:(j[0],lines(j[0],bb(j[1]),poly=j[1])),jobs))
    c=0
    for v,L in R:
        L=[t for t in L if t['len']>=minlen and np.mean(t['r'])>rmin]
        for fl in ((False,True) if v=='side' else (False,)): c+=lay(f,b,L,v,rng,flip=fl,matf=bone_or_steel,k=.8,rk=.45,r0=.3,emb=.3,minl=10)
    return c
