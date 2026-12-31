"""第五包、第六包出成品：刀、身子、灯、翻窗、菜单、地图、招里的脚和线、醒来、选档，还有木地板上的四段脚步和落地。每样做三十几遍，按想要的轻重放好、单放和垫着雨各听一回，刷掉不对劲的，留最像样的几遍，顺手把音量定下来。
用法 make5.py [名字开头...]，不写就全来。改 levels.json、音量表.csv"""
import sys,os,time,json,csv,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from t_ar import *; from zc.maps import MAPS; from zc.limbs import LIMBS; from zc.slots import SLOTS; from zc.sew import SEW; from zc.drop import DROP; from make4 import COM,SHUN,FART,write,top_at; from make_all import loud,ix
F='/tmp/sfx/final/'; SHELLS=('0裸影','1缝腕','2裹躯','3披衣')
CLS=dict(steel=ix('Scrape','Scratch','Whoosh, swoosh, swish','Sound effect','Tearing','Crack','Arrow','Whip','Whack, thwack'),air=ix('Whoosh, swoosh, swish','Arrow','Whip','Whack, thwack','Sound effect','Rustle'),cloth=ix('Rustle','Whoosh, swoosh, swish','Rub','Sound effect','Whack, thwack','Slap, smack','Crumpling, crinkling'),
 wood=ix('Knock','Wood','Tap','Whack, thwack','Thump, thud','Crack','Creak','Chop','Thunk','Door','Sound effect'),plank=ix('Walk, footsteps','Run','Tap','Whack, thwack','Thump, thud','Crack','Wood','Thunk','Sound effect','Shuffle'),fire=ix('Fire','Crackle','Whoosh, swoosh, swish','Wind','Rustle','Rustling leaves','Sound effect','Hiss'),paper=ix('Crumpling, crinkling','Rustle','Tearing','Sound effect','Writing','Whoosh, swoosh, swish','Rub','Tap'),
 scuff=ix('Scrape','Scratch','Rub','Whoosh, swoosh, swish','Sound effect','Splash, splatter','Slosh','Shuffle','Zipper (clothing)','Rustle','Arrow'),smash=ix('Crack','Breaking','Crushing','Whack, thwack','Smash, crash','Thump, thud','Chop','Thunk','Sound effect','Splash, splatter','Scrape','Slap, smack'),
 thump=ix('Whack, thwack','Thump, thud','Slap, smack','Bouncing','Door','Knock','Thunk','Sound effect','Smash, crash'),rope=ix('Whip','Whoosh, swoosh, swish','Arrow','Whack, thwack','Sound effect','Flap','Slap, smack','Zipper (clothing)','Rub','Scrape','Tearing','Creak'),
 sew=ix('Zipper (clothing)','Rub','Scratch','Scrape','Rustle','Tearing','Writing','Sound effect','Whoosh, swoosh, swish','Crumpling, crinkling','Arrow','Creak'))
CLS['clang']=ix('Clang','Hammer','Whack, thwack','Crack','Breaking','Sound effect','Slam','Smash, crash','Thump, thud','Knock','Tap','Tools','Cutlery, silverware','Dishes, pots, and pans','Chopping (food)','Chop','Bouncing')          # 刀掉在地上：是铁、是砸，别像玻璃、像硬币、像喇叭
SHUN5=SHUN+[(names.index(k),lim) for k,lim in (('Glass',.08),('Chink, clink',.08),('Shatter',.08),('Ping',.10),('Squeak',.12),('Breathing',.08),('Snoring',.05),('Cough',.05),('Sneeze',.08),('Water tap, faucet',.10))]
TOP=dict(draw=.145,quick=.070,window=.075); FREE=('m_open','m_back','light','sway','gasp','window','jump_0','jump_1','jump_2','jump_3','raise')          # 最响的一刻不必卡得死的
POOL={k:dict(fn=v[0],dir=v[1],nm=k,n=v[2],want=v[3],at=TOP.get(k,v[4]),cls=v[5],m=40) for k,v in AROUND.items()}
RUN=(1.2,7,21,61); LAND=(1.5,1.55,1.5,1.15)          # 跟踩水跑步那一下一样重；走路轻多少跟踩水的比例一样，由同一档音量带出来
for i,b in enumerate(SHELLS):
    for how,n in (('walk_l',4),('walk_r',4),('run_l',3),('run_r',3)): POOL[f'wood_{i}_{how}']=dict(fn=(lambda r,i=i,h=how,parts=None:plank(r,i,-1 if h[-1]=='l' else 1,h[:-2],False,parts)),dir=f'2_脚步/丁_踏木/{b}',nm=how,n=n,want=RUN[i]*(1. if how[0]=='r' else .62),at=.03,cls='plank',m=26)
    POOL[f'wood_{i}_land']=dict(fn=(lambda r,i=i,parts=None:plank(r,i,1 if r.random()<.5 else -1,'run',True,parts)),dir=f'9_落地/丁_踏木/{b}',nm='land',n=4,want=RUN[i]*LAND[i],at=.03,cls='plank',m=30)
