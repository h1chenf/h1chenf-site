"""第二轮：清脆的打铁声四种、砍中五种。每种做几十遍，刷掉不对劲的，留最像样的几遍，存成品。
用法 make2.py 架刀|砍中 [只做哪几种，逗号隔开]"""
import sys,os,time,json,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from zc.cuts import *; from hear import score,names; from crisp import crisp; from make_all import loud,write,ix
from concurrent.futures import ProcessPoolExecutor
P2=dict(ding='丁_脆',wu='戊_铁砧',ji='己_火星',geng='庚_当啷'); C2=dict(ding='丁_利',wu='戊_碎壳',ji='己_断竹',geng='庚_喷墨',xin='辛_铮')
METAL=dict(good=ix('Breaking','Chink, clink','Shatter','Clang','Glass','Smash, crash','Hammer'),bad=ix('Bell','Church bell','Bicycle bell','Cowbell','Jingle bell','Tubular bells','Ding','Ding-dong','Doorbell','Telephone bell ringing','Telephone','Ringtone','Beep, bleep','Music','Musical instrument','Synthesizer','Triangle','Glockenspiel','Vibraphone','Marimba, xylophone','Wind chime','Chime','Percussion','Cymbal','Hi-hat','Gunshot, gunfire','Cap gun','Dishes, pots, and pans','Cutlery, silverware','Coin (dropping)','Bird','Chirp, tweet','Speech'))
COM=ix('Fart','Burping, eructation','Frog','Croak','Quack','Duck','Speech','Music','Synthesizer','Drum','Snare drum','Drum kit','Drum machine','Beep, bleep','Ding','Boing','Bird','Dog','Bark','Cat','Animal','Gunshot, gunfire','Machine gun','Cap gun','Fireworks','Firecracker','Artillery fire','Typing','Computer keyboard','Coin (dropping)','Bouncing','Basketball bounce','Whispering','Telephone','Toilet flush'); EAT=ix('Chewing, mastication','Biting','Plop','Drip')
CG=dict(ding=ix('Crack','Breaking','Tearing','Chopping (food)','Crunch','Whack, thwack','Crushing'),wu=ix('Crack','Crushing','Breaking','Shatter','Smash, crash','Crunch'),ji=ix('Crack','Crunch','Breaking','Chopping (food)','Whack, thwack','Crushing'),geng=ix('Splash, splatter','Liquid','Slosh','Water','Spray','Squish','Crack'),xin=ix('Breaking','Crack','Shatter','Crunch','Whack, thwack','Chopping (food)','Crushing'))
def one(a):
    job,k,h,s=a; r=np.random.default_rng(s); y=clangs(r,k) if job=='架刀' else cut(r,k,h); q=score(np.pad(y.mean(1),(480,max(0,48000-len(y))))).max(0); c=crisp(y)
    if job=='架刀': v=q[METAL['good']].sum()-1.5*q[METAL['bad']].sum()-1.2*max(0,abs(c['sharp']-2.95)-.25)
    else: v=q[CG[k]].sum()-1.5*q[COM].sum()-.35*q[EAT].sum()+.5*min(c['sharp']-1.7,.5)
    return a,v,y,loud(y),c
def best(R,k):
    m=np.median([r[3] for r in R]); R=sorted(R,key=lambda r:-(r[1]-.15*max(0,abs(r[3]-m)-1.))); return [r[2]*10**(np.clip(m-r[3],-3,3)*.6/20) for r in R[:k]],[r[1] for r in R[:k]],[r[1] for r in R[k:]],[r[4] for r in R[:k]]
if __name__=='__main__':
    job=sys.argv[1]; K=P2 if job=='架刀' else C2; only=sys.argv[2].split(',') if len(sys.argv)>2 else list(K); t0=time.time(); ringing_steel(np.random.default_rng(1),{},{},dur=.02); [cut(np.random.default_rng(1),k) for k in CUTS]; clangs(np.random.default_rng(1),'ding'); L=[(job,k,0.,500+i) for k in only for i in range(28)]+([(job,k,1.,900+i) for k in only for i in range(14)] if job=='砍中' else [])
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(one,L,chunksize=4))
    for k in only:
        A=[r for r in R if r[0][1]==k and not r[0][2]]; S,a,b,c=best(A,4 if job=='架刀' else 5); d=('4_架刀/' if job=='架刀' else '5_砍中/')+K[k]; f=lambda c:' '.join(f"{x['sharp']:.2f}/{x['bright']*100:.0f}/{x['t'][2]}" for x in c)
        if job=='架刀': write(d,'parry',S); print(d,'留',np.round(a,2),'刷掉',np.round([np.median(b),min(b)],2),'尖/亮/余',f(c),flush=True)
        else:
            H,a2,b2,c2=best([r for r in R if r[0][1]==k and r[0][2]],3); g=10**(-1.5/20)/max(np.abs(s).max() for s in S+H); write(d,'cut',S,gain=g); write(d,'heavy',H,gain=g); print(d,'轻 留',np.round(a,2),'刷掉',np.round([np.median(b),min(b)],2),'尖/亮/余',f(c),'| 重 留',np.round(a2,2),f(c2),flush=True)
    print('用了',round(time.time()-t0),'秒')
