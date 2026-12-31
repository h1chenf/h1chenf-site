"""两只怪的声音出成品：每样做二十几遍，刷掉不对劲的，留最像样的几遍。用法 make4.py [哪几样]"""
import sys,os,time,json,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from zc.foes import *; import zc.tailor; from hear import score,names; from make_all import loud,ix,OUT
from concurrent.futures import ProcessPoolExecutor
from t_foe4 import ask
COM=ix('Burping, eructation','Frog','Croak','Quack','Duck','Speech','Music','Synthesizer','Drum','Snare drum','Bass drum','Drum kit','Drum machine','Beep, bleep','Ding','Boing','Bird','Pigeon, dove','Coo','Dog','Bark','Cat','Pig','Oink','Grunt','Animal','Wild animals','Gunshot, gunfire','Machine gun','Cap gun','Fireworks','Firecracker','Artillery fire','Explosion','Typing','Computer keyboard','Coin (dropping)','Bouncing','Basketball bounce','Whispering','Telephone','Toilet flush','Squeak','Squeal','Doorbell','Clang','Glass','Chink, clink','Ratchet, pawl','Gears','Shuffling cards','Chewing, mastication','Biting','Sneeze','Cough','Laughter','Zipper (clothing)','Stomach rumble','Sigh'); FART=names.index('Fart')
WANT=dict(crackle=ix('Crack','Crackle','Finger snapping','Breaking','Sound effect'),water=ix('Water','Liquid','Splash, splatter','Slosh','Drip','Pour','Trickle, dribble','Gurgling','Plop','Boat, Water vehicle','Wind','Rustle','Sound effect'),splash=ix('Splash, splatter','Liquid','Water','Slosh','Plop','Drip','Whack, thwack','Slap, smack','Thump, thud','Crack'),air=ix('Whoosh, swoosh, swish','Arrow','Whip','Whack, thwack','Sound effect'),cloth=ix('Rustle','Whoosh, swoosh, swish','Rub','Sound effect','Creak'),stone=ix('Crunch','Crack','Crushing','Breaking','Scrape','Chopping (food)','Whack, thwack','Thump, thud'),wood=ix('Knock','Wood','Tap','Whack, thwack','Thump, thud','Crack','Creak','Chop','Chopping (food)'),
    silk=ix('Rustle','Whoosh, swoosh, swish','Rustling leaves','Flap','Bird flight, flapping wings','Wind','Arrow','Sound effect'),steel=ix('Scissors','Whip','Whack, thwack','Chop','Chopping (food)','Crack','Scrape','Slap, smack','Slam','Single-lens reflex camera','Sound effect'),heel=ix('Walk, footsteps','Clip-clop','Tap','Knock','Whack, thwack','Wood','Chopping (food)','Crack','Finger snapping','Tick','Thump, thud'),
    thread=ix('Whip','Crack','Finger snapping','Slap, smack','Whack, thwack','Tearing','Breaking','Sound effect'),cord=ix('Creak','Wood','Door','Rub','Scrape','Crumpling, crinkling'),tick=ix('Tick','Tick-tock','Clock','Mechanisms','Wood','Tap','Knock','Clicking','Sound effect'))
WORSE=dict(silk=ix('Ocean','Waves, surf','Steam','Hiss','Water','Fire','Crackle','Thunderstorm','Helicopter','Vehicle'),steel=ix('Fire','Crackle'),cord=ix('Crackle','Fire'))          # 有几样料子另有自己的忌讳：绸子别像海浪、别像着火
def write(d,nm,S,peak=-1.5):
    """先去掉听不见的超低音再定高低，尖头才不会顶破"""
    os.makedirs(OUT+d,exist_ok=True); T=[fade(hp(s,24,2),0,.008) for s in S]; g=10**(peak/20)/max(np.abs(s).max() for s in T)
    for f in os.listdir(OUT+d):
        if f.startswith(nm+'_') and f.endswith('.wav'): os.remove(OUT+d+'/'+f)
    for i,s in enumerate(T): save(f'{OUT}{d}/{nm}_{i+1}.wav',s*g)
def top_at(y,ms=45): k=smp(ms/1e3); return int(np.argmax(np.convolve((y**2).sum(1),np.ones(k)/k,'same')))/FS
SHUN=[(names.index(k),lim) for k,lim in (('Fart',.05),('Pig',.05),('Oink',.05),('Frog',.08),('Duck',.05),('Animal',.12),('Bird',.05),('Pigeon, dove',.05),('Fireworks',.08),('Explosion',.08),('Gunshot, gunfire',.08),('Burping, eructation',.05))]
def shun(k,y,s):
    """单放、垫着雨，各换三个起头再听：像猪、像青蛙、像放屁的扣分"""
    a,b=ask(k,y,s); return sum(max(0.,a[j]-l)+max(0.,b[j]-l) for j,l in SHUN)
def one(a):
    k,s=a; y=FOES[k][0](np.random.default_rng(s)); at=FOES[k][4]; q=score(np.pad(y.mean(1)/np.abs(y).max(),(480,max(0,48000-len(y))))).max(0); v=q[WANT[FOES[k][5]]].sum()-1.2*q[COM].sum()-(.6*q[WORSE[FOES[k][5]]].sum() if FOES[k][5] in WORSE else 0.)-3.*max(0.,q[FART]-.04); d=abs(top_at(y)-at)
    if k not in ('drip','slide','melt','getup','struggle','grab','leap','flick','tug','gape','rustle','cord','pull','pull2'): v-=4*max(0,d-(.12 if FOES[k][5]=='silk' else .035))          # 最响的一刻得落在该落的地方。裙子那几样是一大片，宽一点
    return k,s,float(v)-2.*shun(k,y,s),float(q[FART]),y,loud(y),top_at(y),float(v)
def again(r):
    """头一轮排前头的再听四回，换四截雨、换起头，免得碰巧"""
    return (*r[:2],r[7]-2.*float(np.mean([shun(r[0],r[4],r[1]*3+j*101+7) for j in range(4)])),*r[3:])
if __name__=='__main__':
    K=sys.argv[1:] or list(FOES); M=36; wetbank(); [one((k,1)) for k in ('red','stab')]; t0=time.time(); L=[(k,5000+137*list(FOES).index(k)+i) for k in K for i in range(M)]; rep={}
    with ProcessPoolExecutor(4) as ex:
        R=list(ex.map(one,L,chunksize=4)); top=lambda k:sorted((r for r in R if r[0]==k),key=lambda r:-r[2])
        T=[r for k in K for r in top(k)[:2*FOES[k][2]+5]]; S={(r[0],r[1]):r for r in ex.map(again,T,chunksize=4)}; R=[S.get((r[0],r[1]),(*r[:2],r[2]-9.,*r[3:])) for r in R]
    for k in K:
        f,d,n,w,at,mt=FOES[k]; A=[r for r in R if r[0]==k]; m=np.median([r[5] for r in A]); A.sort(key=lambda r:-(r[2]-.15*max(0,abs(r[5]-m)-1.))); B=A[:n]; write(d,k,[r[4]*10**(np.clip(m-r[5],-3,3)*.6/20) for r in B]); print(f"{k:9s}{d:22s} 留 {np.round([r[2] for r in B],2)} 屁 {np.round([r[3] for r in B],2)} 刷掉的中间 {np.median([r[2] for r in A[n:]]):5.2f} 屁 {np.median([r[3] for r in A[n:]]):.2f} 长 {[round(len(r[4])/48) for r in B]} 最响在 {[round(r[6],3) for r in B]} 该在 {at}",flush=True)
    print('用了',round(time.time()-t0),'秒')
