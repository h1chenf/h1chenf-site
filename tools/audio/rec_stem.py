"""真打起来的时候，招前那一声、打铁砍中从别的声音里露出多少（引擎里分样录.gd 录的）。rec_stem.py 目录 名字…
雨按两百毫秒的平均算，别的声音照原样，刚过去的还盖一阵（每毫秒退 0.3 分贝）。一行一声：静里、只有雨、真打、没有怪别的声音、没有主角别的声音。"""
import sys,os,json,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from t_lv3 import *; from scipy.ndimage import uniform_filter1d
H=240; Q=10**((tq(C)-88.)/10)/cal
def rd(p): return sf.read(p,always_2d=True)[0]
def smear(E):          # 刚过去的响动还要盖住一阵：每毫秒退 0.3 分贝
    o=E.copy(); k=10**(-.3*5/10)
    for i in range(1,o.shape[1]): o[:,i]=np.maximum(o[:,i],o[:,i-1]*k)
    return o
def N(E,b): return (((E+b)**.3-b**.3)*cal**.3).sum(0)
def sm(s): k=np.hanning(11); k/=k.sum(); return np.convolve(s,k,'same')*30
def onsets(x,gap=.25,thr=1e-4):
    e=np.sqrt(np.convolve((x**2).mean(1),np.ones(96)/96,'same')); i=0; o=[]; q=0
    while i<len(e):
        if e[i]>thr:
            o.append(i)
            while i<len(e) and (e[i:i+int(gap*FS)]>thr).any(): i+=480
        i+=48
    return o
def load(n):
    S={k:rd(f'{D}/{n}_{k}.wav') for k in ('cue','foe','hit','me','air','all')}; m=min(map(len,S.values())); S={k:v[:m] for k,v in S.items()}
    E={k:bands(S[k]) for k in ('cue','foe','hit','me','air')}; E['air']=uniform_filter1d(E['air'],41,axis=1); return S,E,json.load(open(f'{D}/{n}.json'))
def real(E,who,no=()): return sm(N(E[who],E['air']+smear(sum(E[k] for k in ('cue','foe','hit','me') if k!=who and k not in no)+1e-18)+Q[:,None]))
def one(n):
    S,E,L=load(n); print(f'== {n}')
    for who in ('cue','hit'):
        O=onsets(S[who]); al=sm(N(E[who],Q[:,None])); ra=sm(N(E[who],E['air']+Q[:,None])); re=real(E,who); nf=real(E,who,('foe',)); nm=real(E,who,('me',))
        ev=[(f,k,c,b) for f,k,c,b in L if (k in('foe/gold','foe/red','foe/red2') if who=='cue' else k in ('parry','cut','heavy','burst'))]; rows=[]
        for a in O:
            i=slice(max(0,a//H-2),a//H+80); rows.append((a/FS,*[int(round(v[i].max())) for v in (al,ra,re,nf,nm)]))
        # 按次序对名字：录音里的第一声对记的第一声，钟差不多，差出 0.15 秒以外就跳
        if rows and ev:
            best=min(((sum(min(abs(r[0]-(f/60+d)) for f,*_ in ev) for r in rows),d) for d in np.arange(-.6,.6,.01))); d=best[1]
            rows=[(r[0],min(ev,key=lambda e:abs(e[0]/60+d-r[0])),*r[1:]) for r in rows]
        print('  ',{'cue':'招前那一声','hit':'打铁砍中'}[who],'（秒，哪一声，动作，静里，雨里，真打，没有怪别的声音，没有主角别的声音）')
        for r in rows: print('    ',f'{r[0]:6.2f} {r[1][1]:9s} {str(r[1][2]):8s} {str(int(r[1][3])):4s}',*[f'{v:4d}' for v in r[2:]])
if __name__=='__main__':
    D=sys.argv[1]
    for n in sys.argv[2:]: one(n)
