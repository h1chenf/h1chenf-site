"""查两只怪的那一批：头尾、直流、左右、各遍之间差多少、最要紧的一刻对不对、跟主角的声音叠在一起还听不听得见"""
import sys,os,glob,json,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from t_lv3 import *; from zc.tailor import FOES
from scipy.signal import fftconvolve
L=json.load(open(F+'levels.json')); BAD=[]; bad=lambda p,w:BAD.append((p,w))
def env(x,ms=5): k=smp(ms/1e3); return np.sqrt(np.convolve((x**2).mean(1),np.ones(k)/k,'same'))
D={}
for k,v in FOES.items():
    P=sorted(glob.glob(F+v[1]+f'/{k}_*.wav')); D[k]=[]
    if len(P)!=v[2]: bad(k,f'个数 {len(P)} 该 {v[2]}')
    for p in P:
        x,fs=sf.read(p); n=os.path.basename(p); D[k].append(x); m=np.abs(x).max()
        if fs!=48000 or x.ndim!=2 or sf.info(p).subtype!='PCM_24' or not np.isfinite(x).all(): bad(n,'格式')
        if m>.86: bad(n,f'顶到头 {m:.2f}')
        if np.abs(x[0]).max()>m*.004: bad(n,f'开头不是零 {np.abs(x[0]).max()/m:.4f}')
        if np.abs(x[-1]).max()>m*.003: bad(n,f'结尾不是零 {np.abs(x[-1]).max()/m:.4f}')
        if abs(x.mean())>1e-4: bad(n,f'直流 {x.mean():.5f}')
        r=20*np.log10(rms(x[:,0])/rms(x[:,1])); 
        if abs(r)>3.5: bad(n,f'左右差 {r:.1f}')
        z=10*np.log10((x.mean(1)**2).mean()/((x**2).mean()+1e-20)); 
        if z<-3.2: bad(n,f'并成单声道掉 {z:.1f}')
        if v[4]<.02:
            e=env(x,2); on=int(np.argmax(e>e.max()*.2))/48
            if on>v[4]*1000+4: bad(n,f'头一下晚了 {on:.1f} 毫秒')
    q=[part(x*10**(L[v[1].split("_",1)[1]]/20),fl,cal).max() for x in D[k]]
    if max(q)>min(q)*1.45+1: bad(k,'几遍轻重差太多 '+' '.join(f'{a:.0f}' for a in q))
    for i in range(len(P)):
        for j in range(i):
            a,b=(hp(D[k][t].mean(1)[:smp(.4)],150,1) for t in (i,j)); c=np.abs(fftconvolve(a,b[::-1])).max()/np.sqrt((a**2).sum()*(b**2).sum())
            if c>.75: bad(k,f'{i+1} 和 {j+1} 太像 {c:.2f}')
print(sum(map(len,D.values())),'个文件，不对劲的',len(BAD)); [print('  ',*b) for b in BAD]
# 记号被主角自己的声音盖住没有：主角正跑着、正挥刀、正砍中
G=lambda d,k,pat='*',i=0: rd(sorted(glob.glob(F+d+'/'+pat+'.wav'))[i])*10**(L[k]/20)
FO=lambda k,i=0: D[k][i]*10**(L[FOES[k][1].split('_',1)[1]]/20)
def over(x,ys):
    """x 从 ys 底下露出来多少：把 ys 在那一刻的样子也算进底里"""
    T=smp(.9); a=np.zeros((T,2)); a[:min(T,len(x))]=x[:T]; b=np.zeros((T,2))
    for y,t in ys: i=smp(max(t,0)); y=y[smp(max(-t,0)):]; m=min(len(y),T-i); b[i:i+m]+=y[:m]
    B=bands(b); E=bands(a); w=int(np.argmax(E.sum(0))); lo,hi=max(0,w-4),w+5; bb=B[:,lo:hi].mean(1)+fl; return part(x,fl,cal,bed(bb,cal)).max()
H={'跑着_裹躯':[(G('2_脚步/甲_踏水/2裹躯','甲_踏水/2裹躯','run_l*'),0.)],'跑着_披衣':[(G('2_脚步/甲_踏水/4完人壳','甲_踏水/4完人壳','run_l*'),0.)],'挥刀轻':[(G('6_挥刀/乙_沉','挥刀/乙_沉/light','light_*'),-.09)],'挥刀重':[(G('6_挥刀/乙_沉','挥刀/乙_沉/heavy','heavy_*'),-.139)],'砍中轻':[(G('5_砍中/丁_利','砍中/丁_利','cut_*'),0.)],'砍中 0.1 秒前':[(G('5_砍中/丁_利','砍中/丁_利','cut_*'),-.1)]}
print('从雨里露出来的，再叠上主角自己的声音：'); print(' '*10,'光有雨',' '.join(H))
for k in ('gold','red','drop','stab','kick','sweep','push','coil','drip'): print(f"{k:9s} {np.mean([part(FO(k,i),fl,cal).max() for i in range(len(D[k]))]):6.1f}",' '.join(f"{np.mean([over(FO(k,i),h) for i in range(len(D[k]))]):{len(n)*2-n.count('_')-n.count(' ')}.1f}" for n,h in H.items()))
