"""看主程序从游戏里录的那一段：每一段多响，脚步从雨里冒出来多少"""
import sys; sys.path.insert(0,'/tmp/sfx/src')
import numpy as np, soundfile as sf, pyloudnorm as pyln
from mask import *
import subprocess
subprocess.run(['ffmpeg','-y','-loglevel','error','-i','/tmp/sfx/rec/game.mp3','-c:a','pcm_f32le','/tmp/sfx/rec/game.wav'],check=True)
x,r=sf.read('/tmp/sfx/rec/game.wav'); assert r==FS,r
m=pyln.Meter(FS); 
def seg(a,b): return x[int(a*FS):int(b*FS)]
def rms(s): return 10*np.log10((s**2).mean()+1e-12)
S=[('屋里',0.5,4.4),('街上光雨',6.6,9.2),('裸影走',9.5,13.6),('裸影跑',13.8,17.8),('缝腕',18,23.4),('裹躯',23.6,28.9),('披衣',29,37),('头一次碎',37.3,42.4),('再碎',42.6,47.8),('架崩、挥刀',48,52)]
for n,a,b in S:
    s=seg(a,b); print(f'{n:8s} {a:5.1f}-{b:5.1f}  RMS {rms(s):6.1f}  LUFS {m.integrated_loudness(s):6.1f}  峰 {20*np.log10(np.abs(s).max()+1e-9):6.1f}  左右差 {rms(s[:,0])-rms(s[:,1]):5.1f}')
e=np.sqrt(np.convolve((x**2).mean(1),np.ones(480)/480,'same'))[::480]; print('每 0.5 秒 RMS'); d=20*np.log10(e+1e-7)
print(' '.join(f'{10*np.log10((x[int(t*FS):int((t+.5)*FS)]**2).mean()+1e-12):.0f}' for t in np.arange(0,52,.5)))
