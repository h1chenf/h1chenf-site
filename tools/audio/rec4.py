"""从新工程里录下来的两场架：每一声真的响了没有、响在哪一刻、从雨里露出多少，跟定的比。rec4.py（先跑 录两场.gd）
录音的钟和游戏的钟走得不一样快，先拿认得最准的几十声对出两边差多少，再逐个找。"""
import sys,json,glob,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
from t_lv3 import *; from zc.foes import FOES; from scipy.signal import fftconvolve,resample_poly
D=sys.argv[1] if len(sys.argv)>1 else '/tmp/sfx/gd5/'; T=json.load(open('/tmp/sfx/game/sfx_table.json'))['foes']; _o={}
def ogg(k,i):
    if (k,i) not in _o: _o[(k,i)]=sf.read(f'/tmp/sfx/game/foes/{k}_{i}.ogg')[0]
    return _o[(k,i)]
def rd(p): x,fs=sf.read(p); return x if fs==48000 else resample_poly(x,160,147,axis=0)
bp0=lambda v:hp(v,250,2)
def find(m,k,at,w):
    """在 at 秒前后 w 秒里找这一声：音高会挪百分之三，三种快慢各对一遍"""
    a0=max(0,smp(at-w)); z=bp0(m[a0:a0+smp(2*w+.25)]); best=(0,0,0)
    for i in range(1,T['n'][k]+1):
        for sp in (.98,1.,1.02):
            y=ogg(k,i).mean(1)[:smp(.26)]; y=np.interp(np.arange(0,len(y)-1,sp),np.arange(len(y)),y); y=bp0(y)[:smp(.25)]
            if len(z)<=len(y): continue
            x=np.abs(fftconvolve(z,y[::-1],'valid')); e=np.sqrt(np.maximum(fftconvolve(z**2,np.ones(len(y)),'valid'),1e-9)*(y**2).sum()); g=x/e; j=int(np.argmax(g)); best=max(best,(float(g[j]),j,i))
    return best[0],(a0+best[1])/48000,best[2]
for who in ('waver','crane'):
    foe=rd(D+who+'_foe.wav'); al=rd(D+who+'_all.wav'); ev=json.load(open(D+who+'.json')); m=foe.mean(1)
    F=[(t/60,k[4:],c,q) for t,k,c,q in ev if k.startswith('foe/')]; A=[(t,*find(m,k,t,.75)) for t,k,c,q in F]; G=[(t,a) for t,g,a,i in A if g>.55]; x,y=np.array(G).T
    p=np.polyfit(x,y,1)
    for _ in range(4): r=np.abs(y-np.polyval(p,x)); ok=r<=max(np.median(r)*2.5,.004); p=np.polyfit(x[ok],y[ok],1)
    print('==',who,'录了',round(len(foe)/48000,1),'秒；总的最高峰',round(20*np.log10(np.abs(al).max()),2),'分贝，过 -0.6 的样点',int((np.abs(al)>10**(-.6/20)).sum()),f'｜两个钟：晚 {p[1]*1000:.0f} 毫秒，快慢差 {(p[0]-1)*100:.2f}%，拿 {ok.sum()} 声对的'); O={}
    for (t,k,c,q),nx in zip(F,F[1:]+[(1e9,'','',0)]):
        g,a,i=find(m,k,float(np.polyval(p,t)),.03); s=foe[smp(a):smp(a)+min(len(ogg(k,i)),smp(1.6))]; O.setdefault(k,[]).append((part(s,fl,cal).max(),g,a-np.polyval(p,t),c,q))
    print(f"{'':9s}次数  雨里露出多少（定的） 认得准不准  晚几毫秒")
    for k,v in O.items(): print(f"{k:9s}{len(v):3d}   {'/'.join(str(round(x[0])) for x in v[:12]):36s}（{FOES[k][3]}）  {np.mean([x[1] for x in v]):.2f}  {'/'.join(str(round(x[2]*1000)) for x in v[:12])}")
