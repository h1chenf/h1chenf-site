"""出厂检查：每个文件有没有咔哒头尾、直流、削顶、空的；架刀的铁声各留多久。"""
import sys,os,glob; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from zc.base import *
F='/tmp/sfx/final/'; bad=0; P=sorted(glob.glob(F+'**/*.wav',recursive=True)); g={}
for p in P:
    x,fs=sf.read(p); i=sf.info(p); a=np.abs(x); pk=a.max(); m=[]
    if fs!=48000 or x.ndim!=2 or i.subtype!='PCM_24': m.append('格式')
    if pk>.999 or pk<.02: m.append(f'峰{pk:.3f}')
    if a[:3].max()>pk*.02: m.append(f'头{a[:3].max()/pk:.3f}')
    if a[-3:].max()>pk*.002: m.append(f'尾{a[-3:].max()/pk:.4f}')
    if abs(x.mean(0)).max()>pk*.004: m.append(f'直流{abs(x.mean(0)).max()/pk:.4f}')
    if not np.isfinite(x).all(): m.append('坏数')
    r=20*np.log10((rms(x[:,0])+1e-9)/(rms(x[:,1])+1e-9))
    if abs(r)>(9 if '剪线' in p else 4.5): m.append(f'左右差{r:.1f}')
    if m: bad+=1; print(p[len(F):],m)
    if '4_架刀' in p:
        z=bp(x.mean(1),600,5000,2); e=np.sqrt(np.convolve(z*z,np.ones(240)/240,'same')); e/=e.max(); q=np.argmax(e); f=[(q+np.nonzero(20*np.log10(e[q:]+1e-9)>-d)[0][-1])/48 for d in (10,20,30)]; g.setdefault(p.split('/')[-2],[]).append(f)
print(len(P),'个文件，有毛病的',bad); [print(k,'铁声掉 10/20/30 分贝在第几毫秒',np.round(np.mean(v,0))) for k,v in g.items()]
