"""把几段声音画成一排：上面波形，下面频谱图。用法 look.py 出图.png 起点秒 长度秒 文件..."""
import sys; sys.path.insert(0,'/tmp/sfx/src')
import numpy as np, os, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from meter import load,FS
def pic(out,items,t0=0,dur=2.,win=512,fmin=60,rows=None,db=75):
    k=len(items); c=min(k,4) if rows is None else int(np.ceil(k/rows)); r=int(np.ceil(k/c)); fig,ax=plt.subplots(2*r,c,figsize=(5.2*c,3.6*r),gridspec_kw=dict(height_ratios=[1,2.4]*r),squeeze=False)
    for i,(nm,x) in enumerate(items):
        x=x.mean(1) if x.ndim>1 else x; x=x[int(t0*FS):int((t0+dur)*FS)]; a,b=ax[2*(i//c)][i%c],ax[2*(i//c)+1][i%c]; t=np.arange(len(x))/FS*1e3
        a.plot(t,x,lw=.4,c='k'); a.set_xlim(0,dur*1e3); a.set_title(nm,fontsize=9); a.tick_params(labelsize=6)
        hop=max(1,int(dur*FS/900)); w=np.hanning(win); m=max(1,(len(x)-win)//hop); S=np.array([np.abs(np.fft.rfft(x[j*hop:j*hop+win]*w,4096)) for j in range(m)]).T; f=np.fft.rfftfreq(4096,1/FS)
        S=20*np.log10(S/S.max()+1e-9); g=np.geomspace(fmin,20000,260); S=np.array([np.interp(g,f,S[:,j]) for j in range(m)]).T
        b.imshow(S,origin='lower',aspect='auto',extent=[win/2/FS*1e3,(m*hop+win/2)/FS*1e3,0,1],vmin=-db,vmax=0,cmap='magma'); b.set_xlim(0,dur*1e3); q=[100,300,1000,3000,10000]; b.set_yticks([np.log(v/fmin)/np.log(20000/fmin) for v in q],[str(v) for v in q],fontsize=7); b.tick_params(labelsize=6)
    for j in range(k,r*c): ax[2*(j//c)][j%c].axis('off'); ax[2*(j//c)+1][j%c].axis('off')
    plt.tight_layout(pad=.4); plt.savefig(out,dpi=70); plt.close()
if __name__=='__main__': pic(sys.argv[1],[(os.path.basename(p),load(p)) for p in sys.argv[4:]],float(sys.argv[2]),float(sys.argv[3]))
