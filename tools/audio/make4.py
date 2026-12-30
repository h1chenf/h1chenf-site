"""两只怪的声音出成品：每样做二十几遍，刷掉不对劲的，留最像样的几遍。用法 make4.py [哪几样]"""
import sys,os,time,json,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from zc.foes import *; from hear import score,names; from make_all import loud,ix,OUT
from concurrent.futures import ProcessPoolExecutor
COM=ix('Burping, eructation','Frog','Croak','Quack','Duck','Speech','Music','Synthesizer','Drum','Snare drum','Bass drum','Drum kit','Drum machine','Beep, bleep','Ding','Boing','Bird','Pigeon, dove','Coo','Dog','Bark','Cat','Pig','Oink','Grunt','Animal','Wild animals','Gunshot, gunfire','Machine gun','Cap gun','Fireworks','Firecracker','Artillery fire','Explosion','Typing','Computer keyboard','Coin (dropping)','Bouncing','Basketball bounce','Whispering','Telephone','Toilet flush','Squeak','Squeal','Doorbell','Clang','Glass','Chink, clink','Ratchet, pawl','Gears','Shuffling cards','Chewing, mastication','Biting','Sneeze','Cough','Laughter','Zipper (clothing)','Stomach rumble','Sigh'); FART=names.index('Fart')
WANT=dict(crackle=ix('Crack','Crackle','Finger snapping','Breaking','Sound effect'),water=ix('Water','Liquid','Splash, splatter','Slosh','Drip','Pour','Trickle, dribble','Gurgling','Plop','Boat, Water vehicle','Wind','Rustle','Sound effect'),splash=ix('Splash, splatter','Liquid','Water','Slosh','Plop','Drip','Whack, thwack','Slap, smack','Thump, thud','Crack'),air=ix('Whoosh, swoosh, swish','Arrow','Whip','Whack, thwack','Sound effect'),cloth=ix('Rustle','Whoosh, swoosh, swish','Rub','Sound effect','Creak'),stone=ix('Crunch','Crack','Crushing','Breaking','Scrape','Chopping (food)','Whack, thwack','Thump, thud'),wood=ix('Knock','Wood','Tap','Whack, thwack','Thump, thud','Crack','Creak','Chop','Chopping (food)'))
def write(d,nm,S,peak=-1.5):
    """先去掉听不见的超低音再定高低，尖头才不会顶破"""
    os.makedirs(OUT+d,exist_ok=True); T=[fade(hp(s,24,2),0,.008) for s in S]; g=10**(peak/20)/max(np.abs(s).max() for s in T)
    for f in os.listdir(OUT+d):
        if f.startswith(nm+'_') and f.endswith('.wav'): os.remove(OUT+d+'/'+f)
    for i,s in enumerate(T): save(f'{OUT}{d}/{nm}_{i+1}.wav',s*g)
def top_at(y,ms=45): k=smp(ms/1e3); return int(np.argmax(np.convolve((y**2).sum(1),np.ones(k)/k,'same')))/FS
def one(a):
    k,s=a; y=FOES[k][0](np.random.default_rng(s)); at=FOES[k][4]; q=score(np.pad(y.mean(1)/np.abs(y).max(),(480,max(0,48000-len(y))))).max(0); v=q[WANT[FOES[k][5]]].sum()-1.2*q[COM].sum()-3.*max(0.,q[FART]-.04); d=abs(top_at(y)-at)
    if k not in ('drip','slide','melt','getup','struggle','grab','leap','flick','tug'): v-=4*max(0,d-.035)          # 最响的一刻得落在该落的地方
    return k,s,float(v),float(q[FART]),y,loud(y),top_at(y)
if __name__=='__main__':
    K=sys.argv[1:] or list(FOES); M=26; wetbank(); [one((k,1)) for k in ('red','stab')]; t0=time.time(); L=[(k,5000+137*list(FOES).index(k)+i) for k in K for i in range(M)]; rep={}
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(one,L,chunksize=4))
    for k in K:
        f,d,n,w,at,mt=FOES[k]; A=[r for r in R if r[0]==k]; m=np.median([r[5] for r in A]); A.sort(key=lambda r:-(r[2]-.15*max(0,abs(r[5]-m)-1.))); B=A[:n]; write(d,k,[r[4]*10**(np.clip(m-r[5],-3,3)*.6/20) for r in B]); print(f"{k:9s}{d:22s} 留 {np.round([r[2] for r in B],2)} 屁 {np.round([r[3] for r in B],2)} 刷掉的中间 {np.median([r[2] for r in A[n:]]):5.2f} 屁 {np.median([r[3] for r in A[n:]]):.2f} 长 {[round(len(r[4])/48) for r in B]} 最响在 {[round(r[6],3) for r in B]} 该在 {at}",flush=True)
    print('用了',round(time.time()-t0),'秒')