POOL.update({k:dict(fn=v[0],dir=v[1],nm=k,n=v[2],want=v[3],at=v[4],cls=v[5],m=40) for k,v in [*MAPS.items(),*LIMBS.items(),*SLOTS.items(),*SEW.items(),*DROP.items()]})          # 只能接在最后：种子跟着排第几走，插在中间，前头的会全变样
def render(a): k,s=a; y=norm(POOL[k]['fn'](np.random.default_rng(s))); return k,s,y,loud(y),top_at(y)
def level(a): k,S,w=a; return k,gain(S,w)
def judge(a):
    k,s,y,g,t=a; p=POOL[k]; A=[tell(y,g,s*3+j*101) for j in range(2)]; a_=np.mean([x[0] for x in A],0); b_=np.mean([x[1] for x in A],0); v=a_[CLS[p['cls']]].sum()-1.2*a_[[i for i in COM if i not in CLS[p['cls']]]].sum()-3.*max(0.,a_[FART]-.04)-2.*sum(max(0.,a_[j]-l)+max(0.,b_[j]-l) for j,l in SHUN5)
    if p['cls']=='plank': v-=1.5*sum(max(0.,a_[names.index(n)]-.15) for n in ('Knock','Door'))          # 单个越像敲门，连着跑越像有人在敲门
    if k not in FREE and not k.startswith(('wood','map','skid','slip','rise','whirl')): v-=4*max(0,abs(t-p['at'])-.03)
    return k,s,float(v),float(a_[FART])
def seeds(k): q=list(POOL).index(k); return [90000+211*q+i for i in range(POOL[k]['m'])]
if __name__=='__main__':
    A=sys.argv[1:]; K=[k for k in POOL if not A or any(k.startswith(a) for a in A)]; t0=time.time(); L=json.load(open(F+'levels.json')); wetbank()
    with ProcessPoolExecutor(4) as ex:
        R={}; 
        for k,s,y,l,t in ex.map(render,[(k,s) for k in K for s in seeds(k)],chunksize=6): R.setdefault(k,[]).append((s,y,l,t))
        G=dict(ex.map(level,[(k,[r[1] for r in R[k][:8]],POOL[k]['want']) for k in K])); print('出完了',round(time.time()-t0),'秒',flush=True)
        V={(k,s):(v,f) for k,s,v,f in ex.map(judge,[(k,r[0],r[1],G[k],r[3]) for k in K for r in R[k]],chunksize=6)}; print('听完了',round(time.time()-t0),'秒',flush=True)
        for k in K:
            p=POOL[k]; m=np.median([r[2] for r in R[k]]); O=sorted(R[k],key=lambda r:-(V[(k,r[0])][0]-.15*max(0,abs(r[2]-m)-1.))); B=O[:p['n']]; S=[r[1]*10**(np.clip(m-r[2],-3,3)*.7/20) for r in B]; write(p['dir'],p['nm'],S); print(f"{k:16s} 留 {np.round([V[(k,r[0])][0] for r in B],2)} 屁 {np.round([V[(k,r[0])][1] for r in B],2)} 刷掉的中间 {np.median([V[(k,r[0])][0] for r in O[p['n']:]]):5.2f} 长 {[round(len(r[1])/48) for r in B]} 最响在 {[round(r[3]*1000) for r in B]}",flush=True)
    print('用了',round(time.time()-t0),'秒')
