"""出雨：python make_rain.py 层名 → /tmp/sfx/out/rain/层名.npy（每一层自己的长度，首尾相接）"""
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from zc.rain import *
OUT='/tmp/sfx/out/rain/'; os.makedirs(OUT,exist_ok=True)
SECS=dict(far=43.,dense=47.,big=53.,pool=41.,eave=37.,wet=31.,under=43.)
def banks(rng,hard=1.3,k=96,which=('film','puddle','moss')): return {s:Bank(rng,s,BINS,k,hard=hard if s=='film' else 1.) for s in which}
def layer(nm):
    rng=np.random.default_rng(sum(map(ord,nm))*7+11); T=SECS[nm]; n=smp(T); g=gust(rng,n,.13)
    if nm=='far':          # 山坡、屋顶、水面上的雨，远处连成一整片
        y=wash(rng,T,[(60,-30),(140,-13),(300,-5),(600,-1),(1200,0),(2500,-4),(5000,-10),(9000,-18),(14000,-28)])*1.; y/=rms(y); b=banks(rng,1.,64); z=ring(rng,b,dict(film=.55,puddle=.15,moss=.3),T,6,18,gustv=g,most=9000); return y*.6+z/rms(z)*.8
    if nm=='dense':        # 脚边到五米，青石板上密密的一层
        b=banks(rng); P=[(-.7,1.3,.35),(1.1,2.4,.6),(2.6,1.9,.4)]; m=dict(film=.86,puddle=.02,moss=.12); y=ring(rng,b,m,T,.35,1.6,lo=1.3,gustv=g,puddles=P)+ring(rng,b,m,T,1.6,5,gustv=g,puddles=P); return y+circ(y,lane_ir(rng))
    if nm=='big':          # 大颗的，一下一下听得清
        b=banks(rng,1.2,120); m=dict(film=.9,puddle=.03,moss=.07); y=ring(rng,b,m,T,.45,3.,lo=2.7,gustv=g,most=42,puddles=[(-.9,1.2,.4),(.8,1.9,.5)]); return y+circ(y,lane_ir(rng,g=-18))
    if nm=='pool':         # 水洼
        b=banks(rng,1.,120,('puddle',)); y=ring(rng,b,dict(puddle=1.),T,.6,2.6,lo=1.8,gustv=g,most=38); return y+circ(y,lane_ir(rng,g=-20))
    if nm=='eave':         # 檐口一排滴水
        pts=[(-62,1.15,.83,2.9),(-31,1.35,1.27,3.5),(-8,1.6,.61,2.2),(17,1.5,1.49,4.1),(39,1.3,.71,2.5),(66,1.1,1.07,3.2),(88,1.5,1.9,3.8),(-95,1.7,1.63,2.7)]; y=drips(rng,T,pts,plop=.65,click=1.3); return y+circ(y,lane_ir(rng,g=-19,tail=.45,dark=2600))
    if nm=='wet':          # 石沟里的细流
        y=trickle(rng,T,-48,1.8,150)+.6*trickle(rng,T,72,2.6,110,1.9); return y+circ(y,lane_ir(rng))
    if nm=='under':        # 檐外那片雨：隔着一步，从正前方扑过来
        b=banks(rng,1.15); m=dict(film=.8,puddle=.06,moss=.14); y=ring(rng,b,m,T,1.2,3.2,gustv=g,front=1.05)+ring(rng,b,m,T,3.2,9,gustv=g,front=1.05); return y+circ(y,lane_ir(rng,g=-9,tail=.45))
if __name__=='__main__':
    if sys.argv[1].startswith('T='): SECS={k:float(sys.argv[1][2:]) for k in SECS}; OUT=OUT.rstrip('/')+'48/'; os.makedirs(OUT,exist_ok=True); sys.argv.pop(1)          # 三种成品垫底：各层一样长，合起来还能首尾相接
    for nm in sys.argv[1:]:
        t=time.time(); y=layer(nm); y=hp(np.r_[y,y],70,2)[len(y):]; np.save(OUT+nm+'.npy',y.astype(np.float32)); print(nm,round(time.time()-t,1),'s 响度',round(lufs(y),1),'峰',round(20*np.log10(np.abs(y).max()),1),'峰比',round(20*np.log10(np.abs(y).max()/rms(y)),1))
