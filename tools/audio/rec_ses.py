"""整场多响、顶不顶头（引擎里打着录.gd 录的）。rec_ses.py 文件.wav…"""
import sys,os,json,collections,numpy as np,soundfile as sf
for p in sys.argv[1:]:
    x,fs=sf.read(p); L=json.load(open(p+'.json')); c=collections.Counter(k.split('/')[0] for _,k in L); top=np.abs(x).max(1); hot=int((top>10**(-0.6/20)).sum())
    w=int(.4*fs); e=np.r_[0,np.cumsum((x**2).mean(1))]; i=np.arange(0,len(x)-w,int(.1*fs)); r=10*np.log10((e[i+w]-e[i])/w+1e-12)
    print(os.path.basename(p),f'{len(x)/fs:.1f} 秒，速率 {fs}，最高 {20*np.log10(top.max()):.2f}，顶到头的点 {hot}；每 0.4 秒多大：一成 {np.percentile(r,10):.1f} 中间 {np.percentile(r,50):.1f} 九成 {np.percentile(r,90):.1f} 最大 {r.max():.1f}',dict(c.most_common(12)))
