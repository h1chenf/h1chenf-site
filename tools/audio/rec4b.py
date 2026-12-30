"""游戏里录下来的打铁声还脆不脆：头 120 毫秒里 2 千到 9 千赫占多少、尖不尖，跟原件比"""
import sys,json,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
from zc.base import *; from scipy.signal import resample_poly
import glob
def rd(p): x,fs=sf.read(p); return x if fs==48000 else resample_poly(x,160,147,axis=0)
def hi(y): m=y.mean(1) if y.ndim>1 else y; S=np.abs(np.fft.rfft(m*np.hanning(len(m)),8192))**2; f=np.fft.rfftfreq(8192,1/48000); return 100*S[(f>2000)&(f<9000)].sum()/S[f>60].sum()
o=[sf.read(p)[0] for p in sorted(glob.glob('/tmp/sfx/final/4_架刀/戊_铁砧/parry_*.wav'))]; print('原件',[round(hi(x[:smp(.12)])) for x in o])
D=(sys.argv[1] if len(sys.argv)>1 else '/tmp/sfx/gd5/'); al=rd(D+'waver_all.wav'); ev=json.load(open(D+'waver.json')); e=np.abs(hp(al.mean(1),2000,2))
for t,k,c,q in ev:
    if k=='parry':
        a=t/60*.984; i=smp(a-.25); j=i+int(np.argmax(e[i:i+smp(.5)])); s=j-smp(.004); print(f'第 {t} 格的架住：最响在 {j/48000:.2f} 秒，最高峰 {20*np.log10(np.abs(al[s:s+smp(.12)]).max()):.1f} 分贝，亮的占 {hi(al[s:s+smp(.12)]):.0f}%')
