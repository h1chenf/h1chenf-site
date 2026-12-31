"""脚步从雨里露出来多少：把每一步对齐叠起来看，跟光有雨的那几秒比"""
import sys; sys.path.insert(0,'/tmp/sfx/src')
import numpy as np, soundfile as sf
from mask import *
x,_=sf.read('/tmp/sfx/rec/game.wav'); B=bands(x)   # 每 5 毫秒一格
rain=B[:,int(6.6/.005):int(9.2/.005)]; fl=rain.mean(1); cal=10**-3/fl.sum()
def part_of(E): b=bed(fl,cal); N=((E+b[:,None])**.3-b[:,None]**.3)*cal**.3; return N.sum(0)*30.
P=part_of(B); k=np.hanning(11); k/=k.sum(); P=np.convolve(P,k,'same')
print('光有雨：平均 %.2f  九成 %.2f  最高 %.2f'%(P[1320:1840].mean(),np.percentile(P[1320:1840],90),P[1320:1840].max()))
def fold(a,b,T):
    best=None
    n=int(T/.005*20)/20
    i=np.arange(int(a/.005),int(b/.005)); ph=((i*.005-a)%T); H=np.array([P[i[(ph>=q*T/22)&(ph<(q+1)*T/22)]].mean() for q in range(22)]); return H
for n,a,b,T in (('裸影走',9.5,13.6,.4417),('裸影跑',13.9,17.8,.30),('缝腕走',18.1,20.6,.4417),('缝腕跑',21.,23.3,.3),('裹躯走',23.6,26.1,.4417),('裹躯跑',26.5,28.8,.3),('披衣走',29.2,32.5,.4417),('披衣跑',33.5,36.4,.3)):
    H=fold(a,b,T); s=P[int(a/.005):int(b/.005)]; r=np.roll(H,-int(H.argmax())); print(f'{n} 平均 {s.mean():5.2f} 最高 {s.max():5.1f}  叠起来最高 {H.max():5.2f} 最低 {H.min():5.2f} 差 {H.max()-H.min():5.2f}   ', ' '.join(f'{v:.1f}' for v in r[:12]))
for a,b,n in ((11.0,12.8,24),):
    s=10*np.log10(B[:,int(a/.005):int(b/.005)]/fl[:,None])
    pk=[(round(a+i*.005,2),round(float(s[:,i].max()),1),int(C[s[:,i].argmax()])) for i in range(1,s.shape[1]-1) if s[:,i].max()>9 and s[:,i].max()>=s[:,i-1].max() and s[:,i].max()>s[:,i+1].max()]
    print(pk[:40])
