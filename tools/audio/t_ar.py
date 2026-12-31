"""第五包试做：每样出六遍，按想要的轻重放好，单放、垫雨各听一回，看像什么；再量十二条带。t_ar.py [-r] 名字开头..."""
import sys,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
from zc.around import *
from hear import score,names
from t_lv3 import part,fl,cal
from yard import C,R
from concurrent.futures import ProcessPoolExecutor
RN=np.load('/tmp/sfx/out/rain48/甲.npy',mmap_mode='r'); IB=[names.index(x) for x in ('Fart','Pig','Oink','Animal','Fireworks','Explosion','Gunshot, gunfire','Burping, eructation','Breathing')]
def norm(y): y=fade(hp(y,24,2),0,.008); return y*10**(-1.5/20)/np.abs(y).max()
def gain(S,w):
    lo,hi=-50.,8.
    for _ in range(11): g=(lo+hi)/2; lo,hi=(g,hi) if np.mean([part(s*10**(g/20),fl,cal).max() for s in S])<w else (lo,g)
    return float(g)
def tell(y,g,s):
    n=smp(.975); o=[]
    for bed in (0,1):
        q=[]
        for off in (.05,.25,.45):
            N=max(n,smp(off)+len(y)+smp(.1)); z=np.zeros((N,2)); i=smp(off); z[i:i+len(y)]+=y*10**(g/20)
            if bed: a=(s*7919+int(off*1e5))%(len(RN)-N-1); z+=np.asarray(RN[a:a+N],float)*db(-7)
            m=z.mean(1); q.append(score(m if bed else m/np.abs(m).max()).max(0))
        o.append(np.mean(q,0))
    return o
def bands12(y):
    m=y.mean(1); X=np.abs(np.fft.rfft(m,max(len(m),16384)))**2; f=np.fft.rfftfreq(max(len(m),16384),1/FS); v=np.array([10*np.log10(X[(f>=c/R)&(f<c*R)].sum()+1e-14) for c in C]); return v-v.max()
STEP={f'plank{i}_{h}':((lambda r,i=i,h=h,parts=None:plank(r,i,1,'run' if h=='land' else h,h=='land',parts)),'',4,w,.012,'wood') for i,ws in enumerate(((.6,1,1.5),(4,7,11),(13,21,32),(45,61,70))) for h,w in zip(('walk','run','land'),ws)}
ALL={**AROUND,**STEP}
def one(a):
    k,N=a; f,_,_,w,at,_=ALL[k]; S=[norm(f(np.random.default_rng(100+s))) for s in range(N)]; g=gain(S,w); T=[tell(y,g,s) for s,y in enumerate(S)]; return k,g,np.mean([t[0] for t in T],0),np.mean([t[1] for t in T],0),np.mean([bands12(y) for y in S],0),[int(np.argmax(np.convolve((y**2).sum(1),np.ones(480)/480,'same')))/48 for y in S],[len(y)/48 for y in S]
if __name__=='__main__':
    A=sys.argv[1:]; K=[k for k in ALL if not A or any(k.startswith(a) for a in A)]
    print('坏：屁 猪 哼 兽 焰 爆 枪 嗝 喘       ',' '.join(f'{int(c):4d}' for c in C))
    with ProcessPoolExecutor(4) as ex:
        for k,g,a,b,v,t,l in ex.map(one,[(k,6) for k in K]):
            o=np.argsort(-a)[:4]; q=np.argsort(-b)[:3]; print(f'{k:11s}音量{g:6.1f} 长{np.mean(l):5.0f} 最响{np.round(t).astype(int).tolist()} 该{ALL[k][4]*1000:.0f}\n    ',' '.join(f'{v_:4.0f}' for v_ in v),'\n    坏 ',' '.join(f'{a[i]*100:.0f}/{b[i]*100:.0f}' for i in IB),'｜',' '.join(f'{names[i][:16]}{a[i]*100:.0f}' for i in o),'｜雨里',' '.join(f'{names[i][:12]}{b[i]*100:.0f}' for i in q),flush=True)
