"""换一段壳那几回，从引擎里录下来的（film/go2.sh 工程 dark 目录）：缝布、剪线、站起来在黑屏闷着的雨里各露出多少，最响在第几秒。rec_dark.py 目录…"""
import sys,os,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import warnings; warnings.filterwarnings('ignore')
from t_lv3 import *
PRE=json.load(open('/tmp/sfx/game/sfx_table.json'))['master']['db']
from scipy.signal import correlate
for D in sys.argv[1:]:
    D=D.rstrip('/')+'/'; e=json.load(open(D+'dark.json')); a=[x[0] for x in e if x[1]=='# 开始'][0]
    me,fs=sf.read(D+'dark_me.wav'); al,_=sf.read(D+'dark_all.wav'); foe,_=sf.read(D+'dark_foe.wav'); n=min(len(me),len(al),len(foe)); me,al,foe=me[:n],al[:n],foe[:n]; g=10**(PRE/20)
    x=(me+foe).mean(1)[:96000]; y=al.mean(1)[:96000]; c=correlate(y,x,'full',method='fft'); lag=int(np.argmax(np.abs(c))-len(x)+1)
    me=me*g; bg=al-np.roll(me+foe*g,lag,0); me=np.roll(me,lag,0)
    ev=[((x[0]-a)/60,x[1].split('/')[-1]) for x in e if x[0]>=a and not x[1].startswith('#')]; print('==',D,'录了',round(n/48000,2),'秒')
    f2=floor(bg[int(1.45*48000):int(2.0*48000)]); cal=10**-3/fl.sum()
    for t,nm in ev:
        if nm.startswith('sew') or nm in('first','wake') or nm.startswith('rise'):
            i=int(t*48000); L=int(.70*48000); s=me[i:i+L]; b=bg[i:i+L]; dB=lambda z:round(20*np.log10(np.sqrt((z**2).mean())+1e-9),1)
            q=part(s,f2,cal); hop=len(s)/48000/max(len(q),1); print(f"{nm:8s} 在 {t:.2f} 秒 自己 {dB(s)} 雨 {dB(b)} 分贝，露出 {q.max():.1f}，最响在 {t+np.argmax(q)*hop:.2f}")
