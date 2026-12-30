"""把一整场排出来：两只怪照 foe_cues.py 的时间表，主角的脚步、挥刀、架住、砍中照游戏里的提前量，底下垫雨。分轨返回，好量谁盖住谁。"""
import sys,os,glob,json,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from zc.base import *; from zc.foes import FOES; import foe_cues as C
F='/tmp/sfx/final/'; L=json.load(open(F+'levels.json')); LEN=C.lens(); T=1/60
_c={}
def files(pat):
    if pat not in _c: _c[pat]=[sf.read(p)[0] for p in sorted(glob.glob(F+pat))]; assert _c[pat],pat
    return _c[pat]
class Scene:
    def __init__(s,secs,seed=1,shell=2,rain='甲',how='甲_踏水',rain_db=-7.):
        s.n=smp(secs); s.tr=dict(rain=np.zeros((s.n,2)),me=np.zeros((s.n,2)),foe=np.zeros((s.n,2))); s.r=np.random.default_rng(seed); s.shell=shell; s.how=how; s.log=[]; s.foot=0; s.last={}
        r=np.load(f'/tmp/sfx/out/rain48/{rain}.npy').astype(float); k=int(s.r.integers(0,len(r)-1)); s.tr['rain']+=np.take(r,np.arange(k,k+s.n)%len(r),axis=0)*db(rain_db)
    def pick(s,pat):
        a=files(pat); i=int(s.r.integers(0,len(a))) if pat not in s.last else (s.last[pat]+int(s.r.integers(1,len(a))))%len(a) if len(a)>1 else 0; s.last[pat]=i; return a[i]
    def put(s,tr,x,t,g,name,stop=None):
        i=smp(max(t,0)); x=x[smp(max(-t,0)):]*db(g)
        if stop is not None:          # 动作没放完就换了：4 格收掉
            k=smp(max(stop-t,0)); f=smp(C.FADE['ticks']*T)
            if k<len(x): x=x[:k+f].copy(); m=len(x)-k; x[k:]*=np.linspace(1,0,m)[:,None]
        m=min(len(x),s.n-i)
        if m>0: s.tr[tr][i:i+m]+=x[:m]
        s.log.append((t,tr,name,g))
    # 主角
    def step(s,t,run=False): b=('0裸影','1缝腕','2裹躯','4完人壳')[s.shell]; s.foot^=1; s.put('me',s.pick(f'2_脚步/{s.how}/{b}/{"run" if run else "walk"}_{"lr"[s.foot]}_*.wav'),t-.012,L[f'{s.how}/{b}'],'脚步')
    def steps(s,t,n,run=False):
        for _ in range(n): s.step(t,run); t+=.3 if run else .4417
        return t
    def swing(s,t,heavy=False): s.put('me',s.pick(f'6_挥刀/乙_沉/{"heavy" if heavy else "light"}_*.wav'),t-(.139 if heavy else .090),L[f'挥刀/乙_沉/{"heavy" if heavy else "light"}'],'挥刀')
    def cut(s,t,heavy=False): s.swing(t,heavy); s.put('me',s.pick(f'5_砍中/丁_利/{"heavy" if heavy else "cut"}_*.wav'),t-.004,L['砍中/丁_利'],'重刀砍中' if heavy else '砍中')
    def parry(s,t): s.put('me',s.pick('4_架刀/戊_铁砧/parry_*.wav'),t-.004,L['架刀/戊_铁砧'],'打铁')
    def hurt(s,t): b=('0裸影','1缝腕','2裹躯','3披衣')[s.shell]; s.put('me',s.pick(f'7_挨打/甲_闷/{b}/hurt_*.wav'),t-.004,L[f'挨打/甲_闷/{b}'],'挨打')
    def land(s,t): b=('0裸影','1缝腕','2裹躯','3披衣')[s.shell]; s.put('me',s.pick(f'9_落地/{s.how}/{b}/land_*.wav'),t-.012,L[f'落地/{s.how}/{b}'],'落地')
    # 怪
    def foe(s,who,clip,t,cut=None):
        """从 t 起放一段动作，cut = 放到第几格被打断；返回这段放完的时刻"""
        tab=C.WAVER if who=='w' else C.CRANE; n=(C.LEN_W if who=='w' else LEN).get(clip,96); end=t+(cut if cut is not None else n)*T
        for c in tab.get(clip,[]):
            if cut is not None and c[0]>=cut: continue
            k=c[1]; d=FOES[k][1]; stop=end if cut is not None or k in C.FADE['always'] else None
            s.put('foe',s.pick(f'{d}/{k}_*.wav'),t+c[0]*T,L[d.split('_',1)[1]]+(c[2] if len(c)>2 else 0),k,stop)
        if clip in C.BEAD:
            a,b=C.BEAD[clip]; u=t+s.r.integers(10,b)*T
            while u<end: s.put('foe',s.pick('13_濡墨鹤/滴墨/bead_*.wav'),u,L['濡墨鹤/滴墨'],'bead'); u+=s.r.integers(a,b)*T
        return end
    def mix(s): return sum(s.tr.values())
