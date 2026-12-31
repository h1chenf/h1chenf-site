"""架住、砍中那一下雨让一让，听着差多少：露出来的那条曲线多高、多久才沉回雨里、一共多少。
雨照街上和崖边两种；让几分贝、停多久、多久回来，排几种。"""
import sys,glob,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
from t_lv3 import *; from mask import tq,C
G='/tmp/sfx/game/'; cal0=cal
def fl_(k,db_): r=sf.read(G+f'rain/{k}.ogg',always_2d=True,frames=FS*8)[0]*10**(-7/20); return floor(r)
def curve(x,fl,dip):          # dip(t) 分贝，随时间变的雨
    E=bands(x); m=E.shape[1]; t=np.arange(m)*240/FS+.01; g=10**(np.array([dip(u) for u in t])/10); b=fl[:,None]*g[None]+10**((tq(C)-88)/10)[:,None]/cal0
    N=((E+b)**.3-b**.3)*cal0**.3; s=N.sum(0); k=np.hanning(11); k/=k.sum(); return t,np.convolve(np.pad(s,(8,20)),k,'same')[8:8+m]*30
def shape(d,hold,back): return lambda t:0. if t<0 else -d*min(1,t/.012) if t<hold else -d*np.exp(-(t-hold)/back)
W={'不让':lambda t:0.,'让 4，停 0.10，回 0.12':shape(4,.10,.12),'让 6，停 0.12，回 0.15':shape(6,.12,.15),'让 9，停 0.15，回 0.20':shape(9,.15,.20)}
for rk in ('street','open'):
    fl=fl_(rk,0)
    for nm,pat,d in (('打铁 铁砧','hit/parry_*',2.),('轻刀 利刀','hit/cut_*',2.),('重刀 利刀','hit/heavy_*',2.),('架崩 线断','snip/burst_r_*',-8.1)):
        for w,f in W.items():
            q=[]
            for p in sorted(glob.glob(G+pat))[:4]:
                x=sf.read(p,always_2d=True)[0]*10**(d/20); x=np.repeat(x,2,1) if x.shape[1]==1 else x; x=np.pad(x,((0,smp(.6)),(0,0)))[:smp(1.0)]; t,s=curve(x,fl,f); a=t[s>3]; q.append((s.max(),a.max()*1000 if len(a) else 0,s.sum()*.005))
            q=np.mean(q,0); print(f'{rk:7s}{nm:10s}{w:20s} 最高 {q[0]:6.1f}  沉回雨里 {q[1]:4.0f} 毫秒  一共 {q[2]:5.2f}')
