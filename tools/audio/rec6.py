"""新工程里看一回地图录下来的：四声响没响、响在镜头走到哪儿、从那一刻的雨里露出多少；雨退到纸后头要多久、退了多少。rec6.py [目录]（先跑 录地图.gd）"""
import sys,json,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
from t_lv3 import *; from scipy.signal import resample_poly
D=sys.argv[1] if len(sys.argv)>1 else '/tmp/sfx/gd7/'
def rd6(p): x,fs=sf.read(p); return x if fs==48000 else resample_poly(x,160,147,axis=0)
ev=json.load(open(D+'图.json')); mp=rd6(D+'图_map.wav'); ar=rd6(D+'图_around.wav'); al=rd6(D+'图_all.wav')
Z={e[0]:e[2:] for e in ev if e[1]=='z'}; E=[(e[0],e[1]) for e in ev if e[1].startswith('act/')]
en=np.sqrt(np.convolve((mp**2).mean(1),np.ones(96)/96,'same')); quiet=en<10**(-75/20)
# 对钟：每一声前头都是静的，找头一个冒出来的样点
on=[]; i=0; run=0
idx=np.flatnonzero(~quiet); starts=[idx[0]]+[b for a,b in zip(idx,idx[1:]) if b-a>smp(.12)]
P=[]
for t,k in E:
    c=[s for s in starts if abs(s/48000-t/60)<.6]
    if c: P.append((t/60,min(c,key=lambda s:abs(s/48000-t/60))/48000))
P=np.array(P); p=np.polyfit(*P.T,1)
for _ in range(6): r=np.abs(P[:,1]-np.polyval(p,P[:,0])); ok=r<=max(np.median(r)*2.5,.006); p=np.polyfit(P[ok,0],P[ok,1],1)
print(f'录了 {len(al)/48000:.1f} 秒，峰 {20*np.log10(np.abs(al).max()):.1f} 分贝｜钟：晚 {p[1]*1000:.0f} 毫秒，快慢差 {(p[0]-1)*100:.2f}%，对上 {ok.sum()}/{len(P)}')
db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9); at=lambda t:np.polyval(p,t/60)
O={}
for i,(t,k) in enumerate(E):
    a=smp(at(t)); b=min(smp(at(E[i+1][0]))-smp(.005) if i+1<len(E) else len(mp),a+smp(1.2)); s=mp[a:b]
    if len(s)<smp(.06): s=mp[a:a+smp(.06)]
    s=np.pad(s,((smp(.05),smp(.3)),(0,0))); r=ar[max(0,a-smp(.05)):a+smp(1.0)]; n0=part(s,fl,cal).max()
    # 那一刻的雨：一小段一小段地换底
    best=0; seg=smp(.15)
    for j in range(0,len(s)-seg,seg//2):
        q=max(0,a-smp(.05)+j); w=ar[max(0,q-smp(.1)):q+seg+smp(.1)]
        if len(w)>smp(.2): best=max(best,part(s[max(0,j-smp(.05)):j+seg+smp(.05)],floor(w),cal).max())
    e=np.convolve((s**2).mean(1),np.ones(smp(.03))/smp(.03),'same'); pk=(np.argmax(e)/48000-.05); mid=(np.cumsum(e)/e.sum()); hf=np.searchsorted(mid,.5)/48000-.05; en9=np.searchsorted(mid,.95)/48000-.05
    z0=Z.get(t,[0])[0]; zz=[Z[t+d][0] for d in (5,10,15,20,25,30,40) if t+d in Z]
    O.setdefault(k,[]).append((n0,best,pk,hf,en9))
for k,v in O.items(): v=np.array(v); print(f"{k:16s}{len(v):2d} 次  大雨里 {v[:,0].mean():5.1f}  隔着纸的雨里 {v[:,1].mean():5.1f}  最响在 {v[:,2].mean()*1000:4.0f} 毫秒  一半在 {v[:,3].mean()*1000:4.0f}  九成五在 {v[:,4].mean()*1000:4.0f}")
print('镜头走到哪儿（开图头一回，每 5 格）：',[Z[E[0][0]+d][0] for d in range(0,60,5) if E[0][0]+d in Z])
marks=[(e[0],e[1][2:]) for e in ev if e[1].startswith('#')]
print('雨那一条总线，各段（每 0.1 秒一个数，分贝）：')
for (a,k),(b,_) in list(zip(marks,marks[1:]))[:8]:
    x=ar[smp(at(a)):smp(at(b))]; print(f"  {k:12s}",' '.join(f'{db(x[j:j+smp(.1)]):.0f}' for j in range(0,len(x)-smp(.05),smp(.1)))[:150])