def at(clip,tick,t0): return t0+tick*T
def waver(shell=2,seed=3):
    """落壁影一整场：走过残墙，它淌下来拦路；头一下架住，还两刀，它回手推袖打中他；再架一下，重刀打飞，补一刀砍散"""
    s=Scene(16.6,seed,shell); t=s.steps(.2,3); d=t-.2
    e=s.foe('w','drip',d); s.steps(t,1); e=s.foe('w','slide',e); e=s.foe('w','rise',e); h=e+30*T; s.foe('w','sweep',e,cut=31); s.parry(h); u=h+26*T; s.cut(u); s.cut(u+20*T); p=u+28*T; s.foe('w','push',p); s.hurt(p+30*T)
    q=p+63*T+.35; s.foe('w','sweep',q,cut=31); s.parry(q+.5); v=q+.5+34*T; s.cut(v,True); s.foe('w','landed',v+38*T); w=v+38*T+.75; s.cut(w,True); s.foe('w','dead',w+.01); s.steps(w+1.5,3); return s,w+3
def crane_move(name,seed=5,shell=2):
    s=Scene(12,seed,shell,'甲','乙_踩实'); t=.5
    if name=='dianmo':      # 架得住：架住，喙卡进石头，还三刀
        s.foe('c','idle',0,cut=28); s.foe('c','dianmo',t,cut=68); h=t+67*T; s.parry(h); s.foe('c','dianmo_stuck',h); u=h+24*T; s.cut(u); s.cut(u+19*T); s.cut(u+44*T,True); e=h+136*T
    elif name=='tuobi':     # 架不住：跳过去
        e=s.foe('c','tuobi',t); s.land(t+88*T)
    elif name=='hebu': e=s.foe('c','hebu',t); s.steps(t+40*T,3,True)
    elif name=='xuanzhen':
        e=s.foe('c','xuanzhen_up',t); e=s.foe('c','hang',e,cut=27); e=s.foe('c','hang_fwd',e); e=s.foe('c','strike',e); s.steps(e-1.0,2,True); e=s.foe('c','hang',e,cut=15); 
    elif name=='stuck':
        e=s.foe('c','stuck',t); f=s.foe('c','struggle',e); f=s.foe('c','struggle',f,cut=70)
        for i in range(4): s.cut(e+.3+i*.42,i==3)
        e=s.foe('c','free',f)
    elif name=='kneel':
        s.cut(t-.02); e=s.foe('c','kneel',t); f=s.foe('c','kneel_hold',e,cut=70); s.cut(f,True); e=s.foe('c','death',f); e=s.foe('c','melt',e); e+=1
    elif name=='getup': e=s.foe('c','kneel_hold',0,cut=40); e=s.foe('c','getup',e); e=s.foe('c','turn',e+.3); e=s.foe('c','walk',e+.2); e=s.foe('c','walk',e)
    elif name=='shaky': e=s.foe('c','idle',0); e=s.foe('c','idle_shaky',e); e=s.foe('c','idle_shaky',e); e=s.foe('c','idle_shaky',e); e=s.foe('c','idle_shaky',e)
    return s,e+.8
MOVES=('dianmo','tuobi','hebu','xuanzhen','stuck','kneel','getup','shaky')
