"""站着的循环：第 0 格就是“站定”，身子的晃取自真人站着不动那条（CMU 113_21），两段身子一模一样。  stand_loop.py"""
from stance import *
from finish_stand import dress
M=390; LAP=70
def sway_of(H,amp=1.15,raw=os.environ.get("RAW","/tmp/mocap/raw")):
    import mc3; mc3.RAW=raw; cl=Clip("113_21",1.5,9.5,(1.5,9.5),H.leg,walk=False); sw=Sway(cl,amp); m=M+LAP; n=sw.n; best=None
    def cyc(a,o):
        x=a[o:o+m]; w=sm(np.arange(LAP)/LAP)[:,None]; y=x[LAP:].copy(); y[M-LAP:]=x[M:]*(1-w)+x[:LAP]*w; return y      # 末尾 LAP 格慢慢换成开头前面那一截，头尾就接上了
    for o in range(0,n-m,3):
        q={k:cyc(getattr(sw,k),o) for k in "phtq"}; p=q["p"]
        for f in range(0,M,5):                                    # 从哪一格开始最靠近“站定”，又不在动
            c=np.linalg.norm(p[f])*300+np.abs(q["h"][f]).sum()*.6+np.abs(q["t"][f]).sum()*.4+np.linalg.norm(p[(f+1)%M]-p[f-1])*3000+np.abs(q["q"][f]).sum()*.2
            if best is None or c<best[0]: best=(c,o,f)
    c,o,f=best; q={k:np.roll(cyc(getattr(sw,k),o),-f,axis=0) for k in "phtq"}; print("取第",o,"格起，从",f,"开始，差",round(c,2)); return {k:v-v[0] for k,v in q.items()}
def sway(H,look=0.6,br=1.0):
    q=sway_of(H); t=np.arange(M); b=(1-np.cos(2*np.pi*2*t/M))/2*br                                                     # 喘气：一圈两口
    AP,AR,AH=.15,.40,.7
    def g(n):
        k=np.arange(n)%M; p=q["p"][k]*AP; p[:,0]+=p[:,1]*-0.8; h,s,l=q["h"][k]*AR,q["t"][k]*AR,q["q"][k]*look*AH; s[:,1]-=1.1*b[k]; arm=np.stack([0*b,1.2*b,1.4*b,0*b],1)[k]; l=np.stack([l[:,0],l[:,1]+.5*b[k]],1)
        return dict(pel=p,rot=h,tor=s,look=l,armR=arm,armL=arm*[1,1,.8,1])
    return g
if __name__=="__main__":
    H=Hero(); g=sway(H); T,o=build(H,{},n=2*M+4,sway=g); i=H.r.i
    for nm,(t,oo),held in (("站_背刀",(T,o),0),("站_拿刀",blade_hand(H,T,o),1)):
        if held:
            a=np.array([-8.0,9.0,27.0,10.0])+g(T["n"])["armR"]; q=[dirs(x,-1) for x in a]; t["armR"]=[np.array([x[0] for x in q]),np.array([x[1] for x in q])]; oo["follow"]=.35
        sts,I=solve(t,H,oo); save(H,sts,nm,{},root=np.zeros(t["n"])); d=np.fromfile(OUT+"/%s.bin"%nm,dtype=np.float32).reshape(-1,219); z=np.load(OUT+"/%s.npz"%nm); hd=z["head"]
        print(nm,"接头差(毫米)",round(float(np.abs(hd[M]-hd[2*M]).max()*1000),3),"第0格和站定差(毫米)",round(float(np.abs(hd[M]-hd[0]).max()*1000),2)); d[M:2*M].tofile(OUT+"/%s.bin"%nm); np.savez_compressed(OUT+"/%s.npz"%nm,**{k:(z[k][M:2*M] if z[k].ndim and len(z[k])>=2*M else z[k]) for k in z.files}); dress(nm,[[0,held]],loop=True)
        P=hd[M:2*M]; rng=lambda b:np.ptp(P[:,i[b]],axis=0)*100; print("  晃多少(cm)",{b:rng(b).round(1).tolist() for b in ("hips","chest","head","hand_L","hand_R")},"脚",float(np.abs(np.diff(P[:,[i["foot_R"],i["foot_L"]]],axis=0)).max()*100).__round__(4))
