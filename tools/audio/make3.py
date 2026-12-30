"""不靠用户挑就能先做的那几样：挥刀、挨打、碎掉、落地、灼退。每种做几十遍，刷掉不对劲的，留最像样的几遍，存成品。
用法 make3.py 挥刀|挨打|碎掉|落地|灼退 [只做哪几种，逗号隔开]"""
import sys,os,time,json,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from zc.body import *; from hear import score,names; from make_all import loud,ix,OUT
from concurrent.futures import ProcessPoolExecutor
BODY=('0裸影','1缝腕','2裹躯','3披衣')
SW=dict(jia='甲_薄',yi='乙_沉',bing='丙_撕'); HU=dict(jia='甲_闷',yi='乙_裂'); SH=dict(jia='甲_散',yi='乙_裂',bing='丙_崩线'); LA=dict(water='甲_踏水',stone='乙_踩实',shell='丙_壳响'); BU=dict(jia='甲_嗤',yi='乙_卷')
COM=ix('Fart','Burping, eructation','Frog','Croak','Quack','Duck','Speech','Music','Synthesizer','Drum','Snare drum','Bass drum','Drum kit','Drum machine','Beep, bleep','Ding','Boing','Bird','Dog','Bark','Cat','Animal','Gunshot, gunfire','Machine gun','Cap gun','Fireworks','Firecracker','Artillery fire','Explosion','Typing','Computer keyboard','Coin (dropping)','Bouncing','Basketball bounce','Whispering','Telephone','Toilet flush','Squeak','Creak','Door','Knock','Sliding door','Doorbell','Clang','Glass','Chink, clink','Ratchet, pawl','Gears','Shuffling cards','Chewing, mastication','Biting','Plop','Drip')
AIR=ix('Whoosh, swoosh, swish','Arrow','Whip'); BLOW=ix('Whack, thwack','Slap, smack','Thump, thud','Whip','Crack','Breaking'); BREAK=ix('Crack','Crushing','Breaking','Shatter','Tearing','Crunch','Crumpling, crinkling'); WET=ix('Splash, splatter','Liquid','Water','Slosh','Crunch','Crack','Thump, thud','Whack, thwack'); FOOT=ix('Crunch','Crack','Crushing','Thump, thud','Whack, thwack','Walk, footsteps'); HISS=ix('Hiss','Steam','White noise','Whoosh, swoosh, swish','Spray','Sizzle','Arrow','Whip')
def write(d,nm,S,peak=-1.5,also=()):
    """先去掉听不见的超低音再定高低，尖头才不会顶破"""
    os.makedirs(OUT+d,exist_ok=True); cut=lambda s:fade(hp(s,24,2),0,.008); T=[cut(s) for s in S]; U=[cut(s) for s in also]; g=10**(peak/20)/max(np.abs(s).max() for s in T+U)
    for f in os.listdir(OUT+d):
        if f.startswith(nm+'_') and f.endswith('.wav'): os.remove(OUT+d+'/'+f)
    for i,s in enumerate(T): save(f'{OUT}{d}/{nm}_{i+1}.wav',s*g)
def want(job,k,t):
    if job=='挥刀': return AIR
    if job=='挨打': return AIR if t==0 else BLOW
    if job=='碎掉': return BREAK
    if job=='落地': return WET if k=='water' or t==0 else FOOT
    return HISS if k=='jia' else BREAK
def lev(y,a,b): return 10*np.log10((y[smp(a):smp(b)]**2).mean()+1e-14)
def one(a):
    job,k,t,s=a; r=np.random.default_rng(s); y={'挥刀':lambda:swing(r,k,float(t)),'挨打':lambda:hurt(r,t,k),'碎掉':lambda:shatter(r,t,k),'落地':lambda:land(r,t,k),'灼退':lambda:burn(r,k)}[job](); q=score(np.pad(y.mean(1)/np.abs(y).max(),(480,max(0,48000-len(y))))).max(0); v=q[want(job,k,t)].sum()-1.5*q[COM].sum()
    if job=='碎掉': v-=.05*max(0,lev(y,.47,.53)-loud(y)+22)          # 半秒之后还没散干净的往后排
    return a,float(v),y,loud(y)
def best(R,k):
    m=np.median([r[3] for r in R]); R=sorted(R,key=lambda r:-(r[1]-.15*max(0,abs(r[3]-m)-1.))); return [r[2]*10**(np.clip(m-r[3],-3,3)*.6/20) for r in R[:k]],[r[1] for r in R[:k]],[r[1] for r in R[k:]]
if __name__=='__main__':
    job=sys.argv[1]; K=dict(挥刀=SW,挨打=HU,碎掉=SH,落地=LA,灼退=BU)[job]; only=sys.argv[2].split(',') if len(sys.argv)>2 else list(K); t0=time.time(); M=dict(挥刀=32,挨打=28,碎掉=24,落地=16,灼退=24)[job]; tiers=dict(挥刀=(0,1),灼退=(0,)).get(job,(0,1,2,3)); wetbank(); one((job,only[0],0,1))          # 先热一遍，省得四个进程各编一次
    L=[(job,k,t,3000+97*t+i) for k in only for t in tiers for i in range(M) if not (job=='落地' and t==0 and k!='water')]
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(one,L,chunksize=2))
    for k in only:
        for t in tiers:
            kk='water' if job=='落地' and t==0 else k; A=[r for r in R if r[0][1]==kk and r[0][2]==t]          # 裸影落地没有声音，三种地都用同一套
            if not A: A=[one((job,'water',0,3000+i)) for i in range(M)]
            if job=='挥刀':
                S,a,b=best(A,5 if t==0 else 3); H=globals().setdefault('_H',{}); H[t]=(S,a,b)
                if t==1: write(f'6_挥刀/{K[k]}','light',H[0][0],also=H[1][0]); write(f'6_挥刀/{K[k]}','heavy',H[1][0],also=H[0][0]); print(K[k],'轻 留',np.round(H[0][1],2),'刷掉',np.round([np.median(H[0][2]),min(H[0][2])],2),'重 留',np.round(H[1][1],2),'刷掉',np.round([np.median(H[1][2]),min(H[1][2])],2),flush=True)
                continue
            n=dict(挨打=4,碎掉=3,落地=4,灼退=4)[job]; S,a,b=best(A,n); d=dict(挨打=f'7_挨打/{K[k]}/{BODY[t]}',碎掉=f'8_碎掉/{K[k]}/{BODY[t]}',落地=f'9_落地/{K[k]}/{BODY[t]}',灼退=f'10_灼退/{K[k]}')[job]; write(d,dict(挨打='hurt',碎掉='shatter',落地='land',灼退='burn')[job],S); print(d,'留',np.round(a,2),'刷掉',np.round([np.median(b),min(b)],2),'长',[round(len(s)/48) for s in S],flush=True)
    print('用了',round(time.time()-t0),'秒')
