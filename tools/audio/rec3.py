"""从引擎里录下来的那一段，量每一下露出多少、挥刀的顶是不是正好落在砍中的那一刻，跟试听页上定的比"""
import sys,json,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
from t_lv3 import *
x,fs=sf.read('/tmp/sfx/gd4/out.wav'); x=x*10**(3/20); print('秒',round(len(x)/fs,2),'最高峰',round(20*np.log10(np.abs(x).max())-3,1),'分贝')          # 总线先减 3 分贝，量的时候加回来
def bedf(a,b): return bands(x[smp(a):smp(b)]).mean(1)
fl0=bedf(20.2,20.8); cal0=10**-3/fl.sum(); print('雨', round(10*np.log10(fl0.sum()/fl.sum()),1),'分贝（跟定音量时的大雨比，这里放的是细雨）')
ev=json.load(open('/tmp/sfx/gd4/log.json')); 
def find(n,a):
    """录音的钟和游戏的钟走得不一样快，拿原件去对，找准它在录音里从哪儿开始"""
    import soundfile as sf
    y,_=sf.read('/tmp/sfx/gd4/sfx/'+n+('.ogg' if 'step' in n else '.wav')); y=y.mean(1)[:smp(.35)]; a0=max(0,smp(a-.35)); z=x[a0:smp(a+.6)].mean(1); from scipy.signal import fftconvolve; b=lambda v:hp(v,300,2); c=fftconvolve(b(z),b(y)[::-1],'valid'); return (a0+int(np.argmax(np.abs(c))))/FS
want={'swing/light':22,'swing/heavy':32,'hurt/0':32,'hurt/1':45,'hurt/2':62,'hurt/3':78,'shatter/0':45,'shatter/1':55,'shatter/2':68,'shatter/3':84,'burn/burn':40,'hit/cut':71,'hit/heavy':86,'hit/parry':100}
T0={}
for t,n in ev: T0[(t,n)]=find(n,t/60*.9915)
pr=None
for (t,n),a in T0.items():
    s=x[smp(a):smp(a+.6)]; e=np.sqrt(np.convolve((s**2).mean(1),np.ones(smp(.02))/smp(.02),'same')); w=[v for k,v in want.items() if n.startswith(k)]; print(f"{a:6.3f} 秒（按格数 {t/60:6.3f}） {n:22s} 雨里 {part(s,fl,cal).max():6.1f} 定的 {w[0] if w else '':>4}  最响在 {np.argmax(e)/48:4.0f} 毫秒")
