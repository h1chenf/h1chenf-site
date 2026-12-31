"""一直响着的那种声音量个大概：十二条带的高低、隔半秒的起伏（低中高各多深）、有多少一颗一颗的（尖峰）。拿真录音当尺子，再量自己的。bed_look.py 文件...（可写 文件@从第几秒+几秒）"""
import sys,os; sys.path.insert(0,'/tmp/sfx/src')
import numpy as np
from meter import load
from scipy.signal import butter,sosfiltfilt
FS=48000; C=np.geomspace(63,14000,12); R=(C[1]/C[0])**.5
def kurt(x): x=x-x.mean(); return (x**4).mean()/((x**2).mean()**2+1e-30)
def look(nm,x):
    m=x.mean(1) if x.ndim>1 else x; X=np.abs(np.fft.rfft(m))**2; f=np.fft.rfftfreq(len(m),1/FS); v=np.array([10*np.log10(X[(f>=c/R)&(f<c*R)].sum()+1e-14) for c in C]); cen=np.exp((np.log(np.maximum(f,20))*X)[f>20].sum()/X[f>20].sum())
    out=[]
    for a,b in ((100,500),(500,2000),(2000,8000)):
        y=sosfiltfilt(butter(4,[a,b],'band',fs=FS,output='sos'),m); q=lambda T:(lambda s:20*np.log10(np.sqrt((s**2).mean(1))+1e-9).std())(y[:len(y)//int(T*FS)*int(T*FS)].reshape(-1,int(T*FS))); out.append((q(.5),q(.02),kurt(y)))
    print(f'{nm[:26]:26s} {len(m)/FS:5.1f}秒 重心{cen:5.0f}  '+' '.join(f'{x:4.0f}' for x in v-v.max())+'  | 起伏 半秒/20毫秒/尖  '+'  '.join(f'{a:.1f}/{b:.1f}/{c:.1f}' for a,b,c in out))
if __name__=='__main__':
    print(' '*46,' '.join(f'{int(c):4d}' for c in C))
    for p in sys.argv[1:]:
        q=p.split('@'); x=load(q[0]); 
        if len(q)>1: a,l=map(float,q[1].split('+')); x=x[int(a*FS):int((a+l)*FS)]
        look(os.path.basename(q[0])+('@'+q[1] if len(q)>1 else ''),x)
