"""引擎里站着听.gd 录下来的：一处处认出放的是原来那一段的第几秒，找出换地方的几下，看那几下前后大小有没有塌、有没有鼓；
再看冒出来的那几下隔整整一圈还在不在老地方。rec_loop.py 名字=录音.wav 名字=原来.ogg"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,soundfile as sf
from scipy.signal import resample_poly,fftconvolve
from loop_ear import ear
def lv(x,fs,w=.4,h=.1): n=int(w*fs); k=int(h*fs); e=np.r_[0,np.cumsum((x**2).mean(1))]; i=np.arange(0,len(x)-n,k); return 10*np.log10((e[i+n]-e[i])/n+1e-12)
def where(x,s,fs,every=.5,w=.5):
    """每半秒认一回：跟原来那一段的哪儿最像"""
    n=int(w*fs); S=np.r_[s,s[:n]]; E=np.sqrt(np.convolve(S**2,np.ones(n),'valid'))+1e-9; o=[]
    for i in range(0,len(x)-n,int(every*fs)): q=x[i:i+n]; c=fftconvolve(S,q[::-1],'valid')/E/np.sqrt((q**2).sum()+1e-12); j=int(np.argmax(c)); o.append((i/fs,j/fs,float(c[j])))
    return o
def one(rec,src):
    x,fs=sf.read(rec,always_2d=True); s,f0=sf.read(src,always_2d=True); s=resample_poly(s,fs//100,f0//100,axis=0) if fs!=f0 else s; L=len(s)/fs; O=where(resample_poly(x.mean(1),1,4),resample_poly(s.mean(1),1,4),fs//4)          # 认地方用不着高的，压成四分之一，快得多
    H=[]; base=[(t,(p-t)%L,c) for t,p,c in O if c>.75]
    for a,b in zip(base,base[1:]):
        d=abs(a[1]-b[1]); d=min(d,L-d)
        if d>.05: H.append((a[0]+.5,b[0]))                         # 这一段里在换
    A=lv(x,fs); B=lv(np.r_[s,s[:fs]],fs); t=np.arange(len(A))*.1; Z=[]
    for a,b in H: i=(t>a-.3)&(t<b); j=((t>a-5)&(t<a-.5))|((t>b+.5)&(t<b+5)); Z.append((round(a,1),round(b-a,1),round(float(A[i].mean()-A[j].mean()),1),round(float(A[i].min()-A[j].mean()),1),round(float(A[i].max()-A[j].mean()),1)))
    print(os.path.basename(rec),f'{len(x)/fs:.0f} 秒，换了 {len(H)} 回；半秒一格的大小：原来 {B.std():.2f}（{B.min()-B.mean():+.1f}到{B.max()-B.mean():+.1f}） 录下来 {A.std():.2f}（{A.min()-A.mean():+.1f}到{A.max()-A.mean():+.1f}），平均差 {A.mean()-B.mean():+.2f} 分贝')
    print('   每回（第几秒，换了多久，比前后 平均、最低、最高）',Z)
    R,T,D=ear(x,fs); g=np.zeros(int(T/.04)+2)
    for v,a in R: g[int(a/.04)]=v
    k=int(round(L/.04)); g=np.convolve(g,[.5,1,.5],'same'); r=lambda lag:float((g[lag:]*g[:len(g)-lag]).sum()/np.sqrt((g[lag:]**2).sum()*(g[:len(g)-lag]**2).sum()+1e-9)) if lag<len(g)-50 else float('nan')
    print(f'   冒出来的那几下，隔整整一圈（{L:.0f} 秒）还在老地方：{max(r(k-1),r(k),r(k+1)):.2f}（1 是一模一样；随便错开的底子 {np.mean([r(q) for q in range(k+60,k+160,7)]):.2f}）')
if __name__=='__main__':
    for a in sys.argv[1:]: one(*a.split('=',1))
