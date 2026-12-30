"""量声音的尺子：把一段声音拆成 24 条耳朵那样宽的频带，量每条带的响度、起伏、尖不尖、各种快慢的抖动、带跟带一起动不动。
拿真雨、真脚步的录音量一遍当标尺，再量合成的，看差在哪。录音只拿来量，不进成品。"""
import numpy as np, soundfile as sf, sys, json, subprocess, os, tempfile
from scipy.signal import resample_poly
FS=48000
def load(p,fs=FS,mono=False,t0=0,dur=None):
    if p.endswith(('.mp3','.m4a','.ogg','.flac','.webm')):
        cmd=['ffmpeg','-v','error']+(['-ss',str(t0)] if t0 else [])+['-i',p]+(['-t',str(dur)] if dur else [])+['-f','f32le','-ac','2','-ar',str(fs),'-']
        x=np.frombuffer(subprocess.run(cmd,capture_output=True).stdout,np.float32).reshape(-1,2).astype(np.float64)
    else:
        x,f=sf.read(p,always_2d=True)
        if f!=fs:
            from math import gcd
            g=gcd(f,fs); x=resample_poly(x,fs//g,f//g,axis=0)
        x=x[int(t0*fs):]
        if dur: x=x[:int(dur*fs)]
        if x.shape[1]==1: x=np.repeat(x,2,1)
    return x.mean(1) if mono else x
def erb(f): return 21.4*np.log10(1+.00437*f)
def ierb(e): return (10**(e/21.4)-1)/.00437
N=24; EDGE=np.linspace(erb(60),erb(17000),N+2); CF=ierb(EDGE[1:-1])
def bands(x,fs=FS,fe=600):
    """每条带的包络，抽到 fe 赫兹"""
    n=len(x); X=np.fft.rfft(x); f=np.fft.rfftfreq(n,1/fs); e=erb(f); out=[]
    m=int(round(n*fe/fs))
    for i in range(N):
        c,w=EDGE[i+1],EDGE[1]-EDGE[0]
        g=np.where(abs(e-c)<w,np.cos((e-c)/w*np.pi/2),0)
        k=np.nonzero(g)[0]; lo,hi=k[0],k[-1]+1
        # 解析信号搬到低频再短 ifft，省时间
        L=hi-lo; M=max(L,m); M=int(2**np.ceil(np.log2(M)))
        z=np.zeros(M,complex); z[:L]=2*X[lo:hi]*g[lo:hi]
        env=np.abs(np.fft.ifft(z))*M/n
        # 低通到 fe/2 后抽样
        E=np.fft.rfft(env); r=M/n; keep=int(n*fe/2/fs); keep=min(keep,len(E)-1)
        E=E[:keep+1]; ee=np.fft.irfft(E,2*keep)*(2*keep)/M
        out.append(np.maximum(ee,0))
    L=min(map(len,out)); return np.array([o[:L] for o in out]),fe
MB=[(.5,2),(2,5),(5,12),(12,30),(30,80),(80,200)]
def texture(x,fs=FS):
    E,fe=bands(x,fs); mu=E.mean(1); rms=np.sqrt((E**2).mean(1))
    d=E-mu[:,None]; sd=d.std(1); cv=sd/mu; sk=(d**3).mean(1)/sd**3; ku=(d**4).mean(1)/sd**4
    P=np.abs(np.fft.rfft(d*np.hanning(d.shape[1]),axis=1))**2; f=np.fft.rfftfreq(d.shape[1],1/fe)
    tot=P[:,(f>.5)&(f<200)].sum(1); mod=np.array([[P[i,(f>=a)&(f<b)].sum()/tot[i] for a,b in MB] for i in range(N)])
    C=np.corrcoef(np.maximum(E,1e-12)**.3)
    cc=[np.mean([C[i,i+k] for i in range(N-k)]) for k in (1,2,4,8)]
    return dict(level=20*np.log10(rms+1e-12),cv=cv,skew=sk,kurt=ku,mod=mod,cc=np.array(cc))
def table(name,t,ref=None):
    lv=t['level']-np.max(t['level'])
    print(f'== {name}')
    print('频率 ',' '.join(f'{int(c):5d}' for c in CF[::2]))
    print('响度 ',' '.join(f'{v:5.1f}' for v in lv[::2]))
    print('起伏 ',' '.join(f'{v:5.2f}' for v in t['cv'][::2]))
    print('尖峰 ',' '.join(f'{v:5.1f}' for v in t['kurt'][::2]))
    m=t['mod']; print('抖动(低/中/高频带) ',' | '.join(' '.join(f'{v*100:3.0f}' for v in m[a:b].mean(0)) for a,b in((2,8),(8,16),(16,23))),'  连动',' '.join(f'{v:.2f}' for v in t['cc']))
if __name__=='__main__':
    for p in sys.argv[1:]:
        x=load(p,mono=True); x=x[:FS*30]; table(os.path.basename(p),texture(x))
