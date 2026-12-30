"""把两只怪的画成声谱，自己看有没有不该有的横线、断口"""
import sys,os,glob,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
import numpy as np, soundfile as sf, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from zc.foes import FOES
F='/tmp/sfx/final/'; K=sys.argv[2:] or list(FOES); n=int(np.ceil(len(K)/6)); T=float(sys.argv[1]) if len(sys.argv)>1 else 1.5
fig,ax=plt.subplots(n,6,figsize=(24,3.4*n))
for a in ax.flat[len(K):]: a.axis('off')
for a,k in zip(ax.flat,K):
    x,fs=sf.read(F+FOES[k][1]+f'/{k}_1.wav'); m=x.mean(1); m=m/np.abs(m).max(); m=np.pad(m,(480,max(0,int(T*fs)-len(m)))); a.specgram(m,NFFT=512,Fs=fs,noverlap=448,cmap='magma',vmin=-140,vmax=-40); a.set_yscale('symlog',linthresh=1000); a.set_ylim(60,20000); a.set_xlim(0,T); a.axvline(FOES[k][4]+.01,color='c',lw=.7,ls=':'); a.set_title(k,fontsize=12); a.tick_params(labelsize=7)
plt.tight_layout(); plt.savefig('/tmp/sfx/out/look4.png',dpi=52)
