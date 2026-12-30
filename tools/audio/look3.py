"""把新的一批画成声谱，自己看有没有不该有的横线、断口"""
import sys,os,glob,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
import numpy as np, soundfile as sf, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
F='/tmp/sfx/final/'; R=['6_挥刀/甲_薄/light_1','6_挥刀/乙_沉/light_1','6_挥刀/乙_沉/heavy_1','6_挥刀/丙_撕/heavy_1','7_挨打/甲_闷/0裸影/hurt_1','7_挨打/甲_闷/1缝腕/hurt_1','7_挨打/甲_闷/2裹躯/hurt_1','7_挨打/甲_闷/3披衣/hurt_1','7_挨打/乙_裂/0裸影/hurt_1','7_挨打/乙_裂/3披衣/hurt_1','8_碎掉/甲_散/0裸影/shatter_1','8_碎掉/甲_散/3披衣/shatter_1','8_碎掉/乙_裂/0裸影/shatter_1','8_碎掉/乙_裂/3披衣/shatter_1','8_碎掉/丙_崩线/1缝腕/shatter_1','8_碎掉/丙_崩线/3披衣/shatter_1','9_落地/甲_踏水/1缝腕/land_1','9_落地/甲_踏水/3披衣/land_1','9_落地/乙_踩实/3披衣/land_1','10_灼退/甲_嗤/burn_1']
E=dict(zip(['甲_薄','乙_沉','丙_撕','甲_闷','乙_裂','甲_散','丙_崩线','甲_踏水','乙_踩实','甲_嗤'],['A-thin','B-heavy','C-tear','A-dull','B-crack','A-ash','C-thread','A-water','B-stone','A-hiss']))
fig,ax=plt.subplots(4,5,figsize=(20,13))
for a,p in zip(ax.flat,R):
    x,fs=sf.read(F+p+'.wav'); m=x.mean(1); m=np.pad(m,(480,max(0,int(.75*fs)-len(m)))); a.specgram(m,NFFT=512,Fs=fs,noverlap=448,cmap='magma',vmin=-150,vmax=-50); a.set_yscale('symlog',linthresh=1000); a.set_ylim(60,20000); a.set_xlim(0,.75); q=p.split('/'); a.set_title(q[0].split('_')[0]+' '+E.get(q[1],'?')+' '+(q[2][0] if len(q)>3 else q[-1]),fontsize=10)
plt.tight_layout(); plt.savefig('/tmp/sfx/out/look3.png',dpi=60)
