"""查第五包：头尾、直流、左右、各遍之间差多少、像不像同一个文件、最要紧的一刻早没早"""
import sys,os,glob,json,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from t_lv3 import *; from make5 import POOL
from scipy.signal import fftconvolve
L=json.load(open(F+'levels.json')); BAD=[]; bad=lambda p,w:BAD.append((p,w)); N=0
def env(x,ms=2): k=smp(ms/1e3); return np.sqrt(np.convolve((x**2).mean(1),np.ones(k)/k,'same'))
def key(p): return p['dir'].split('/',1)[1] if p['dir'].startswith('2_') else p['dir'].split('_',1)[1]
if __name__=='__main__':
    for k,v in POOL.items():                                       # sew_ 是血条上的，摆在左下角，左右本来就不一样大；料子落下来是慢慢起的
        P=sorted(glob.glob(f"{F}{v['dir']}/{v['nm']}_*.wav")); D=[]; N+=len(P)
        if len(P)!=v['n']: bad(k,f"个数 {len(P)} 该 {v['n']}")
        for p in P:
            x,fs=sf.read(p); n=k+p[-6:-4]; D.append(x); m=np.abs(x).max()
            if fs!=48000 or x.ndim!=2 or sf.info(p).subtype!='PCM_24' or not np.isfinite(x).all(): bad(n,'格式')
            if m>.86: bad(n,f'顶到头 {m:.2f}')
            if np.abs(x[0]).max()>m*.004: bad(n,f'开头不是零 {np.abs(x[0]).max()/m:.4f}')
            if np.abs(x[-1]).max()>m*.003: bad(n,f'结尾不是零 {np.abs(x[-1]).max()/m:.4f}')
            if abs(x.mean())>1e-4: bad(n,f'直流 {x.mean():.5f}')
            r=20*np.log10(rms(x[:,0])/rms(x[:,1]))
            if abs(r)>(6.5 if k.startswith('sew') else 4.): bad(n,f'左右差 {r:.1f}')
            z=10*np.log10((x.mean(1)**2).mean()/((x**2).mean()+1e-20))
            if z<(-4.5 if k.startswith('sew') else -3.2): bad(n,f'并成单声道掉 {z:.1f}')
            if x[:,0].std()+x[:,1].std()==0: bad(n,'空的')
            e=env(x); on=int(np.argmax(e>e.max()*.1))/48
            if on>(100 if k=='draw' else 60 if k=='window' else 80 if k.startswith('sew') else 40): bad(n,f'头 {on:.0f} 毫秒没声')
        q=[part(x*10**(L[key(v)]/20),fl,cal).max() for x in D]
        if max(q)>min(q)*1.6+1: bad(k,'几遍轻重差太多 '+' '.join(f'{a:.0f}' for a in q))
        for i in range(len(P)):
            for j in range(i):
                a,b=(hp(D[t].mean(1)[:smp(.4)],150,1) for t in (i,j)); c=np.abs(fftconvolve(a,b[::-1])).max()/np.sqrt((a**2).sum()*(b**2).sum())
                if c>(.96 if k.startswith('m_') else .8): bad(k,f'{i+1} 和 {j+1} 太像 {c:.2f}')
    print(N,'个文件，不对劲的',len(BAD)); [print('  ',*b) for b in BAD]
