"""单听过得去、连着放却像猪叫的，放回那一招里再挑一回：前后几声照时间表摆好，垫六截雨。pick_ctx.py 名字...（先跑过 make4、levels4）"""
import sys; sys.path.insert(0,'/tmp/sfx/src')
import make4 as M; from make4 import *; import glob
LV=json.load(open('/tmp/sfx/final/levels.json')); R0=np.load('/tmp/sfx/out/rain48/甲.npy',mmap_mode='r')
A=[('claw',30),('red',36),('drop',48),('dive',53),('claw',58),('strike',66),('tug',75)]; H=[('red2',0),('kick',6),('kick',23),('skid',44),('red',78),('dive',95),('burst',108)]
CTX=dict(drop=(A,.4,2.),strike=(A,.6,2.),tug=(A,.6,2.4),claw=([('claw',0),('claw',21),('claw',40),('claw',60),('red',66),('drop',78)],0.,1.6),kick=(H,0.,1.4),skid=(H,.2,1.5),burst=(H,1.2,2.4),flick=([('dip',31),('red',35),('drag',60),('flick',106)],1.2,2.8),drag=([('dip',31),('red',35),('drag',60),('flick',106)],.6,2.),leap=([('leap',42),('grab',79),('claw',117)],.3,1.6),grab=([('leap',42),('grab',79),('claw',117)],.6,2.),pop=([('struggle',-30),('pop',50),('land',99)],.3,1.6),struggle=([('tug',0),('struggle',21),('struggle',111)],0.,3.),stuck=([('gold',45),('stab',61),('stuck',76),('pop',147)],1.,2.6),
 sweep=([('gold',0),('wring',0),('sweep',20)],0.,1.),neck=([('bead',0),('neck',37)],.2,1.4))
FIN={}
def fin(k):
    if k not in FIN: FIN[k]=[sf.read(p)[0]*db(LV[FOES[k][1].split('_',1)[1]]) for p in sorted(glob.glob(f'{OUT}{FOES[k][1]}/{k}_*.wav'))]
    return FIN[k]
def ctx(a):
    k,s,y=a; L,t0,t1=CTX[k]; y=fade(hp(y,24,2),0,.008); y=y*10**(-1.5/20)/np.abs(y).max()*db(LV[FOES[k][1].split('_',1)[1]]); v=[]
    for r in range(8):
        N=smp(t1+1.3); z=np.zeros((N,2)); g=np.random.default_rng(r)
        for q,t in L:
            x=y if q==k else fin(q)[int(g.integers(len(fin(q))))]; j=smp(t/60); x=x[max(-j,0):]; j=max(j,0); m=min(len(x),N-j)
            if m>0: z[j:j+m]+=x[:m]
        o=int(g.integers(0,len(R0)-N-1)); m=(z+np.asarray(R0[o:o+N],float)*db(-7)).mean(1); Q=np.max([np.asarray(score(m[smp(t):smp(t)+smp(.975)])).reshape(-1,len(names)).max(0) for t in np.arange(t0,t1,.16)],0); v.append([Q[j] for j,_ in SHUN])
    return k,s,np.mean(v,0)
if __name__=='__main__':
    wetbank(); K=sys.argv[1:]; L=[(k,5000+137*list(FOES).index(k)+i) for k in K for i in range(36)]
    with ProcessPoolExecutor(4) as ex:
        R=list(ex.map(one,L,chunksize=4)); C={k:sorted((r for r in R if r[0]==k),key=lambda r:-r[2])[:12] for k in K}; V={(a,b):c for a,b,c in ex.map(ctx,[(k,r[1],r[4]) for k in K for r in C[k]],chunksize=2)}
    for k in K:
        d,n=FOES[k][1:3]; bad=lambda r:sum(max(0.,x-l) for x,(_,l) in zip(V[(k,r[1])],SHUN)); A=sorted(C[k],key=lambda r:-(r[2]-3.*bad(r))); B=A[:n]; m=np.median([r[5] for r in R if r[0]==k]); write(d,k,[r[4]*10**(np.clip(m-r[5],-3,3)*.6/20) for r in B])
        print(f"{k:9s}留 {[r[1]%1000 for r in B]} 连着放的毛病 {np.round([bad(r) for r in B],2)} 十二遍里最坏 {max(map(bad,A)):.2f} 单听的分 {np.round([r[2] for r in B],2)} 最高 {C[k][0][2]:.2f}",flush=True)
