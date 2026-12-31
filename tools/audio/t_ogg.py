"""存成 ogg 以后，头一下的位置和冲头走没走样"""
import sys,glob,os; sys.path.insert(0,'/tmp/sfx/src')
from zc.base import *; from zc.tailor import FOES
e=lambda z,ms:np.sqrt(np.convolve((z**2).mean(1),np.ones(smp(ms/1e3))/smp(ms/1e3),'same'))
B=[]
for k,v in FOES.items():
    for p in sorted(glob.glob(f'/tmp/sfx/final/{v[1]}/{k}_*.wav')):
        x=sf.read(p)[0]; y=sf.read('/tmp/sfx/game/foes/'+os.path.basename(p)[:-4]+'.ogg')[0]; on=lambda z:int(np.argmax(e(z,1)>e(x,1).max()*.2))/48
        a=e(x,45); b=e(y,45); i=int(np.argmax(a)); lost=20*np.log10(b[i]/a[i]); h=lambda z:20*np.log10(rms(hp(z[:smp(.03)],2000))+1e-9)
        B.append((os.path.basename(p),v[4],on(y)-on(x),lost,h(y)-h(x)))
t=[b for b in B if b[1]<.02]; print('打击一类',len(t),'个，起头差 %.2f 到 %.2f 毫秒'%(min(b[2] for b in t),max(b[2] for b in t)),'；头 30 毫秒高处差 %.1f 到 %.1f 分贝'%(min(b[4] for b in t),max(b[4] for b in t)))
print('全部：原来最响那一刻的轻重差 %.2f 到 %.2f 分贝'%(min(b[3] for b in B),max(b[3] for b in B)))
