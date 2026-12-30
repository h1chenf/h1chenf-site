"""放进雨里听不听得清：每个声音在 24 条频带、每 20 毫秒里比雨高多少分贝。
高 3 分贝以上才算露头；露头的带数和时长越多越清楚。"""
import sys; sys.path.insert(0,'/tmp/sfx/src')
import numpy as np
from zc.base import *
C=np.geomspace(60,14000,24)
def bands(x):
    if x.ndim>1: return np.maximum(bands(x[:,0]),bands(x[:,1]))
    n=960; h=240; m=max(1,(len(x)-n)//h+1); w=np.hanning(n); X=np.stack([np.abs(np.fft.rfft(np.pad(x[i*h:i*h+n],(0,max(0,n-len(x[i*h:i*h+n]))))*w))**2 for i in range(m)],1); f=np.fft.rfftfreq(n,1/FS); r=(C[1]/C[0])**.5
    return np.stack([X[(f>=c/r)&(f<max(c*r,c/r+51))].sum(0) for c in C])+1e-18
def floor(rain): return bands(rain).mean(1)
def heard(x,fl):
    s=10*np.log10(bands(x)/fl[:,None]); b=s.max(1); o=s>3
    return dict(top=s.max(),n=int((b>3).sum()),ms=int(o.any(0).sum()*5),area=float(np.maximum(s-3,0).sum()*.005),lo=b[:7].max(),mid=b[7:15].max(),hi=b[15:].max())
# ---- 混在雨里听着有多响（Moore 的"部分响度"简化版：雨和人耳的下限都算作底） ----
def tq(f): k=f/1000; return 3.64*k**-.8-6.5*np.exp(-.6*(k-3.3)**2)+1e-3*k**4          # 安静时刚听得见的声压级
def bed(fl,cal,spl=88.): return fl+10**((tq(C)-spl)/10)/cal                            # 雨 + 耳朵的下限；0 dBFS 当成 88 分贝声压
def part(x,fl,cal,bedp=None):
    b=bed(fl,cal) if bedp is None else bedp; E=bands(x); N=((E+b[:,None])**.3-b[:,None]**.3)*cal**.3; s=N.sum(0); k=np.hanning(11); k/=k.sum(); s=np.convolve(np.pad(s,(8,20)),k,'same'); return s*30.
