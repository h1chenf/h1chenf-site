"""一次性的声音（脚步、砍中、架刀）的尺子：五条宽带各自的响度、多快到顶、多久掉 20 / 40 分贝、重心在多高、里头有多少个小颗粒。"""
import numpy as np, sys, os
sys.path.insert(0,'/tmp/sfx/src'); from meter import load,FS
from scipy.signal import butter,sosfiltfilt
B=[('底',30,120),('低',120,400),('中',400,2000),('高',2000,6000),('气',6000,18000)]
def env(x,ms=3):
    n=int(FS*ms/1000); k=np.hanning(n*2+1); k/=k.sum(); return np.sqrt(np.convolve(x*x,k,'same')+1e-14)
def shot(x):
    if x.ndim>1: x=x.mean(1)
    x=x-np.mean(x); e=env(x); pk=np.argmax(e); on=np.nonzero(e>e[pk]*.03)[0]; a=on[0]; r={}
    r['atk']=(pk-a)/FS*1e3
    db=20*np.log10(e/e[pk]);
    def last(th):
        k=np.nonzero(db>th)[0]; return (k[-1]-pk)/FS*1e3
    r['t10'],r['t20'],r['t40']=last(-10),last(-20),last(-40)
    X=np.abs(np.fft.rfft(x,FS*2))**2; f=np.fft.rfftfreq(FS*2,1/FS); T=X.sum()
    r['b']=[10*np.log10(X[(f>=lo)&(f<hi)].sum()/T+1e-12) for _,lo,hi in B]
    r['cen']=np.exp((np.log(np.maximum(f[1:],20))*X[1:]).sum()/X[1:].sum())
    r['crest']=20*np.log10(np.abs(x).max()/np.sqrt((x[a:]**2).mean()+1e-14)); r['peak']=20*np.log10(np.abs(x).max()+1e-9)
    # 小颗粒：3 kHz 以上的短包络里高过旁边两倍的尖
    h=sosfiltfilt(butter(4,3000,'hp',fs=FS,output='sos'),x); eh=env(h,.4); sm=env(h,12); q=(eh>1.9*sm)&(eh>eh.max()*.02); r['grain']=int(((q[1:])&(~q[:-1])).sum()); r['dur']=len(x)/FS*1e3
    return r
def line(n,r): return f"{n[:30]:30s} 起{r['atk']:4.0f} 掉10:{r['t10']:4.0f} 20:{r['t20']:4.0f} 40:{r['t40']:4.0f}ms 重心{r['cen']:5.0f} | "+' '.join(f'{k}{v:4.0f}' for (k,_,_),v in zip(B,r['b']))+f" | 颗粒{r['grain']:3d} 峰{r['peak']:4.0f}"
if __name__=='__main__':
    for p in sys.argv[1:]: print(line(os.path.basename(p),shot(load(p,mono=True))))
