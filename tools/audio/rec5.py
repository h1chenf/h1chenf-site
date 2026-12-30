"""新工程里走一路录下来的：每一声真的响了没有、响在哪一刻、从雨里露出多少，跟定的比；四周的声音在每种地方有多大。rec5.py（先跑 录一路.gd）"""
import sys,json,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
from t_lv3 import *; from scipy.signal import fftconvolve,resample_poly
import pyloudnorm as pyln
D=sys.argv[1] if len(sys.argv)>1 else '/tmp/sfx/gd6/'; T=json.load(open('/tmp/sfx/game/sfx_table.json')); G='/tmp/sfx/game/'; _o={}
PACE=dict(walk_l=4,walk_r=4,run_l=3,run_r=3,land=4)
def files(k):
    a=k.split('/')
    if a[0]=='act': return [f'{G}acts/{a[1]}_{i+1}.ogg' for i in range(T['acts']['n'][a[1]])]
    if a[0]=='swing': return [f'{G}swing/{a[1]}_{i+1}.wav' for i in range(T['swing']['n'][a[1]])]
    return [f'{G}step/{a[0]}/{a[1]}/{a[2]}_{i+1}.ogg' for i in range(PACE[a[2]])]
def tk(p):
    if p not in _o: _o[p]=sf.read(p)[0]
    return _o[p]
def rd(p): x,fs=sf.read(p); return x if fs==48000 else resample_poly(x,160,147,axis=0)
bp0=lambda v:hp(v,250,2)
def find(m,k,at,w):
    a0=max(0,smp(at-w)); z=bp0(m[a0:a0+smp(2*w+.25)]); best=(0,0,'')
    for p in files(k):
        for sp in (.97,.985,1.,1.015,1.03):
            y=tk(p).mean(1)[:smp(.27)]; y=np.interp(np.arange(0,len(y)-1,sp),np.arange(len(y)),y); y=bp0(y)[:smp(.25)]
            if len(z)<=len(y): continue
            x=np.abs(fftconvolve(z,y[::-1],'valid')); e=np.sqrt(np.maximum(fftconvolve(z**2,np.ones(len(y)),'valid'),1e-9)*(y**2).sum()); g=x/e; j=int(np.argmax(g)); best=max(best,(float(g[j]),j,p))
    return best[0],(a0+best[1])/48000,best[2]
ev=json.load(open(D+'走.json')); me=rd(D+'走_me.wav'); me_m=me.mean(1); mn=rd(D+'走_menu.wav'); al=rd(D+'走_all.wav'); ar=rd(D+'走_around.wav'); fm=rd(D+'走_flame.wav')
E=[(t/60,k,r,a) for t,k,r,a,x in ev if not k.startswith('#')]; ME=[e for e in E if not e[1].startswith('act/menu')]
A=[(t,*find(me_m,k,t,.75)) for t,k,r,a in ME]; P=np.array([(t,a) for t,g,a,p in A if g>.6]); p=np.polyfit(*P.T,1)
for _ in range(4): r=np.abs(P[:,1]-np.polyval(p,P[:,0])); ok=r<=max(np.median(r)*2.5,.004); p=np.polyfit(P[ok,0],P[ok,1],1)
print(f'录了 {len(al)/48000:.1f} 秒；总的最高峰 {20*np.log10(np.abs(al).max()):.2f} 分贝，过 -0.6 的样点 {int((np.abs(al)>10**(-.6/20)).sum())}｜钟：晚 {p[1]*1000:.0f} 毫秒，快慢差 {(p[0]-1)*100:.2f}%，拿 {ok.sum()} 声对的')
O={}
for i,(t,k,r,a) in enumerate(ME):
    g,at,f=find(me_m,k,float(np.polyval(p,t)),.03); nx=[np.polyval(p,e[0]) for e in ME[i+1:] if e[0]>t+.02]; end=min(at+1.2,nx[0]-.01 if nx else 1e9)
    s=me[smp(at):smp(max(end,at+.12))]; O.setdefault(k,[]).append((part(s,fl,cal).max(),g,at-np.polyval(p,t)))
for k,v in O.items(): print(f"{k:16s}{len(v):3d} 次  雨里 {'/'.join(f'{x[0]:.0f}' for x in v[:12]):40s} 认得 {np.mean([x[1] for x in v]):.2f}  晚 {'/'.join(str(round(x[2]*1000)) for x in v[:8])} 毫秒")
mt=[(t,k) for t,k,r,a in E if k.startswith('act/menu')]
for t,k in mt: s=mn[smp(np.polyval(p,t)-.01):smp(np.polyval(p,t)+.45)]; print(f"  菜单 {t:6.2f} {k:16s} 雨里 {part(s,fl,cal).max():.0f}")
M=pyln.Meter(48000); lu=lambda x:M.integrated_loudness(x)
marks=[(t/60,k[2:],a) for t,k,r,a,x in ev if k.startswith('#')]+[(len(ar)/48000/p[0],'完','')]
print('四周（雨、风、水那一条总线）和灯火，各段有多大：')
for (a,k,_),(b,_,_) in zip(marks,marks[1:]):
    x=ar[smp(np.polyval(p,a+1.0)):smp(np.polyval(p,b))]; y=fm[smp(np.polyval(p,a+.6)):smp(np.polyval(p,b))]
    if len(x)<smp(.5): continue
    lx=20*np.log10(np.sqrt((x**2).mean())+1e-9); print(f"  {k:12s}{len(x)/48000:5.1f} 秒  四周 {lu(x):6.1f} LUFS  灯火 {lu(y) if len(y)>smp(.5) else -99:6.1f} LUFS  灯火在大雨里露出 {part(y,fl,cal).max() if np.abs(y).max()>1e-5 else 0:.1f}")
