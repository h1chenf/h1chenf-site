"""出成品：每样多做几遍，把听着不对劲的（像叮当、像枪、像放屁、像玻璃）刷掉，留最好的几遍。
用法 make_all.py 架刀|砍中|剪线|踏水|踩实|壳响 → /tmp/sfx/final/"""
import sys,os,time,json,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from zc.hits import *; from hear import score,names; from shot import shot
OUT='/tmp/sfx/final/'; ix=lambda *k:[names.index(n) for n in k if n in names]
BAD=ix('Fart','Frog','Croak','Quack','Duck','Gunshot, gunfire','Machine gun','Cap gun','Artillery fire','Fireworks','Firecracker','Music','Beep, bleep','Ding','Cowbell','Bell','Bicycle bell','Telephone','Telephone bell ringing','Ringtone','Doorbell','Ding-dong','Boing','Squeak','Burping, eructation','Speech','Dog','Bark','Synthesizer','Drum','Drum kit','Snare drum','Drum machine','Glass','Cat','Bird','Chirp, tweet')
GOOD=dict(parry=ix('Clang','Breaking','Crack','Smash, crash','Whack, thwack','Hammer','Scrape','Chopping (food)'),cut=ix('Splash, splatter','Liquid','Water','Slosh','Tearing','Whack, thwack','Chopping (food)','Crack','Squish','Slap, smack'),snip=ix('Scissors','Single-lens reflex camera','Camera','Crack','Tearing','Tick','Finger snapping'),step=ix('Walk, footsteps','Splash, splatter','Liquid','Water','Slosh','Thump, thud','Run'))
def loud(s): return 10*np.log10(np.convolve((s**2).mean(1),np.ones(2400)/2400,'same').max()+1e-12)
def pick(f,k,m,good,seed,bad=1.3,flat=1.):
    """做 m 遍留 k 遍"""
    C=[]
    for i in range(m):
        s=f(np.random.default_rng(seed*1000+i),i); q=score(np.pad(s.mean(1),(480,max(0,48000-len(s))))).max(0); C.append((q[good].sum()-bad*q[BAD].sum(),i,s,loud(s)))
    med=np.median([c[3] for c in C]); C=[(a-.12*max(0,abs(l-med)-1.),i,s,l) for a,i,s,l in C]; C.sort(key=lambda c:-c[0]); K=C[:k]; return [s*10**((np.clip(med-l,-3,3)*.6)/20) for _,_,s,l in K],[c[0] for c in K],[c[0] for c in C[k:]]
def write(d,nm,S,peak=-1.5,gain=None):
    os.makedirs(OUT+d,exist_ok=True); g=10**(peak/20)/max(np.abs(s).max() for s in S) if gain is None else gain; S=[fade(hp(s,24,2),0,.008) for s in S]          # 听不见的超低音去掉
    for i,s in enumerate(S): save(f'{OUT}{d}/{nm}_{i+1}.wav',s*g)
    return g
if __name__=='__main__':
    job=sys.argv[1]; t0=time.time(); rep={}
    def note(k,S,a,b,g): rep[k]=dict(n=len(S),ms=[round(len(s)/48) for s in S],keep=[round(float(x),2) for x in a],drop=[round(float(x),2) for x in b],loud=[round(loud(s*g),1) for s in S]); print(k,rep[k],flush=True)
    if job=='架刀':
        for kd,d in (('jia','甲_压得住'),('yi','乙_金鸣留一口气'),('bing','丙_闷铁')): S,a,b=pick(lambda r,i:parry(r,kd),4,16,GOOD['parry'],11); g=write('4_架刀/'+d,'parry',S); note(d,S,a,b,g)
    if job=='砍中':
        for kd,d in (('jia','甲_撕'),('yi','乙_泼'),('bing','丙_闷')):
            S,a,b=pick(lambda r,i:slash(r,kd),5,14,GOOD['cut'],21); H,a2,b2=pick(lambda r,i:slash(r,kd,1.),3,9,GOOD['cut'],22); g=10**(-1.5/20)/max(np.abs(s).max() for s in S+H); write('5_砍中/'+d,'cut',S,gain=g); write('5_砍中/'+d,'heavy',H,gain=g); note(d+' 轻',S,a,b,g); note(d+' 重',H,a2,b2,g)
    if job=='剪线':
        for kd,d in (('jia','甲_剪子合上'),('yi','乙_线断'),('bing','丙_绷着的线')): S,a,b=pick(lambda r,i:snip(r,kd,1),4,16,GOOD['snip'],31); g=write('3_剪线/'+d,'snip_r',S,-3); write('3_剪线/'+d,'snip_l',[s[:,::-1] for s in S],-3)          # 右耳、左耳各一份; note(d,S,a,b,g)
    if job in ('踏水','踩实','壳响'):
        lean=dict(踏水='water',踩实='stone',壳响='shell')[job]; d='2_脚步/'+dict(踏水='甲_踏水',踩实='乙_踩实',壳响='丙_壳响')[job]; T=['0裸影','1缝腕','2裹躯','3披衣','4完人壳']; only=[int(c) for c in sys.argv[2]] if len(sys.argv)>2 else range(5)
        for t in only:
            R=[]
            for gait in ('walk','run'):
                for side,nm in ((-1,'l'),(1,'r')): S,a,b=pick(lambda r,i:step(r,t,lean,side,gait),4 if gait=='walk' else 3,6 if gait=='walk' else 5,GOOD['step'],40+t*4+(gait=='run')*2+(side>0)); R.append((gait,nm,S,a,b))
            g=10**(-3/20)/max(np.abs(s).max() for r in R for s in r[2])
            for gait,nm,S,a,b in R: write(f'{d}/{T[t]}',f'{gait}_{nm}',S,gain=g); note(f'{job}{t}{gait}{nm}',S,a,b,g)
    json.dump(rep,open(OUT+f'_{job}{sys.argv[2] if len(sys.argv)>2 else ""}.json','w'),ensure_ascii=False); print('用了',round(time.time()-t0),'秒')
