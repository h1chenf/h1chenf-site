"""第二轮的轻重：新的打铁声、砍中，跟上一轮的听着一样响（按宋算，不按能量算），再看看从雨里露出来多少。改 音量表.csv、levels.json"""
import sys,os,glob,json,csv,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from zc.rain import *; from mask import *; from mosqito.sq_metrics import loudness_zwtv
from concurrent.futures import ProcessPoolExecutor
F='/tmp/sfx/final/'; rd=lambda p:sf.read(p)[0]; WANT={'4':20.2,'5':17.9}          # 上一轮三种平均量出来的：打铁声 20.2 宋，砍中 17.9 宋
NEW=['4_架刀/'+d for d in ('丁_脆','戊_铁砧','己_火星','庚_当啷')]+['5_砍中/'+d for d in ('丁_利','戊_碎壳','己_断竹','庚_喷墨','辛_铮')]
def son(p,g): x=rd(p).mean(1)[:smp(.35)]*10**(g/20); return float(loudness_zwtv(np.r_[np.zeros(1200),x]*2e-5*10**(88/20),FS,'free')[0].max())
def solve(d):
    P=sorted(glob.glob(f'{F}{d}/'+('parry_*' if d[0]=='4' else 'cut_*')))[:4]; w=WANT[d[0]]; g=0.; k=11.
    for _ in range(3): n=np.mean([son(p,g) for p in P]); g+=k*np.log2(w/n)
    return d,round(float(g),1)
if __name__=='__main__':
    if len(sys.argv)>1: NEW=[d for d in NEW if any(a in d for a in sys.argv[1:])]
    L=json.load(open(F+'levels.json')); R=at_lufs(np.load('/tmp/sfx/out/rain48/乙.npy').astype(float)[:FS*8],-30); fl=floor(R)
    with ProcessPoolExecutor(4) as ex:
        for d,g in ex.map(solve,NEW): S=[rd(p) for p in sorted(glob.glob(F+d+'/*.wav'))]; L[d[2:]]=g; b=np.mean([10*np.log10(bands(s*10**(g/20))/fl[:,None]).max(1) for s in S],0); print(f"{d:14s} 音量 {g:5.1f} 最高峰 {max(20*np.log10(np.abs(s).max()) for s in S)+g:5.1f} 分贝；比大雨高出 低{b[:7].max():4.0f} 中{b[7:15].max():4.0f} 高{b[15:].max():4.0f}",flush=True)
    json.dump(L,open(F+'levels.json','w'),ensure_ascii=False,indent=1)
    rows=[r for r in csv.reader(open(F+'音量表.csv',encoding='utf-8-sig')) if r and not any(r[0]==d for d in NEW)]; rows+=[(d,L[d[2:]],('撞上' if d[0]=='4' else '砍进去')+'在第 4 毫秒') for d in NEW]
    with open(F+'音量表.csv','w',newline='',encoding='utf-8-sig') as f: csv.writer(f).writerows(rows)
