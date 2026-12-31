"""试听页从头走到尾录下来的：最高峰、过没过限幅的线、每一段多响"""
import sys,warnings; warnings.filterwarnings('ignore'); import numpy as np,soundfile as sf,pyloudnorm as pl
A,_=sf.read('/tmp/sfx/out/page_tour_前.wav'); B,fs=sf.read('/tmp/sfx/out/page_tour_后.wav'); m=pl.Meter(fs)
print('限幅前最高峰 %.2f 分贝，过 .86 的样点 %d；限幅后最高峰 %.2f'%(20*np.log10(np.abs(A).max()),(np.abs(A)>.86).sum(),20*np.log10(np.abs(B).max())))
for t in range(0,int(len(B)/fs)-1,2): x=B[t*fs:(t+2)*fs]; print(f'{t:3d}-{t+2:2d} 秒 {m.integrated_loudness(x) if len(x)>.5*fs else 0:6.1f} LUFS  峰 {20*np.log10(np.abs(x).max()+1e-9):6.1f}')
