"""新做的打铁声和砍中，逐个查：格式、直流、爆点、起头在不在第 4 毫秒、收尾干不干净、左右差多少。"""
import sys,glob; sys.path.insert(0,'/tmp/sfx/src')
import numpy as np, soundfile as sf
F='/tmp/sfx/final/'; bad=0; n=0
for d in ('4_架刀/丁_脆','4_架刀/戊_铁砧','4_架刀/己_火星','4_架刀/庚_当啷','5_砍中/丁_利','5_砍中/戊_碎壳','5_砍中/己_断竹','5_砍中/庚_喷墨','5_砍中/辛_铮'):
    R=[]
    for p in sorted(glob.glob(F+d+'/*.wav')):
        i=sf.info(p); x,_=sf.read(p); n+=1; m=np.abs(x).max(1); pk=m.max(); on=int(np.argmax(m>pk*.12))/48; end=20*np.log10(m[-240:].max()/pk+1e-9); dc=abs(x.mean(0)).max(); lr=20*np.log10(np.sqrt((x[:,0]**2).mean())/np.sqrt((x[:,1]**2).mean())); hot=np.flatnonzero(m>pk*.985); run=int(np.max(np.diff(np.flatnonzero(np.r_[True,np.diff(hot)>1,True])))) if len(hot)>1 else 1; ok=i.samplerate==48000 and i.channels==2 and i.subtype=='PCM_24' and pk<.99 and dc<1e-3 and 3.<on<7. and end<-45 and abs(lr)<2.5 and run<6; bad+=not ok; R.append((round(len(x)/48),round(on,1),round(float(end)),round(float(lr),1),'' if ok else f'!!峰{pk:.2f} 直流{dc:.4f} 平{run}'))
    print(d,' '.join(f'{a}毫秒/起{b}/尾{c}/左右{e}{f}' for a,b,c,e,f in R))
print('一共',n,'个，不合格',bad)
