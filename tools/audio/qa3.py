"""查新的一批：头尾有没有"咔"、打到的时刻对不对、左右偏不偏、碎掉赶不赶得上全黑、剪线听不听得见"""
import sys,os,glob,json,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from t_lv3 import *
L=json.load(open(F+'levels.json')); BAD=[]
def env(x,ms=5): k=smp(ms/1e3); return np.sqrt(np.convolve((x**2).mean(1),np.ones(k)/k,'same'))
def bad(p,why): BAD.append((p[len(F):],why))
P=sorted(sum((glob.glob(F+d+'/**/*.wav',recursive=True) for d in ('6_挥刀','7_挨打','8_碎掉','9_落地','10_灼退')),[])); pk={}
for p in P:
    x,fs=sf.read(p); k=p[len(F):]
    if fs!=48000 or x.ndim!=2 or not np.isfinite(x).all(): bad(p,'格式')
    m=np.abs(x).max()
    if m>.99: bad(p,f'顶到头 {m:.2f}')
    if np.abs(x[0]).max()>m*.004: bad(p,f'开头不是零 {np.abs(x[0]).max()/m:.4f}')
    if np.abs(x[-1]).max()>m*.003: bad(p,f'结尾不是零 {np.abs(x[-1]).max()/m:.4f}')
    if abs(x.mean())>1e-4: bad(p,f'直流 {x.mean():.5f}')
    r=20*np.log10(rms(x[:,0])/rms(x[:,1]))
    if abs(r)>3.5: bad(p,f'左右差 {r:.1f} 分贝')
    e=env(x); t=int(np.argmax(e))/48; g=e.max(); on=int(np.argmax(e>g*.1))/48
    if k.startswith(('7_','8_')) and '0裸影' not in k and on>9: bad(p,f'头一下晚了 {on:.0f} 毫秒')
    if k.startswith('6_'): pk.setdefault('/'.join(k.split('/')[1:2])+'/'+k.split('/')[-1].split('_')[0],[]).append(int(np.argmax(env(x,45)))/48)
    if k.startswith('8_'):
        z=20*np.log10(rms(x[smp(.47):smp(.53)])/g+1e-9) if len(x)>smp(.5) else -99
        if z>-24: bad(p,f'半秒了还有 {z:.0f} 分贝')
print(len(P),'个文件，不对劲的',len(BAD)); [print('  ',*b) for b in BAD]
print('挥刀最响的一刻（毫秒）'); [print('  ',k,np.round(v).astype(int),'平均',round(float(np.mean(v)))) for k,v in pk.items()]
# 碎掉接剪线：照游戏的时间，雨在 .32–.50 秒闷下去，剪断在 .53 秒
sn=[rd(p) for p in sorted(glob.glob(F+'3_剪线/甲_剪子合上/snip_r_*.wav'))]; gs=L['剪线/甲_剪子合上']; w=np.zeros((smp(1.2),2)); x=sn[0]*10**(gs/20); a=smp(.53-.20); w[a:a+len(x)]+=x[:len(w)-a]; win=slice(smp(.515),smp(.56)); q=lp(R[:smp(1.2)],400,1)*10**(-11/20)
for d in sorted(glob.glob(F+'8_碎掉/*/*')):
    k=d[len(F):].split('_',1)[1]; z=[]
    for p in sorted(glob.glob(d+'/*.wav')): y=np.zeros((smp(1.2),2)); s=rd(p)*10**(L[k]/20); y[:len(s)]+=s[:len(y)]; z.append(10*np.log10((bands(w[win])/(bands(y[win]).mean(1)+bands(q[win]).mean(1))[:,None]).max()))
    print(f'  {k:16s} 剪断那一下比碎渣和闷雨高出 {min(z):.0f} 分贝以上')
