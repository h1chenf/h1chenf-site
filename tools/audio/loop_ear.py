"""一直放着的那几段，听不听得出在转圈：数一数有多少下比旁边冒出来一截的（一段几十秒，每一圈都在同一个地方冒出来，三四圈就记住了）。
loop_ear.py 文件…：每 40 毫秒、二十段高低，比前后两秒的中间值高出多少分贝；高出 6 分贝以上、挨着两段都有的算一下"""
import sys,os,numpy as np,soundfile as sf
from scipy.ndimage import median_filter,label
def ear(x,fs=48000,w=.04,lift=6.):
    n=int(w*fs); m=len(x)//n; f=np.fft.rfftfreq(n,1/fs); e=np.geomspace(90,14000,21); out=0
    for c in range(x.shape[1]): P=np.abs(np.fft.rfft(x[:m*n,c].reshape(m,n)*np.hanning(n),axis=1))**2; out=out+np.stack([P[:,(f>=a)&(f<b)].mean(1) if ((f>=a)&(f<b)).any() else np.zeros(m) for a,b in zip(e,e[1:])],1)
    keep=out.max(0)>0; D=10*np.log10(out[:,keep]+1e-12); M=median_filter(np.pad(D,((25,25),(0,0)),mode='wrap'),size=(51,1))[25:-25]; T=10*np.log10(out.sum(1)+1e-12); E=D-M; share=10**((D-T[:,None])/10)          # 占整体不到百分之二的那一段冒出来也听不见
    hit=(E>lift)&(share>.02); q=hit[:,1:]&hit[:,:-1]; L,k=label(q,np.ones((3,3))); R=[]
    for i in range(1,k+1): a,b=np.where(L==i); R.append((float((E[:,1:]*(L==i)).max()),float(a.min()*w)))
    return sorted(R,reverse=True),m*w,D
if __name__=='__main__':
    for p in sys.argv[1:]:
        x,fs=sf.read(p,always_2d=True); R,T,_=ear(x,fs); a=np.array([r[0] for r in R]) if R else np.zeros(1); print(f"{os.path.basename(p):14s} {T:5.1f} 秒 冒出来 {len(R):4d} 下（一秒 {len(R)/T:4.1f}） 九分贝以上 {(a>9).sum():3d} 十二以上 {(a>12).sum():3d} 最高 {a.max():4.1f}  头几下 {[(round(r[0],1),round(r[1],1)) for r in R[:6]]}")
