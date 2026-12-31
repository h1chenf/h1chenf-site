"""几样声音撞在一起最高到多少（分贝，0 以上就破）。每种情形随机叠 400 回，看最高和 99%"""
import sys,glob,json,itertools; sys.path.insert(0,'/tmp/sfx/src')
from zc.rain import *; from meter import load
from concurrent.futures import ThreadPoolExecutor
F='/tmp/sfx/final/'; G='/tmp/sfx/game/'; L=json.load(open(F+'levels.json')); T=json.load(open(G+'sfx_table.json')); rng=np.random.default_rng(3); rd=lambda p:sf.read(p)[0]
P={d:[rd(p)*db(L['架刀/'+d]) for p in sorted(glob.glob(f'{F}4_架刀/{d}/parry_*.wav'))] for d in ('丁_脆','戊_铁砧','己_火星','庚_当啷')}
C={d:([rd(p)*db(L['砍中/'+d]) for p in sorted(glob.glob(f'{F}5_砍中/{d}/cut_*.wav'))],[rd(p)*db(L['砍中/'+d]) for p in sorted(glob.glob(f'{F}5_砍中/{d}/heavy_*.wav'))]) for d in ('丁_利','戊_碎壳','己_断竹','庚_喷墨','辛_铮')}
R=rd(F+'1_雨打青石/rain_乙_大雨压顶.wav')*db(-7); S=[load(p)*db(T['step']['wet'][3]) for p in sorted(glob.glob(G+'step/wet/3/run_*.ogg'))]; B=[rd(p)*db(T['snip']['burst']['db']) for p in sorted(glob.glob(G+'snip/burst_*.wav'))]
pk=lambda x:20*np.log10(np.abs(x).max()+1e-9); pick=lambda a:a[rng.integers(len(a))]
def stack(*items):
    n=smp(1.); y=np.zeros((n,2)); i=rng.integers(0,len(R)-n); y+=R[i:i+n]
    for x,t in items: put(y,x*db(rng.uniform(-.8,.8)*0),.1+t)
    return pk(y)
def many(f,k=400): v=np.array([f() for _ in range(k)]); return f'最高 {v.max():5.1f}  99% {np.quantile(v,.99):5.1f}  过 0 的 {100*(v>0).mean():3.0f}%'
print('单独一下最高：',' '.join(f'{d}{max(map(pk,v)):.1f}' for d,v in P.items()),'|',' '.join(f'{d}{max(map(pk,a+b)):.1f}' for d,(a,b) in C.items()))
for d in P: print(d,'打铁+线绷断+脚步',many(lambda:stack((pick(P[d]),0),(pick(B),.05),(pick(S),rng.uniform(-.03,.05)))))
for d in C: print(d,'重刀+脚步',many(lambda:stack((pick(C[d][1]),0),(pick(S),rng.uniform(-.03,.05)))),'| 重刀和打铁（戊）前后不到 30 毫秒',many(lambda:stack((pick(C[d][1]),0),(pick(P['戊_铁砧']),rng.uniform(0,.03)))))
