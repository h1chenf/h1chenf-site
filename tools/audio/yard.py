"""一下一下的短声音量个大概：多久起来、多久掉、十二条带的高低随时间怎么走。拿真录音当尺子，再量自己的。"""
import sys,glob,os; sys.path.insert(0,'/tmp/sfx/src')
import numpy as np
from meter import load
FS=48000; C=np.geomspace(63,14000,12); R=(C[1]/C[0])**.5
def show(nm,x,parts=(.0,.02,.06,.15,.3,.6)):
    m=x.mean(1) if x.ndim>1 else x; k=48*3; e=np.sqrt(np.convolve(m**2,np.ones(k)/k,'same')); p=int(e.argmax()); q=np.nonzero(e>e[p]*.1)[0]; on=q[0]; d=lambda g:(np.nonzero(e[p:]<e[p]*g)[0][:1]/48 if (e[p:]<e[p]*g).any() else [999])[0]
    out=[]
    for a,b in zip(parts[:-1],parts[1:]):
        s=m[on+int(a*FS):on+int(b*FS)]
        if len(s)<400: break
        s=np.pad(s*np.hanning(len(s)) if len(s)<2000 else s,(0,max(0,8192-len(s)))); X=np.abs(np.fft.rfft(s))**2/len(m[on+int(a*FS):on+int(b*FS)]); f=np.fft.rfftfreq(len(s),1/FS); out.append([10*np.log10(X[(f>=c/R)&(f<c*R)].sum()+1e-14) for c in C])
    out=np.array(out); top=out.max(); print(f'{nm[:30]:30s} 长{len(m)/48:5.0f} 起{(p-on)/48:5.1f} 掉10dB{d(.316):5.0f} 掉20dB{d(.1):5.0f} 毫秒'); 
    for (a,b),r in zip(zip(parts[:-1],parts[1:]),out): print(f'   {a*1000:4.0f}-{b*1000:<4.0f}',' '.join(f'{v-top:4.0f}' for v in r))
if __name__=='__main__':
    print('            ',' '.join(f'{int(c):4d}' for c in C))
    for p in sys.argv[1:]: show(os.path.basename(p),load(p))
